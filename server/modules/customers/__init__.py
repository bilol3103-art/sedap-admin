"""Customers CRUD and order history module."""

import sqlite3
from typing import Any, Dict, List

from server.router import Router
from server.shared.errors import ConflictError, NotFoundError, ValidationError
from server.shared.http_utils import RequestContext, Response
from server.shared.security import utc_iso
from server.shared.validators import (
    ensure_no_errors,
    optional_str,
    require_str,
    validate_email,
    validate_phone,
)


def _serialize_customer(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "fullName": row["full_name"],
        "phone": row["phone"],
        "email": row["email"],
        "address": row["address"],
        "notes": row["notes"],
        "ordersCount": int(row["orders_count"]),
        "totalSpent": int(row["total_spent"]),
        "lastOrderAt": row["last_order_at"],
        "createdAt": row["created_at"],
        "updatedAt": row["updated_at"],
    }


def _fetch_customer(conn: sqlite3.Connection, customer_id: int) -> sqlite3.Row:
    row = conn.execute(
        """
        SELECT c.*,
               COUNT(o.id) AS orders_count,
               COALESCE(SUM(CASE WHEN o.status = 'delivered' THEN o.total_amount ELSE 0 END), 0) AS total_spent,
               MAX(o.created_at) AS last_order_at
        FROM customers c
        LEFT JOIN orders o ON o.customer_id = c.id
        WHERE c.id = ?
        GROUP BY c.id
        """,
        (customer_id,),
    ).fetchone()
    if not row:
        raise NotFoundError("Mijoz topilmadi")
    return row


def list_customers_handler(ctx: RequestContext) -> Response:
    ctx.require_user()
    search = ctx.query_param("search").lower()
    clauses: List[str] = []
    params: List[Any] = []
    if search:
        clauses.append("(LOWER(c.full_name) LIKE ? OR LOWER(c.phone) LIKE ? OR LOWER(c.address) LIKE ?)")
        like_term = f"%{search}%"
        params.extend([like_term, like_term, like_term])

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = ctx.conn.execute(
        f"""
        SELECT c.*,
               COUNT(o.id) AS orders_count,
               COALESCE(SUM(CASE WHEN o.status = 'delivered' THEN o.total_amount ELSE 0 END), 0) AS total_spent,
               MAX(o.created_at) AS last_order_at
        FROM customers c
        LEFT JOIN orders o ON o.customer_id = c.id
        {where_sql}
        GROUP BY c.id
        ORDER BY total_spent DESC, c.id DESC
        """,
        params,
    ).fetchall()
    return Response(200, {"customers": [_serialize_customer(r) for r in rows]})


def get_customer_handler(ctx: RequestContext) -> Response:
    ctx.require_user()
    customer_id = _parse_id(ctx.params["id"])
    row = _fetch_customer(ctx.conn, customer_id)
    orders_rows = ctx.conn.execute(
        """
        SELECT id, order_code, order_type, status, total_amount, created_at
        FROM orders
        WHERE customer_id = ?
        ORDER BY created_at DESC
        LIMIT 20
        """,
        (customer_id,),
    ).fetchall()
    orders = [
        {
            "id": o["id"],
            "orderCode": o["order_code"],
            "orderType": o["order_type"],
            "status": o["status"],
            "totalAmount": int(o["total_amount"]),
            "createdAt": o["created_at"],
        }
        for o in orders_rows
    ]
    return Response(200, {"customer": _serialize_customer(row), "orders": orders})


def create_customer_handler(ctx: RequestContext) -> Response:
    ctx.require_user()
    fields: Dict[str, str] = {}
    full_name = require_str(ctx.body, "fullName", "F.I.Sh", fields, min_len=2, max_len=120)
    phone = require_str(ctx.body, "phone", "Telefon", fields, min_len=7, max_len=24)
    email = optional_str(ctx.body, "email", "Email", fields, max_len=160)
    address = optional_str(ctx.body, "address", "Manzil", fields, max_len=250)
    notes = optional_str(ctx.body, "notes", "Izoh", fields, max_len=400)

    if phone:
        validate_phone(phone, "phone", fields)
    validate_email(email, "email", fields, required=False)
    ensure_no_errors(fields)

    exists = ctx.conn.execute("SELECT id FROM customers WHERE phone = ?", (phone,)).fetchone()
    if exists:
        raise ConflictError("Bu telefon raqami bilan mijoz allaqachon mavjud", {"phone": "Telefon raqami band"})

    now_iso = utc_iso()
    cur = ctx.conn.execute(
        """
        INSERT INTO customers (full_name, phone, email, address, notes, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (full_name, phone, email, address, notes, now_iso, now_iso),
    )
    ctx.conn.commit()
    return Response(201, {"customer": _serialize_customer(_fetch_customer(ctx.conn, int(cur.lastrowid)))})


def update_customer_handler(ctx: RequestContext) -> Response:
    ctx.require_user()
    customer_id = _parse_id(ctx.params["id"])
    existing = _fetch_customer(ctx.conn, customer_id)

    fields: Dict[str, str] = {}
    full_name = existing["full_name"]
    phone = existing["phone"]
    email = existing["email"]
    address = existing["address"]
    notes = existing["notes"]

    if "fullName" in ctx.body:
        full_name = require_str(ctx.body, "fullName", "F.I.Sh", fields, min_len=2, max_len=120)
    if "phone" in ctx.body:
        phone = require_str(ctx.body, "phone", "Telefon", fields, min_len=7, max_len=24)
        validate_phone(phone, "phone", fields)
    if "email" in ctx.body:
        email = optional_str(ctx.body, "email", "Email", fields, max_len=160)
        validate_email(email, "email", fields, required=False)
    if "address" in ctx.body:
        address = optional_str(ctx.body, "address", "Manzil", fields, max_len=250)
    if "notes" in ctx.body:
        notes = optional_str(ctx.body, "notes", "Izoh", fields, max_len=400)

    ensure_no_errors(fields)

    dup = ctx.conn.execute(
        "SELECT id FROM customers WHERE phone = ? AND id != ?",
        (phone, customer_id),
    ).fetchone()
    if dup:
        raise ConflictError("Bu telefon raqami boshqa mijozga biriktirilgan", {"phone": "Telefon raqami band"})

    ctx.conn.execute(
        """
        UPDATE customers
        SET full_name = ?, phone = ?, email = ?, address = ?, notes = ?, updated_at = ?
        WHERE id = ?
        """,
        (full_name, phone, email, address, notes, utc_iso(), customer_id),
    )
    ctx.conn.commit()
    return Response(200, {"customer": _serialize_customer(_fetch_customer(ctx.conn, customer_id))})


def _parse_id(raw: str) -> int:
    try:
        val = int(raw)
        if val <= 0:
            raise ValueError
        return val
    except ValueError:
        raise ValidationError("Noto‘g‘ri identifikator")


def register_routes(router: Router) -> None:
    router.add("GET", "/api/customers", list_customers_handler)
    router.add("GET", "/api/customers/:id", get_customer_handler)
    router.add("POST", "/api/customers", create_customer_handler)
    router.add("PATCH", "/api/customers/:id", update_customer_handler)
