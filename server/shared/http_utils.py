"""HTTP request context and response helpers."""

from dataclasses import dataclass
from http.cookies import SimpleCookie
import sqlite3
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs

from server.config import Config
from server.shared.errors import ForbiddenError, UnauthorizedError
from server.shared.security import SESSION_COOKIE_NAME


@dataclass
class RequestContext:
    method: str
    path: str
    query: Dict[str, List[str]]
    headers: Dict[str, str]
    body: Dict[str, Any]
    params: Dict[str, str]
    conn: sqlite3.Connection
    config: Config
    user: Optional[Dict[str, Any]] = None

    def query_param(self, key: str, default: str = "") -> str:
        values = self.query.get(key)
        return values[0].strip() if values and values[0] is not None else default

    def session_token(self) -> Optional[str]:
        cookie_header = self.headers.get("cookie", "")
        if not cookie_header:
            return None
        cookie = SimpleCookie()
        try:
            cookie.load(cookie_header)
        except Exception:
            return None
        morsel = cookie.get(SESSION_COOKIE_NAME)
        return morsel.value if morsel else None

    def require_user(self) -> Dict[str, Any]:
        if not self.user:
            raise UnauthorizedError()
        return self.user

    def require_admin(self) -> Dict[str, Any]:
        user = self.require_user()
        if user["role"] != "admin":
            raise ForbiddenError("Bu amal faqat administrator uchun ruxsat etilgan")
        return user


@dataclass
class Response:
    status: int
    payload: Dict[str, Any]
    headers: Optional[Dict[str, str]] = None


def build_session_cookie(token: str, max_age: int, secure: bool) -> str:
    parts = [
        f"{SESSION_COOKIE_NAME}={token}",
        "Path=/",
        "HttpOnly",
        "SameSite=Lax",
        f"Max-Age={max_age}",
    ]
    if secure:
        parts.append("Secure")
    return "; ".join(parts)


def clear_session_cookie(secure: bool) -> str:
    return build_session_cookie("", 0, secure)


def parse_query_string(raw_query: str) -> Dict[str, List[str]]:
    return parse_qs(raw_query, keep_blank_values=False)
