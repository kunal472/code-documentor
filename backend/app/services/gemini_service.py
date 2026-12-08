"""
Gemini AI Service
Handles all interactions with Google Gemini API with rate limiting.
"""
import asyncio
import logging
from typing import AsyncGenerator, Optional
from google import genai

from app.config.settings import get_settings
from app.middleware.rate_limiter import GeminiModel, get_rate_limiter
from app.core.exceptions import AIGenerationError

logger = logging.getLogger(__name__)


class GeminiService:
    """Service for Gemini AI operations with rate limiting."""

    def __init__(self):
        self.settings = get_settings()

        # Initialize Gemini Client
        self.client = genai.Client(api_key=self.settings.GEMINI_API_KEY)

        # Store model names
        self.pro_model = self.settings.GEMINI_PRO
        self.flash_model = self.settings.GEMINI_FLASH

        logger.info("Gemini service initialized")

    async def generate_documentation(
            self,
            code: str,
            file_path: str,
            language: str,
            model: GeminiModel = GeminiModel.FLASH
    ) -> str:
        """
        Generate documentation for a code file.

        Args:
            code: Source code content
            file_path: File path for context
            language: Programming language
            model: Gemini model to use

        Returns:
            Generated documentation markdown
        """
        rate_limiter = get_rate_limiter()

        try:
            # Acquire rate limit permission
            await rate_limiter.acquire(model)

            # Build prompt
            prompt = self._build_documentation_prompt(code, file_path, language)

            # Select model
            selected_model = self.pro_model if model == GeminiModel.PRO else self.flash_model

            # Generate with timeout
            try:
                response = await asyncio.wait_for(
                    self._generate_content(selected_model, prompt),
                    timeout=self.settings.LLM_REQUEST_TIMEOUT
                )

                return response.text

            except asyncio.TimeoutError:
                raise AIGenerationError(f"Generation timed out after {self.settings.LLM_REQUEST_TIMEOUT}s")

        finally:
            # Always release semaphore
            rate_limiter.release()

    async def generate_documentation_stream(
            self,
            code: str,
            file_path: str,
            language: str,
            model: GeminiModel = GeminiModel.FLASH
    ) -> AsyncGenerator[str, None]:
        """
        Generate documentation with streaming response.

        Args:
            code: Source code content
            file_path: File path for context
            language: Programming language
            model: Gemini model to use

        Yields:
            Chunks of generated documentation
        """
        rate_limiter = get_rate_limiter()

        try:
            # Acquire rate limit permission
            await rate_limiter.acquire(model)

            # Build prompt
            prompt = self._build_documentation_prompt(code, file_path, language)

            # Select model
            selected_model = self.pro_model if model == GeminiModel.PRO else self.flash_model

            # Stream response
            async for chunk in self._generate_content_stream(selected_model, prompt):
                yield chunk

        finally:
            rate_limiter.release()

    async def generate_readme(
            self,
            repository_summary: str,
            file_list: list[str],
            languages: dict,
            model: GeminiModel = GeminiModel.FLASH
    ) -> str:
        """
        Generate a comprehensive README.md for the repository.

        Args:
            repository_summary: High-level project description
            file_list: List of main files
            languages: Language distribution
            model: Gemini model to use

        Returns:
            Generated README.md content
        """
        rate_limiter = get_rate_limiter()

        try:
            await rate_limiter.acquire(model)

            prompt = self._build_readme_prompt(repository_summary, file_list, languages)

            selected_model = self.pro_model if model == GeminiModel.PRO else self.flash_model

            response = await asyncio.wait_for(
                self._generate_content(selected_model, prompt),
                timeout=self.settings.LLM_REQUEST_TIMEOUT
            )

            return response.text

        finally:
            rate_limiter.release()

    async def generate_unit_tests(
            self,
            code: str,
            file_path: str,
            language: str,
            model: GeminiModel = GeminiModel.FLASH
    ) -> str:
        """
        Generate unit tests for a code file.

        Args:
            code: Source code content
            file_path: File path for context
            language: Programming language
            model: Gemini model to use

        Returns:
            Generated unit test code
        """
        rate_limiter = get_rate_limiter()

        try:
            await rate_limiter.acquire(model)

            prompt = self._build_unit_test_prompt(code, file_path, language)

            selected_model = self.pro_model if model == GeminiModel.PRO else self.flash_model

            response = await asyncio.wait_for(
                self._generate_content(selected_model, prompt),
                timeout=self.settings.LLM_REQUEST_TIMEOUT
            )

            return response.text

        finally:
            rate_limiter.release()

    async def _generate_content(self, model: str, prompt: str):
        """Generate content asynchronously."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: self.client.models.generate_content(
                model=model,
                contents=prompt
            )
        )

    async def _generate_content_stream(self, model: str, prompt: str) -> AsyncGenerator[str, None]:
        """Stream generated content asynchronously."""
        loop = asyncio.get_event_loop()

        # Generate in executor and yield chunks
        response = await loop.run_in_executor(
            None,
            lambda: self.client.models.generate_content_stream(
                model=model,
                contents=prompt
            )
        )

        for chunk in response:
            if chunk.text:
                yield chunk.text


    def _build_documentation_prompt(self, code: str, file_path: str, language: str) -> str:
        """Build prompt for documentation generation."""
        return f"""You are a technical documentation expert. Generate comprehensive documentation for this {language} code file.

File: {file_path}

Code:
```{language}
{code}
```

Generate documentation that includes:
1. **Overview**: Brief description of the file's purpose
2. **Main Components**: List and describe key functions/classes
3. **Dependencies**: External libraries used
4. **Usage Examples**: How to use the main components
5. **Parameters & Returns**: For each function/method
6. **Notes**: Any important implementation details

Format the response in clean Markdown. Be concise but thorough."""

    def _build_readme_prompt(self, summary: str, files: list[str], languages: dict) -> str:
        """Build prompt for README generation."""
        files_list = "\n".join(f"- {f}" for f in files[:20])  # Limit to 20 files
        langs_list = ", ".join(f"{k.value}: {v}" for k, v in languages.items())

        return f"""You are a technical writer creating a professional README.md for a software project.

Project Summary: {summary}

Languages: {langs_list}

Key Files:
{files_list}

Generate a comprehensive README.md that includes:
1. **Project Title & Description**: Clear, engaging overview
2. **Features**: Key capabilities
3. **Installation**: Setup instructions
4. **Usage**: Basic usage examples
5. **Project Structure**: Overview of main directories/files
6. **Technologies**: Languages and frameworks used
7. **Contributing**: Guidelines for contributors
8. **License**: Mention to add appropriate license

Format in clean Markdown with proper headings and code blocks."""

    def _build_unit_test_prompt(self, code: str, file_path: str, language: str) -> str:
        """Build prompt for unit test generation."""
        test_framework = {
            "python": "pytest",
            "javascript": "Jest",
            "typescript": "Jest"
        }.get(language.lower(), "appropriate testing framework")

        return f"""You are a test automation expert. Generate comprehensive unit tests for this {language} code.

File: {file_path}

Code:
```{language}
{code}
```

Generate unit tests using {test_framework} that:
1. Test all public functions/methods
2. Cover edge cases and error conditions
3. Include setup and teardown if needed
4. Use descriptive test names
5. Add comments explaining what each test verifies

Format the response as complete, runnable test code."""


# Singleton instance
_gemini_service: GeminiService = None


def get_gemini_service() -> GeminiService:
    """Get or create Gemini service singleton."""
    global _gemini_service
    if _gemini_service is None:
        _gemini_service = GeminiService()
    return _gemini_service