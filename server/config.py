"""Environment configuration loader for Sedap backend."""

from dataclasses import dataclass
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Config:
    host: str
    port: int
    db_path: Path
    static_dir: Path
    session_ttl_hours: int
    cookie_secure: bool
    seed_demo: bool


def load_config() -> Config:
    raw_db = os.environ.get("SEDAP_DB_PATH", "data/sedap.db")
    db_path = Path(raw_db)
    if not db_path.is_absolute():
        db_path = BASE_DIR / db_path

    return Config(
        host=os.environ.get("SEDAP_HOST", "0.0.0.0"),
        port=int(os.environ.get("PORT", os.environ.get("SEDAP_PORT", "8080"))),
        db_path=db_path,
        static_dir=BASE_DIR / "src",
        session_ttl_hours=int(os.environ.get("SEDAP_SESSION_TTL_HOURS", "24")),
        cookie_secure=os.environ.get("SEDAP_COOKIE_SECURE", "0") == "1",
        seed_demo=os.environ.get("SEDAP_SEED_DEMO", "1") == "1",
    )
