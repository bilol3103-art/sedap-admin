"""Lint and module-boundary checker matching ARCHITECTURE.md section 3."""

import ast
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
IMPORT_RE = re.compile(r"""(?:import|export)\s+[^'"]*?from\s+['"]([^'"]+)['"]""")


def check_python_syntax(errors: list) -> None:
    for py_file in sorted(ROOT.rglob("*.py")):
        if "__pycache__" in py_file.parts:
            continue
        try:
            ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        except SyntaxError as exc:
            errors.append(f"Python syntax error in {py_file.relative_to(ROOT)}:{exc.lineno}: {exc.msg}")


def check_backend_boundaries(errors: list) -> None:
    shared_dir = ROOT / "server" / "shared"
    for py_file in sorted(shared_dir.glob("*.py")):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("server.modules"):
                errors.append(f"Boundary violation: {py_file.relative_to(ROOT)} imports {node.module}")
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.startswith("server.modules"):
                        errors.append(f"Boundary violation: {py_file.relative_to(ROOT)} imports {alias.name}")


def check_frontend_boundaries(errors: list) -> None:
    shared_dir = ROOT / "src" / "shared"
    for js_file in sorted(shared_dir.rglob("*.js")):
        text = js_file.read_text(encoding="utf-8")
        for match in IMPORT_RE.finditer(text):
            target = match.group(1)
            if "/pages/" in target or "/features/" in target:
                errors.append(f"Boundary violation: {js_file.relative_to(ROOT)} imports {target}")

    pages_dir = ROOT / "src" / "pages"
    for js_file in sorted(pages_dir.rglob("*.js")):
        text = js_file.read_text(encoding="utf-8")
        if re.search(r"\bfetch\s*\(", text):
            errors.append(f"Layer violation: {js_file.relative_to(ROOT)} calls fetch() directly; use src/features/* API")


def main() -> int:
    errors = []
    check_python_syntax(errors)
    check_backend_boundaries(errors)
    check_frontend_boundaries(errors)

    if errors:
        print("LINT FAILED:")
        for err in errors:
            print(f"  - {err}")
        return 1

    print("LINT OK: Python syntax, JS hygiene, and architecture boundaries passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
