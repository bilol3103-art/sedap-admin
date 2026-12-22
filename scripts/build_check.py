"""Static build & integrity check for frontend ES modules, CSS, and SQLite schema."""

from pathlib import Path
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from server.db import connect_db, init_db  # noqa: E402

IMPORT_RE = re.compile(r"""(?:import|export)\s+[^'"]*?from\s+['"]([^'"]+)['"]""")


def main() -> int:
    errors = []

    index_file = ROOT / "src" / "index.html"
    if not index_file.exists():
        errors.append("Missing src/index.html")
    else:
        html = index_file.read_text(encoding="utf-8")
        for href in re.findall(r"""href=['"](/[^'"]+)['"]""", html):
            if not (ROOT / "src" / href.lstrip("/")).exists():
                errors.append(f"Broken stylesheet link in index.html: {href}")
        for src in re.findall(r"""src=['"](/[^'"]+)['"]""", html):
            if not (ROOT / "src" / src.lstrip("/")).exists():
                errors.append(f"Broken script link in index.html: {src}")

    tokens_css = ROOT / "src" / "styles" / "tokens.css"
    if not tokens_css.exists():
        errors.append("Missing src/styles/tokens.css")
    else:
        css = tokens_css.read_text(encoding="utf-8")
        if '[data-theme="dark"]' not in css:
            errors.append("Missing dark theme tokens in src/styles/tokens.css")

    for js_file in sorted((ROOT / "src").rglob("*.js")):
        text = js_file.read_text(encoding="utf-8")
        for match in IMPORT_RE.finditer(text):
            target = match.group(1)
            if not target.startswith("."):
                continue
            resolved = (js_file.parent / target).resolve()
            if not resolved.exists():
                errors.append(f"Unresolved ES import in {js_file.relative_to(ROOT)}: {target}")

    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "verify.db"
        init_db(db_path, seed_demo=True)
        conn = connect_db(db_path)
        try:
            tables = {
                row[0]
                for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            }
            expected = {
                "users",
                "sessions",
                "categories",
                "foods",
                "customers",
                "orders",
                "order_items",
                "reviews",
                "wallet_transactions",
            }
            missing = expected - tables
            if missing:
                errors.append(f"Missing SQLite tables: {sorted(missing)}")
            fk_issues = conn.execute("PRAGMA foreign_key_check").fetchall()
            if fk_issues:
                errors.append(f"Foreign key violations in seed data: {fk_issues}")
        finally:
            conn.close()

    if errors:
        print("BUILD CHECK FAILED:")
        for err in errors:
            print(f"  - {err}")
        return 1

    print("BUILD CHECK OK: HTML assets, ES module graph, theme tokens, and SQLite schema verified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
