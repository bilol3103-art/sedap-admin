"""Authentication module: login, logout, session lookup."""

import sqlite3
from typing import Any, Dict, Optional

from server.router import Router
from server.shared.errors import UnauthorizedError
from server.shared.http_utils import (
    RequestContext,
    Response,
    build_session_cookie,
    clear_session_cookie,
)
from server.shared.security import (
    create_session_token,
    hash_session_token,
    parse_utc_iso,
    utc_iso,
    utc_now,
    verify_password,
)
from server.shared.validators import ensure_no_errors, require_str, validate_email


def serialize_user(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "email": row["email"],
        "name": row["name"],
        "role": row["role"],
        "createdAt": row["created_at"],
    }


def load_session_user(conn: sqlite3.Connection, raw_token: Optional[str]) -> Optional[Dict[str, Any]]:
    if not raw_token:
        return None
    token_hash = hash_session_token(raw_token)
    row = conn.execute(
        """
        SELECT u.id, u.email, u.name, u.role, u.created_at, s.expires_at
        FROM sessions s
        JOIN users u ON u.id = s.user_id
        WHERE s.token_hash = ?
        """,
        (token_hash,),
    ).fetchone()
    if not row:
        return None
    if parse_utc_iso(row["expires_at"]) <= utc_now():
        conn.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))
        conn.commit()
        return None
    return serialize_user(row)


def login_handler(ctx: RequestContext) -> Response:
    fields: Dict[str, str] = {}
    email = require_str(ctx.body, "email", "Email", fields, min_len=3, max_len=160).lower()
    password = require_str(ctx.body, "password", "Parol", fields, min_len=1, max_len=160)
    validate_email(email, "email", fields, required=True)
    ensure_no_errors(fields)

    row = ctx.conn.execute(
        "SELECT id, email, name, role, password_hash, created_at FROM users WHERE email = ?",
        (email,),
    ).fetchone()
    if not row or not verify_password(password, row["password_hash"]):
        raise UnauthorizedError("Email yoki parol noto‘g‘ri")

    raw_token, token_hash, expires_at = create_session_token(ctx.config.session_ttl_hours)
    ctx.conn.execute(
        "INSERT INTO sessions (token_hash, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
        (token_hash, row["id"], utc_iso(), expires_at),
    )
    ctx.conn.commit()

    cookie = build_session_cookie(
        raw_token,
        max_age=ctx.config.session_ttl_hours * 3600,
        secure=ctx.config.cookie_secure,
    )
    return Response(
        200,
        {"user": serialize_user(row)},
        headers={"Set-Cookie": cookie},
    )


def logout_handler(ctx: RequestContext) -> Response:
    raw_token = ctx.session_token()
    if raw_token:
        ctx.conn.execute("DELETE FROM sessions WHERE token_hash = ?", (hash_session_token(raw_token),))
        ctx.conn.commit()
    cookie = clear_session_cookie(ctx.config.cookie_secure)
    return Response(200, {"ok": True}, headers={"Set-Cookie": cookie})


def me_handler(ctx: RequestContext) -> Response:
    user = ctx.require_user()
    return Response(200, {"user": user})


def register_routes(router: Router) -> None:
    router.add("POST", "/api/auth/login", login_handler)
    router.add("POST", "/api/auth/logout", logout_handler)
    router.add("GET", "/api/auth/me", me_handler)
