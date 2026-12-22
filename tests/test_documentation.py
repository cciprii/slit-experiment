"""Check documentation without importing or launching application modules."""

import ast
import unittest
from pathlib import Path


class DocumentationTests(unittest.TestCase):
    """Enforce the project's function documentation convention."""

    def test_function_docstrings(self):
        """Identify undocumented functions, including methods and nested callbacks."""
        root = Path(__file__).resolve().parents[1]
        paths = [*root.glob("*.py"), *root.glob("slit/**/*.py"), *root.glob("tests/**/*.py")]
        for path in sorted(paths):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    with self.subTest(file=path.relative_to(root), line=node.lineno, name=node.name):
                        self.assertTrue((ast.get_docstring(node) or "").strip(), "Missing docstring")
