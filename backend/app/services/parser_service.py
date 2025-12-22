"""
Multi-Language Parser Service
Extracts functions, classes, and imports from Python/JS/TS files.
"""
import ast
import asyncio
import json
import re
from pathlib import Path
from typing import List, Optional
import logging

from app.models.schemas import CodeElement, FileNode, LanguageType
from app.core.exceptions import StorageError

logger = logging.getLogger(__name__)


class ParserService:
    """Service for parsing source code files."""

    async def parse_file(self, file_path: Path, repo_root: Path) -> Optional[FileNode]:
        """
        Parse a source code file and extract metadata.

        Args:
            file_path: Path to source file
            repo_root: Root path of repository

        Returns:
            FileNode or None if parsing fails
        """
        try:
            # Determine language
            language = self._detect_language(file_path)
            if language == LanguageType.UNKNOWN:
                return None

            # Read file content
            content = await self._read_file(file_path)
            if not content:
                return None

            # Parse based on language
            if language == LanguageType.PYTHON:
                elements, imports = await self._parse_python(content)
            else:  # JavaScript/TypeScript
                elements, imports = await self._parse_javascript(content, file_path)

            # Get relative path
            relative_path = str(file_path.relative_to(repo_root))

            return FileNode(
                path=relative_path,
                language=language,
                size=len(content),
                elements=elements,
                imports=imports,
                raw_imports=[]  # Store raw import lines if needed
            )

        except Exception as e:
            logger.warning(f"Failed to parse {file_path}: {e}")
            return None

    def _detect_language(self, file_path: Path) -> LanguageType:
        """Detect programming language from file extension."""
        suffix = file_path.suffix.lower()

        if suffix == '.py':
            return LanguageType.PYTHON
        elif suffix in ['.js', '.jsx']:
            return LanguageType.JAVASCRIPT
        elif suffix in ['.ts', '.tsx']:
            return LanguageType.TYPESCRIPT
        else:
            return LanguageType.UNKNOWN

    async def _read_file(self, file_path: Path) -> Optional[str]:
        """Read file content asynchronously."""
        try:
            loop = asyncio.get_event_loop()
            content = await loop.run_in_executor(
                None,
                file_path.read_text,
                'utf-8'
            )
            return content
        except Exception as e:
            logger.warning(f"Failed to read {file_path}: {e}")
            return None

    async def _parse_python(self, content: str) -> tuple[List[CodeElement], List[str]]:
        """Parse Python source code using AST."""
        elements = []
        imports = []

        try:
            tree = ast.parse(content)

            for node in ast.walk(tree):
                # Extract functions
                if isinstance(node, ast.FunctionDef):
                    elements.append(self._extract_python_function(node))

                # Extract classes
                elif isinstance(node, ast.ClassDef):
                    elements.append(self._extract_python_class(node))

                # Extract imports
                elif isinstance(node, (ast.Import, ast.ImportFrom)):
                    imports.extend(self._extract_python_imports(node))

        except SyntaxError as e:
            logger.debug(f"Python syntax error: {e}")

        return elements, list(set(imports))  # Remove duplicates

    def _extract_python_function(self, node: ast.FunctionDef) -> CodeElement:
        """Extract function metadata from AST node."""
        return CodeElement(
            type="function",
            name=node.name,
            start_line=node.lineno,
            end_line=node.end_lineno or node.lineno,
            docstring=ast.get_docstring(node),
            parameters=[arg.arg for arg in node.args.args]
        )

    def _extract_python_class(self, node: ast.ClassDef) -> CodeElement:
        """Extract class metadata from AST node."""
        methods = [
            n.name for n in node.body
            if isinstance(n, ast.FunctionDef)
        ]

        return CodeElement(
            type="class",
            name=node.name,
            start_line=node.lineno,
            end_line=node.end_lineno or node.lineno,
            docstring=ast.get_docstring(node),
            methods=methods
        )

    def _extract_python_imports(self, node) -> List[str]:
        """Extract import statements from AST node."""
        imports = []

        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name.split('.')[0])

        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imports.append(node.module.split('.')[0])

        return imports

    async def _parse_javascript(self, content: str, file_path: Path) -> tuple[List[CodeElement], List[str]]:
        """
        Parse JavaScript/TypeScript using regex patterns.
        Note: For production, use @babel/parser via Node.js subprocess.
        """
        elements = []
        imports = []

        # Extract function declarations
        func_pattern = r'(?:function|const|let|var)\s+(\w+)\s*=?\s*(?:async\s*)?\([^)]*\)\s*(?:=>)?\s*{'
        for match in re.finditer(func_pattern, content):
            line_num = content[:match.start()].count('\n') + 1
            elements.append(CodeElement(
                type="function",
                name=match.group(1),
                start_line=line_num,
                end_line=line_num,
                parameters=[]
            ))

        # Extract class declarations
        class_pattern = r'class\s+(\w+)'
        for match in re.finditer(class_pattern, content):
            line_num = content[:match.start()].count('\n') + 1
            elements.append(CodeElement(
                type="class",
                name=match.group(1),
                start_line=line_num,
                end_line=line_num,
                methods=[]
            ))

        # Extract imports
        import_patterns = [
            r'import\s+.*?\s+from\s+["\']([^"\']+)["\']',  # ES6 imports
            r'require\(["\']([^"\']+)["\']\)',  # CommonJS
        ]

        for pattern in import_patterns:
            for match in re.finditer(pattern, content):
                module = match.group(1)
                # Extract first part of path for local imports
                if module.startswith('.'):
                    imports.append('local')
                else:
                    imports.append(module.split('/')[0])

        return elements, list(set(imports))


# Singleton instance
_parser_service: ParserService = None


def get_parser_service() -> ParserService:
    """Get or create parser service singleton."""
    global _parser_service
    if _parser_service is None:
        _parser_service = ParserService()
    return _parser_service