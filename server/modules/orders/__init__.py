"""Orders module: server-side pricing, strict status transitions, atomic wallet ledger."""

import sqlite3
from typing import Any, Dict, List, Set

from server.router import Router
from server.shared.errors import NotFoundError, ValidationError
from server.shared.http_utils import RequestContext, Response
from server.shared.security import utc_iso
from server.shared.validators import ensure_no_errors, optional_str, require_enum, require_int

ORDER_TYPES: Set[str] = {"delivery", "dine_in", "takeaway"}
ORDER_STATUSES: Set[str] = {"pending", "preparing", "delivered", "cancelled"}
ALLOWED_TRANSITIONS: Dict[str, Set[str]] = {
    "pending": {"preparing", "cancelled"},
    "preparing": {"delivered", "cancelled"},
    "delivered": set(),
    "cancelled": set(),
}


def _fetch_order_items(conn: sqlite3.Connection, order_id: int) -> List[Dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT id, food_id, food_name_snapshot, unit_price, quantity, line_total
        FROM order_items
        WHERE order_id = ?
        ORDER BY id
        """,
        (order_id,),
    ).fetchall()
    return [
        {
            "id": r["id"],
            "foodId": r["food_id"],
            "foodName": r["food_name_snapshot"],
            "unitPrice": int(r["unit_price"]),
            "quantity": int(r["quantity"]),
            "lineTotal": int(r["line_total"]),
        }
        for r in rows
    ]


def _serialize_order(row: sqlite3.Row, items: List[Dict[str, Any]] = None) -> Dict[str, Any]:
    data = {
        "id": row["id"],
        "orderCode": row["order_code"],
        "customerId": row["customer_id"],
        "customerName": row["customer_name"],
        "customerPhone": row["customer_phone"],
        "customerAddress": row["customer_address"],
        "createdById": row["created_by"],
        "createdByName": row["created_by_name"],
        "orderType": row["order_type"],
        "status": row["status"],
        "allowedNextStatuses": sorted(ALLOWED_TRANSITIONS.get(row["status"], set())),
        "totalAmount": int(row["total_amount"]),
        "itemsCount": int(row["items_count"]) if "items_count" in row.keys() else len(items or []),
        "note": row["note"],
        "createdAt": row["created_at"],
        "updatedAt": row["updated_at"],
    }
    if items is not None:
        data["items"] = items
    return data


def _fetch_order_row(conn: sqlite3.Connection, order_id: int) -> sqlite3.Row:
    row = conn.execute(
        """
        SELECT o.*,
               c.full_name AS customer_name, c.phone AS customer_phone, c.address AS customer_address,
               u.name AS created_by_name,
               COALESCE((SELECT SUM(oi.quantity) FROM order_items oi WHERE oi.order_id = o.id), 0) AS items_count
        FROM orders o
        JOIN customers c ON c.id = o.customer_id
        JOIN users u ON u.id = o.created_by
        WHERE o.id = ?
        """,
        (order_id,),
    ).fetchone()
    if not row:
        raise NotFoundError("Buyurtma topilmadi")
    return row


def list_orders_handler(ctx: RequestContext) -> Response:
    ctx.require_user()
    status = ctx.query_param("status")
    order_type = ctx.query_param("type")
    search = ctx.query_param("search").lower()

    clauses: List[str] = []
    params: List[Any] = []
    if status and status != "all":
        clauses.append("o.status = ?")
        params.append(status)
    if order_type and order_type != "all":
        clauses.append("o.order_type = ?")
        params.append(order_type)
    if search:
        clauses.append("(LOWER(o.order_code) LIKE ? OR LOWER(c.full_name) LIKE ? OR LOWER(c.phone) LIKE ?)")
        like_term = f"%{search}%"
        params.extend([like_term, like_term, like_term])

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = ctx.conn.execute(
        f"""
        SELECT o.*,
               c.full_name AS customer_name, c.phone AS customer_phone, c.address AS customer_address,
               u.name AS created_by_name,
               COALESCE((SELECT SUM(oi.quantity) FROM order_items oi WHERE oi.order_id = o.id), 0) AS items_count
        FROM orders o
        JOIN customers c ON c.id = o.customer_id
        JOIN users u ON u.id = o.created_by
        {where_sql}
        ORDER BY o.created_at DESC, o.id DESC
        """,
        params,
    ).fetchall()
    return Response(200, {"orders": [_serialize_order(r) for r in rows]})


def get_order_handler(ctx: RequestContext) -> Response:
    ctx.require_user()
    order_id = _parse_id(ctx.params["id"])
    row = _fetch_order_row(ctx.conn, order_id)
    items = _fetch_order_items(ctx.conn, order_id)
    return Response(200, {"order": _serialize_order(row, items)})


def create_order_handler(ctx: RequestContext) -> Response:
    user = ctx.require_user()
    fields: Dict[str, str] = {}
    customer_id = require_int(ctx.body, "customerId", "Mijoz", fields, min_val=1, max_val=999999)
    order_type = require_enum(ctx.body, "orderType", "Buyurtma turi", ORDER_TYPES, fields)
    note = optional_str(ctx.body, "note", "Izoh", fields, max_len=400)
    raw_items = ctx.body.get("items")

    if customer_id is not None:
        cust = ctx.conn.execute("SELECT id FROM customers WHERE id = ?", (customer_id,)).fetchone()
        if not cust:
            fields["customerId"] = "Tanlangan mijoz topilmadi"

    resolved_items: List[Dict[str, Any]] = []
    if not isinstance(raw_items, list) or len(raw_items) == 0:
        fields["items"] = "Kamida 1 ta taom tanlanishi shart"
    else:
        for idx, item in enumerate(raw_items):
            if not isinstance(item, dict):
                fields["items"] = f"{idx + 1}-taom ma’lumoti noto‘g‘ri"
                break
            item_fields: Dict[str, str] = {}
            food_id = require_int(item, "foodId", "Taom", item_fields, min_val=1, max_val=999999)
            quantity = require_int(item, "quantity", "Miqdor", item_fields, min_val=1, max_val=100)
            if item_fields:
                fields["items"] = next(iter(item_fields.values()))
                break
            food = ctx.conn.execute(
                "SELECT id, name, price, is_available FROM foods WHERE id = ?",
                (food_id,),
            ).fetchone()
            if not food:
                fields["items"] = f"{idx + 1}-taom bazada topilmadi"
                break
            if not food["is_available"]:
                fields["items"] = f"'{food['name']}' hozir mavjud emas"
                break
            unit_price = int(food["price"])
            resolved_items.append(
                {
                    "food_id": food["id"],
                    "food_name_snapshot": food["name"],
                    "unit_price": unit_price,
                    "quantity": int(quantity),
                    "line_total": unit_price * int(quantity),
                }
            )

    ensure_no_errors(fields)

    total_amount = sum(item["line_total"] for item in resolved_items)
    next_num = ctx.conn.execute("SELECT COALESCE(MAX(id), 0) + 1001 FROM orders").fetchone()[0]
    order_code = f"ORD-{next_num}"
    while ctx.conn.execute("SELECT 1 FROM orders WHERE order_code = ?", (order_code,)).fetchone():
        next_num += 1
        order_code = f"ORD-{next_num}"

    now_iso = utc_iso()
    try:
        cur = ctx.conn.execute(
            """
            INSERT INTO orders (order_code, customer_id, created_by, order_type, status, total_amount, note, created_at, updated_at)
            VALUES (?, ?, ?, ?, 'pending', ?, ?, ?, ?)
            """,
            (order_code, customer_id, user["id"], order_type, total_amount, note, now_iso, now_iso),
        )
        order_id = int(cur.lastrowid)
        for item in resolved_items:
            ctx.conn.execute(
                """
                INSERT INTO order_items (order_id, food_id, food_name_snapshot, unit_price, quantity, line_total)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    order_id,
                    item["food_id"],
                    item["food_name_snapshot"],
                    item["unit_price"],
                    item["quantity"],
                    item["line_total"],
                ),
            )
        ctx.conn.commit()
    except Exception:
        ctx.conn.rollback()
        raise

    row = _fetch_order_row(ctx.conn, order_id)
    return Response(201, {"order": _serialize_order(row, _fetch_order_items(ctx.conn, order_id))})


def update_order_status_handler(ctx: RequestContext) -> Response:
    user = ctx.require_user()
    order_id = _parse_id(ctx.params["id"])
    existing = _fetch_order_row(ctx.conn, order_id)

    fields: Dict[str, str] = {}
    new_status = require_enum(ctx.body, "status", "Holat", ORDER_STATUSES, fields)
    ensure_no_errors(fields)

    current_status = existing["status"]
    if new_status == current_status:
        return Response(200, {"order": _serialize_order(existing, _fetch_order_items(ctx.conn, order_id))})

    allowed = ALLOWED_TRANSITIONS.get(current_status, set())
    if new_status not in allowed:
        raise ValidationError(
            f"'{current_status}' holatidan '{new_status}' holatiga o‘tib bo‘lmaydi",
            {"status": "Ruxsat etilmagan holat o‘tishi"},
        )

    now_iso = utc_iso()
    try:
        ctx.conn.execute(
            "UPDATE orders SET status = ?, updated_at = ? WHERE id = ?",
            (new_status, now_iso, order_id),
        )
        # Idempotent income entry in wallet when order is delivered
        if new_status == "delivered" and int(existing["total_amount"]) > 0:
            already = ctx.conn.execute(
                "SELECT id FROM wallet_transactions WHERE reference_order_id = ?",
                (order_id,),
            ).fetchone()
            if not already:
                ctx.conn.execute(
                    """
                    INSERT INTO wallet_transactions (type, amount, reference_order_id, description, created_by, created_at)
                    VALUES ('income', ?, ?, ?, ?, ?)
                    """,
                    (
                        int(existing["total_amount"]),
                        order_id,
                        f"{existing['order_code']} yetkazilgan buyurtma to‘lovi",
                        user["id"],
                        now_iso,
                    ),
                )
        ctx.conn.commit()
    except Exception:
        ctx.conn.rollback()
        raise

    updated = _fetch_order_row(ctx.conn, order_id)
    return Response(200, {"order": _serialize_order(updated, _fetch_order_items(ctx.conn, order_id))})


def _parse_id(raw: str) -> int:
    try:
        val = int(raw)
        if val <= 0:
            raise ValueError
        return val
    except ValueError:
        raise ValidationError("Noto‘g‘ri identifikator")


def register_routes(router: Router) -> None:
    router.add("GET", "/api/orders", list_orders_handler)
    router.add("GET", "/api/orders/:id", get_order_handler)
    router.add("POST", "/api/orders", create_order_handler)
    router.add("PATCH", "/api/orders/:id/status", update_order_status_handler)
