"""
AI Documentation Generation Routes
Endpoints for generating documentation, tests, and READMEs.
"""
from fastapi import APIRouter, BackgroundTasks, Depends, Query
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse
from typing import AsyncGenerator
import json
import time
import logging

from app.models.schemas import RepoRequest, LanguageType
from app.models.generation_schemas import (
    ReadmeRequest, ReadmeResponse, UnitTestRequest, UnitTestResponse,
    SSEEventType, SSELogEvent, SSEFileStartEvent, SSEFileCompleteEvent,
    SSEParseCompleteEvent, SSEErrorEvent, SSECompleteEvent
)
from app.services.github_service import GitHubService, get_github_service
from app.services.parser_service import ParserService, get_parser_service
from app.services.gemini_service import GeminiService, get_gemini_service
from app.middleware.rate_limiter import GeminiModel

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/generate", tags=["generation"])


async def documentation_stream_generator(
    repo_url: str,
    github_service: GitHubService,
    parser_service: ParserService,
    gemini_service: GeminiService
) -> AsyncGenerator[dict, None]:
    """
    Generator for streaming documentation creation.
    
    Yields SSE events as files are processed.
    """
    repo_path = None
    start_time = time.time()
    documented_count = 0
    
    try:
        # Step 1: Log start
        yield {
            "event": SSEEventType.LOG,
            "data": json.dumps(SSELogEvent(
                message=f"Starting analysis for repository: {repo_url}",
                level="info"
            ).model_dump())
        }
        
        # Step 2: Clone repository
        yield {
            "event": SSEEventType.LOG,
            "data": json.dumps(SSELogEvent(
                message="Cloning repository...",
                level="info"
            ).model_dump())
        }
        
        repo_path, repo_name = await github_service.clone_repository(repo_url)
        
        # Step 3: Get file list
        file_paths = await github_service.get_file_list(repo_path)
        
        yield {
            "event": SSEEventType.LOG,
            "data": json.dumps(SSELogEvent(
                message=f"Found {len(file_paths)} source files",
                level="info"
            ).model_dump())
        }
        
        # Step 4: Parse files
        parsed_files = []
        for file_path in file_paths:
            file_node = await parser_service.parse_file(file_path, repo_path)
            if file_node:
                parsed_files.append((file_path, file_node))
        
        # Step 5: Emit parse complete
        language_counts = {}
        for _, file_node in parsed_files:
            lang = file_node.language.value
            language_counts[lang] = language_counts.get(lang, 0) + 1
        
        yield {
            "event": SSEEventType.PARSE_COMPLETE,
            "data": json.dumps(SSEParseCompleteEvent(
                total_files=len(parsed_files),
                languages=language_counts
            ).model_dump())
        }
        
        # Step 6: Generate documentation for each file
        for idx, (file_path, file_node) in enumerate(parsed_files, 1):
            try:
                # Emit file start
                yield {
                    "event": SSEEventType.FILE_START,
                    "data": json.dumps(SSEFileStartEvent(
                        file_path=file_node.path,
                        file_number=idx,
                        total_files=len(parsed_files)
                    ).model_dump())
                }
                
                # Read file content
                content = await parser_service._read_file(file_path)
                
                if content and len(content.strip()) > 0:
                    # Generate documentation
                    documentation = await gemini_service.generate_documentation(
                        code=content,
                        file_path=file_node.path,
                        language=file_node.language.value,
                        model=GeminiModel.FLASH
                    )
                    
                    # Emit file complete
                    yield {
                        "event": SSEEventType.FILE_COMPLETE,
                        "data": json.dumps(SSEFileCompleteEvent(
                            file_path=file_node.path,
                            documentation=documentation,
                            file_number=idx,
                            total_files=len(parsed_files)
                        ).model_dump())
                    }
                    
                    documented_count += 1
                
            except Exception as e:
                logger.error(f"Error generating docs for {file_node.path}: {e}")
                yield {
                    "event": SSEEventType.ERROR,
                    "data": json.dumps(SSEErrorEvent(
                        error=str(e),
                        file_path=file_node.path
                    ).model_dump())
                }
        
        # Step 7: Emit completion
        elapsed_time = time.time() - start_time
        yield {
            "event": SSEEventType.COMPLETE,
            "data": json.dumps(SSECompleteEvent(
                total_files_documented=documented_count,
                total_time_seconds=round(elapsed_time, 2)
            ).model_dump())
        }
        
    except Exception as e:
        logger.error(f"Fatal error in documentation stream: {e}")
        yield {
            "event": SSEEventType.ERROR,
            "data": json.dumps(SSEErrorEvent(
                error=str(e)
            ).model_dump())
        }
    
    finally:
        # Cleanup repository
        if repo_path:
            await github_service.cleanup_repository(repo_path)


@router.get("/documentation/stream")
async def generate_documentation_stream(
    url: str = Query(..., description="GitHub repository URL"),
    github_service: GitHubService = Depends(get_github_service),
    parser_service: ParserService = Depends(get_parser_service),
    gemini_service: GeminiService = Depends(get_gemini_service)
):
    """
    Stream documentation generation for entire repository.
    
    Uses Server-Sent Events (SSE) for real-time progress updates.
    Compatible with browser EventSource API (requires GET method).
    
    Events:
    - log: Progress messages
    - parse_complete: Repository parsing finished
    - file_start: Starting documentation for a file
    - file_complete: Documentation generated for a file
    - error: Error occurred
    - complete: All documentation generated
    
    Args:
        url: GitHub repository URL (query parameter)
        
    Returns:
        EventSourceResponse with streaming events
    """
    return EventSourceResponse(
        documentation_stream_generator(
            url,
            github_service,
            parser_service,
            gemini_service
        )
    )


@router.post("/readme", response_model=ReadmeResponse)
async def generate_readme(
    request: ReadmeRequest,
    background_tasks: BackgroundTasks,
    github_service: GitHubService = Depends(get_github_service),
    parser_service: ParserService = Depends(get_parser_service),
    gemini_service: GeminiService = Depends(get_gemini_service)
):
    """
    Generate a comprehensive README.md for the repository.
    
    Uses Chain-of-Thought approach:
    1. Analyze repository structure
    2. Identify key files and patterns
    3. Generate professional README
    
    Args:
        request: Repository URL and optional summary
        
    Returns:
        ReadmeResponse with generated content
    """
    repo_path = None
    
    try:
        # Clone and parse
        repo_path, repo_name = await github_service.clone_repository(request.url)
        file_paths = await github_service.get_file_list(repo_path)
        
        parsed_files = []
        for file_path in file_paths:
            file_node = await parser_service.parse_file(file_path, repo_path)
            if file_node:
                parsed_files.append(file_node)
        
        # Build language distribution
        language_counts = {}
        for file in parsed_files:
            lang = file.language
            language_counts[lang] = language_counts.get(lang, 0) + 1
        
        # Extract key file paths
        key_files = [f.path for f in parsed_files[:20]]
        
        # Generate README
        summary = request.summary or f"A {', '.join(str(k.value) for k in language_counts.keys())} project"
        
        readme_content = await gemini_service.generate_readme(
            repository_summary=summary,
            file_list=key_files,
            languages=language_counts,
            model=GeminiModel.FLASH
        )
        
        # Schedule cleanup
        background_tasks.add_task(github_service.cleanup_repository, repo_path)
        
        return ReadmeResponse(
            content=readme_content,
            repository_url=request.url
        )
        
    except Exception as e:
        if repo_path:
            background_tasks.add_task(github_service.cleanup_repository, repo_path)
        raise


@router.post("/unit-test", response_model=UnitTestResponse)
async def generate_unit_test(
    request: UnitTestRequest,
    background_tasks: BackgroundTasks,
    github_service: GitHubService = Depends(get_github_service),
    parser_service: ParserService = Depends(get_parser_service),
    gemini_service: GeminiService = Depends(get_gemini_service)
):
    """
    Generate unit tests for a specific file.
    
    Args:
        request: Repository URL and file path
        
    Returns:
        UnitTestResponse with generated test code
    """
    repo_path = None
    
    try:
        # Clone repository
        repo_path, repo_name = await github_service.clone_repository(request.url)
        
        # Find the target file
        target_file = repo_path / request.file_path
        
        if not target_file.exists():
            raise ValueError(f"File not found: {request.file_path}")
        
        # Parse file
        file_node = await parser_service.parse_file(target_file, repo_path)
        
        if not file_node:
            raise ValueError(f"Could not parse file: {request.file_path}")
        
        # Read content
        content = await parser_service._read_file(target_file)
        
        # Generate unit tests
        test_code = await gemini_service.generate_unit_tests(
            code=content,
            file_path=file_node.path,
            language=file_node.language.value,
            model=GeminiModel.FLASH
        )
        
        # Schedule cleanup
        background_tasks.add_task(github_service.cleanup_repository, repo_path)
        
        return UnitTestResponse(
            test_code=test_code,
            file_path=request.file_path,
            language=file_node.language.value
        )
        
    except Exception as e:
        if repo_path:
            background_tasks.add_task(github_service.cleanup_repository, repo_path)
        raise
