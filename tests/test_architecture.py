"""Architecture boundary tests enforcing ARCHITECTURE.md rules."""

import ast
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parent.parent
IMPORT_RE = re.compile(r"""(?:import|export)\s+[^'"]*?from\s+['"]([^'"]+)['"]""")


class ArchitectureBoundaryTests(unittest.TestCase):
    def test_backend_shared_does_not_import_modules(self) -> None:
        shared_dir = ROOT / "server" / "shared"
        for py_file in shared_dir.glob("*.py"):
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    self.assertFalse(
                        node.module.startswith("server.modules"),
                        f"{py_file.name} must not import {node.module}",
                    )

    def test_frontend_shared_does_not_import_pages_or_features(self) -> None:
        shared_dir = ROOT / "src" / "shared"
        for js_file in shared_dir.rglob("*.js"):
            text = js_file.read_text(encoding="utf-8")
            for match in IMPORT_RE.finditer(text):
                target = match.group(1)
                self.assertNotIn("/pages/", target, f"{js_file} must not import pages")
                self.assertNotIn("/features/", target, f"{js_file} must not import features")

    def test_frontend_pages_do_not_call_fetch_directly(self) -> None:
        pages_dir = ROOT / "src" / "pages"
        for js_file in pages_dir.rglob("*.js"):
            text = js_file.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"\bfetch\s*\(", text), f"{js_file} must use src/features/* API")

    def test_architecture_document_has_all_8_sections(self) -> None:
        doc = (ROOT / "ARCHITECTURE.md").read_text(encoding="utf-8")
        for idx in range(1, 9):
            self.assertIn(f"## {idx}.", doc)


if __name__ == "__main__":
    unittest.main()
