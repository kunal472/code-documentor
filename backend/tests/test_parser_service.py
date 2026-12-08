"""Unit tests for the multi-language AST/code parser service."""

import ast
import sys
from pathlib import Path
import tempfile
import textwrap
import unittest

# Ensure backend root is importable regardless of test runner invocation directory.
BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.models.schemas import LanguageType
from app.services.parser_service import ParserService, get_parser_service


class TestLanguageDetection(unittest.TestCase):
    """Tests for ParserService._detect_language."""

    def setUp(self) -> None:
        self.parser = ParserService()

    def test_detects_python(self) -> None:
        self.assertEqual(self.parser._detect_language(Path("module.py")), LanguageType.PYTHON)
        self.assertEqual(self.parser._detect_language(Path("MODULE.PY")), LanguageType.PYTHON)

    def test_detects_javascript(self) -> None:
        self.assertEqual(self.parser._detect_language(Path("index.js")), LanguageType.JAVASCRIPT)
        self.assertEqual(self.parser._detect_language(Path("Component.jsx")), LanguageType.JAVASCRIPT)
        self.assertEqual(self.parser._detect_language(Path("Component.JSX")), LanguageType.JAVASCRIPT)

    def test_detects_typescript(self) -> None:
        self.assertEqual(self.parser._detect_language(Path("service.ts")), LanguageType.TYPESCRIPT)
        self.assertEqual(self.parser._detect_language(Path("App.tsx")), LanguageType.TYPESCRIPT)
        self.assertEqual(self.parser._detect_language(Path("App.TS")), LanguageType.TYPESCRIPT)

    def test_detects_unknown_extensions(self) -> None:
        for name in ("README.md", "package.json", "styles.css", "Dockerfile", "notes.txt"):
            with self.subTest(name=name):
                self.assertEqual(self.parser._detect_language(Path(name)), LanguageType.UNKNOWN)


class TestPythonAstParser(unittest.IsolatedAsyncioTestCase):
    """Tests for Python AST parsing helpers and _parse_python."""

    def setUp(self) -> None:
        self.parser = ParserService()

    async def test_extracts_functions_with_params_docstrings_and_lines(self) -> None:
        source = textwrap.dedent(
            '''\
            def greet(name: str, excited: bool = False) -> str:
                """Return a greeting string."""
                suffix = "!" if excited else "."
                return f"Hello, {name}{suffix}"


            def noop():
                pass
            '''
        )

        elements, imports = await self.parser._parse_python(source)

        self.assertEqual(imports, [])
        self.assertEqual(len(elements), 2)

        greet, noop = sorted(elements, key=lambda el: el.start_line)
        self.assertEqual(greet.type, "function")
        self.assertEqual(greet.name, "greet")
        self.assertEqual(greet.start_line, 1)
        self.assertEqual(greet.end_line, 4)
        self.assertEqual(greet.docstring, "Return a greeting string.")
        self.assertEqual(greet.parameters, ["name", "excited"])

        self.assertEqual(noop.type, "function")
        self.assertEqual(noop.name, "noop")
        self.assertEqual(noop.start_line, 7)
        self.assertEqual(noop.end_line, 8)
        self.assertIsNone(noop.docstring)
        self.assertEqual(noop.parameters, [])

    async def test_extracts_classes_with_methods_and_docstring(self) -> None:
        source = textwrap.dedent(
            '''\
            class Calculator:
                """Perform basic arithmetic."""

                def add(self, a: int, b: int) -> int:
                    """Add two integers."""
                    return a + b

                def reset(self) -> None:
                    self.value = 0
            '''
        )

        elements, imports = await self.parser._parse_python(source)

        self.assertEqual(imports, [])
        classes = [el for el in elements if el.type == "class"]
        functions = [el for el in elements if el.type == "function"]

        self.assertEqual(len(classes), 1)
        calc = classes[0]
        self.assertEqual(calc.name, "Calculator")
        self.assertEqual(calc.start_line, 1)
        self.assertEqual(calc.end_line, 9)
        self.assertEqual(calc.docstring, "Perform basic arithmetic.")
        self.assertEqual(calc.methods, ["add", "reset"])

        # ast.walk also visits method FunctionDefs inside the class body.
        self.assertEqual([f.name for f in sorted(functions, key=lambda el: el.start_line)], ["add", "reset"])
        self.assertEqual(functions[0].parameters, ["self", "a", "b"])

    async def test_extracts_and_deduplicates_python_imports(self) -> None:
        source = textwrap.dedent(
            """\
            import os
            import os, sys
            import urllib.parse as urlparse
            from pathlib import Path
            from os.path import join
            from app.models.schemas import CodeElement, FileNode
            from .helpers import format_name
            from . import sibling
            """
        )

        elements, imports = await self.parser._parse_python(source)

        self.assertEqual(elements, [])
        self.assertCountEqual(imports, ["os", "sys", "urllib", "pathlib", "app", "helpers"])

    async def test_handles_python_syntax_error_gracefully(self) -> None:
        broken_source = "def broken(:\n    return 1\n"

        elements, imports = await self.parser._parse_python(broken_source)

        self.assertEqual(elements, [])
        self.assertEqual(imports, [])

    async def test_handles_comments_only_python_file(self) -> None:
        source = "# just a comment\n# another comment\n"

        elements, imports = await self.parser._parse_python(source)

        self.assertEqual(elements, [])
        self.assertEqual(imports, [])

    def test_extract_python_import_node_directly(self) -> None:
        tree = ast.parse("from . import x\nimport a.b.c\n")
        import_from_node = tree.body[0]
        import_node = tree.body[1]

        self.assertEqual(self.parser._extract_python_imports(import_from_node), [])
        self.assertEqual(self.parser._extract_python_imports(import_node), ["a"])


class TestJavaScriptAndTypeScriptParser(unittest.IsolatedAsyncioTestCase):
    """Tests for _parse_javascript across JS/TS syntax patterns."""

    def setUp(self) -> None:
        self.parser = ParserService()

    async def test_extracts_functions_classes_and_imports(self) -> None:
        source = textwrap.dedent(
            """\
            import React, { useState } from 'react';
            import { Button } from '@acme/ui/button';
            import { helper } from './utils/helper';
            import parentUtil from '../shared';
            const fs = require('fs');
            const localCfg = require('./config');

            function initApp(config) {
                return config;
            }

            const fetchData = async (url) => {
                return fetch(url);
            };

            let compute = (a, b) => {
                return a + b;
            };

            class ApiClient {
                constructor() {}
            }
            """
        )

        elements, imports = await self.parser._parse_javascript(source, Path("app.ts"))

        functions = [el for el in elements if el.type == "function"]
        classes = [el for el in elements if el.type == "class"]

        self.assertEqual(
            [(f.name, f.start_line) for f in sorted(functions, key=lambda el: el.start_line)],
            [("initApp", 8), ("fetchData", 12), ("compute", 16)],
        )
        self.assertEqual(len(classes), 1)
        self.assertEqual(classes[0].name, "ApiClient")
        self.assertEqual(classes[0].start_line, 20)

        self.assertCountEqual(imports, ["react", "@acme", "local", "fs"])


class TestParseFileIntegration(unittest.IsolatedAsyncioTestCase):
    """Tests for ParserService.parse_file and singleton management."""

    def setUp(self) -> None:
        self.parser = ParserService()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.repo_root = Path(self.temp_dir.name)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    async def test_parse_python_file_returns_filenode(self) -> None:
        src_dir = self.repo_root / "pkg"
        src_dir.mkdir(parents=True)
        file_path = src_dir / "math_ops.py"
        content = textwrap.dedent(
            '''\
            import math

            def area(radius: float) -> float:
                """Compute circle area."""
                return math.pi * radius * radius
            '''
        )
        file_path.write_text(content, encoding="utf-8")

        node = await self.parser.parse_file(file_path, self.repo_root)

        self.assertIsNotNone(node)
        assert node is not None
        self.assertEqual(Path(node.path), Path("pkg") / "math_ops.py")
        self.assertEqual(node.language, LanguageType.PYTHON)
        self.assertEqual(node.size, len(content))
        self.assertEqual(node.imports, ["math"])
        self.assertEqual(node.raw_imports, [])
        self.assertEqual(len(node.elements), 1)
        self.assertEqual(node.elements[0].name, "area")

    async def test_parse_typescript_file_returns_filenode(self) -> None:
        file_path = self.repo_root / "widget.tsx"
        content = "import React from 'react';\nconst Widget = () => {\n  return null;\n};\n"
        file_path.write_text(content, encoding="utf-8")

        node = await self.parser.parse_file(file_path, self.repo_root)

        self.assertIsNotNone(node)
        assert node is not None
        self.assertEqual(node.path, "widget.tsx")
        self.assertEqual(node.language, LanguageType.TYPESCRIPT)
        self.assertEqual(node.size, len(content))
        self.assertEqual(node.imports, ["react"])
        self.assertEqual([el.name for el in node.elements], ["Widget"])

    async def test_parse_file_returns_none_for_unsupported_extension(self) -> None:
        file_path = self.repo_root / "README.md"
        file_path.write_text("# Docs\n", encoding="utf-8")

        node = await self.parser.parse_file(file_path, self.repo_root)

        self.assertIsNone(node)

    async def test_parse_file_returns_none_for_empty_file(self) -> None:
        file_path = self.repo_root / "empty.py"
        file_path.write_text("", encoding="utf-8")

        node = await self.parser.parse_file(file_path, self.repo_root)

        self.assertIsNone(node)

    async def test_parse_file_returns_none_for_missing_file(self) -> None:
        missing = self.repo_root / "does_not_exist.py"

        with self.assertLogs("app.services.parser_service", level="WARNING"):
            node = await self.parser.parse_file(missing, self.repo_root)

        self.assertIsNone(node)

    async def test_parse_file_returns_none_for_invalid_utf8(self) -> None:
        binary_file = self.repo_root / "corrupt.py"
        binary_file.write_bytes(b"\xff\xfe\x00\x80")

        with self.assertLogs("app.services.parser_service", level="WARNING"):
            node = await self.parser.parse_file(binary_file, self.repo_root)

        self.assertIsNone(node)

    async def test_parse_file_returns_none_when_outside_repo_root(self) -> None:
        with tempfile.TemporaryDirectory() as other_dir:
            outside_file = Path(other_dir) / "outside.py"
            outside_file.write_text("def f():\n    pass\n", encoding="utf-8")

            with self.assertLogs("app.services.parser_service", level="WARNING"):
                node = await self.parser.parse_file(outside_file, self.repo_root)

        self.assertIsNone(node)

    async def test_parse_file_with_python_syntax_error_returns_empty_elements(self) -> None:
        file_path = self.repo_root / "bad.py"
        content = "def oops(:\n    pass\n"
        file_path.write_text(content, encoding="utf-8")

        node = await self.parser.parse_file(file_path, self.repo_root)

        self.assertIsNotNone(node)
        assert node is not None
        self.assertEqual(node.language, LanguageType.PYTHON)
        self.assertEqual(node.elements, [])
        self.assertEqual(node.imports, [])

    def test_get_parser_service_returns_singleton(self) -> None:
        first = get_parser_service()
        second = get_parser_service()

        self.assertIsInstance(first, ParserService)
        self.assertIs(first, second)


if __name__ == "__main__":
    unittest.main()
