"""
Repository Analysis Routes
Endpoints for analyzing GitHub repositories.
"""
from fastapi import APIRouter, BackgroundTasks, Depends
from typing import List
import time
import logging

from app.models.schemas import (
    RepoRequest, GraphResponse, DependencyResponse,
    BasicAnalysisResponse, AnalysisMetadata, LanguageType
)
from app.services.github_service import GitHubService, get_github_service
from app.services.parser_service import ParserService, get_parser_service
from app.services.graph_service import GraphService, get_graph_service
from app.core.exceptions import GitHubError, StorageError

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/analyze", tags=["analysis"])


@router.post("/graph", response_model=GraphResponse)
async def analyze_repository_graph(
        request: RepoRequest,
        background_tasks: BackgroundTasks,
        github_service: GitHubService = Depends(get_github_service),
        parser_service: ParserService = Depends(get_parser_service),
        graph_service: GraphService = Depends(get_graph_service)
):
    """
    Analyze repository and return dependency graph.

    This is the main analysis endpoint that:
    1. Clones the repository
    2. Parses all source files
    3. Builds dependency graph
    4. Calculates statistics
    5. Cleans up repository in background

    Args:
        request: Repository URL
        background_tasks: FastAPI background tasks

    Returns:
        GraphResponse with nodes, edges, metadata, and statistics
    """
    start_time = time.time()
    repo_path = None

    try:
        # Step 1: Clone repository
        logger.info(f"Starting analysis for: {request.url}")
        repo_path, repo_name = await github_service.clone_repository(request.url)

        # Step 2: Get file list
        file_paths = await github_service.get_file_list(repo_path)
        logger.info(f"Found {len(file_paths)} files to parse")

        if not file_paths:
            raise StorageError("No parseable source files found in repository")

        # Step 3: Parse all files
        parsed_files = []
        for file_path in file_paths:
            file_node = await parser_service.parse_file(file_path, repo_path)
            if file_node:
                parsed_files.append(file_node)

        logger.info(f"Successfully parsed {len(parsed_files)} files")

        # Step 4: Build graph
        nodes, edges = graph_service.build_graph(parsed_files)

        # Step 5: Analyze dependencies
        statistics = graph_service.analyze_dependencies(parsed_files)

        # Step 6: Build metadata
        language_counts = {}
        for file in parsed_files:
            language_counts[file.language] = language_counts.get(file.language, 0) + 1

        metadata = AnalysisMetadata(
            repository_url=request.url,
            total_files=len(parsed_files),
            languages=language_counts,
            analysis_time_seconds=round(time.time() - start_time, 2)
        )

        # Schedule cleanup in background
        background_tasks.add_task(github_service.cleanup_repository, repo_path)

        logger.info(f"Analysis complete for {repo_name}: {len(nodes)} nodes, {len(edges)} edges")

        return GraphResponse(
            nodes=nodes,
            edges=edges,
            metadata=metadata,
            statistics=statistics
        )

    except Exception as e:
        # Ensure cleanup happens even on error
        if repo_path:
            background_tasks.add_task(github_service.cleanup_repository, repo_path)
        raise


@router.post("/dependencies", response_model=DependencyResponse)
async def analyze_dependencies_only(
        request: RepoRequest,
        background_tasks: BackgroundTasks,
        github_service: GitHubService = Depends(get_github_service),
        parser_service: ParserService = Depends(get_parser_service),
        graph_service: GraphService = Depends(get_graph_service)
):
    """
    Lightweight endpoint that returns only dependency statistics.
    Faster than /analyze/graph as it skips graph node/edge construction.

    Args:
        request: Repository URL

    Returns:
        DependencyResponse with statistics and metadata
    """
    start_time = time.time()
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

        # Analyze dependencies only
        statistics = graph_service.analyze_dependencies(parsed_files)

        # Build metadata
        language_counts = {}
        for file in parsed_files:
            language_counts[file.language] = language_counts.get(file.language, 0) + 1

        metadata = AnalysisMetadata(
            repository_url=request.url,
            total_files=len(parsed_files),
            languages=language_counts,
            analysis_time_seconds=round(time.time() - start_time, 2)
        )

        # Schedule cleanup
        background_tasks.add_task(github_service.cleanup_repository, repo_path)

        return DependencyResponse(
            statistics=statistics,
            metadata=metadata
        )

    except Exception as e:
        if repo_path:
            background_tasks.add_task(github_service.cleanup_repository, repo_path)
        raise


@router.post("", response_model=BasicAnalysisResponse)
async def analyze_repository_basic(
        request: RepoRequest,
        background_tasks: BackgroundTasks,
        github_service: GitHubService = Depends(get_github_service),
        parser_service: ParserService = Depends(get_parser_service)
):
    """
    Legacy endpoint: Basic file hierarchy analysis without graph.
    Returns raw list of parsed files.

    Args:
        request: Repository URL

    Returns:
        BasicAnalysisResponse with file list and metadata
    """
    start_time = time.time()
    repo_path = None

    try:
        repo_path, repo_name = await github_service.clone_repository(request.url)
        file_paths = await github_service.get_file_list(repo_path)

        parsed_files = []
        for file_path in file_paths:
            file_node = await parser_service.parse_file(file_path, repo_path)
            if file_node:
                parsed_files.append(file_node)

        language_counts = {}
        for file in parsed_files:
            language_counts[file.language] = language_counts.get(file.language, 0) + 1

        metadata = AnalysisMetadata(
            repository_url=request.url,
            total_files=len(parsed_files),
            languages=language_counts,
            analysis_time_seconds=round(time.time() - start_time, 2)
        )

        background_tasks.add_task(github_service.cleanup_repository, repo_path)

        return BasicAnalysisResponse(
            files=parsed_files,
            metadata=metadata
        )

    except Exception as e:
        if repo_path:
            background_tasks.add_task(github_service.cleanup_repository, repo_path)
        raise