"""Foods / menu CRUD module with admin RBAC enforcement."""

import sqlite3
from typing import Any, Dict, List

from server.router import Router
from server.shared.errors import ConflictError, NotFoundError, ValidationError
from server.shared.http_utils import RequestContext, Response
from server.shared.security import utc_iso
from server.shared.validators import ensure_no_errors, optional_str, require_int, require_str

VALID_IMAGE_KEYS = {
    "plov",
    "lagman",
    "skewer",
    "somsa",
    "burger",
    "pizza",
    "salad",
    "soup",
    "drink",
    "tea",
    "cake",
    "cheesecake",
}


def _serialize_food(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "categoryId": row["category_id"],
        "categoryName": row["category_name"],
        "categorySlug": row["category_slug"],
        "categoryColor": row["category_color"],
        "name": row["name"],
        "description": row["description"],
        "price": int(row["price"]),
        "imageKey": row["image_key"],
        "isAvailable": bool(row["is_available"]),
        "rating": round(float(row["rating"]), 1),
        "ordersCount": int(row["orders_count"]) if "orders_count" in row.keys() else 0,
        "createdAt": row["created_at"],
        "updatedAt": row["updated_at"],
    }


def _fetch_food(conn: sqlite3.Connection, food_id: int) -> sqlite3.Row:
    row = conn.execute(
        """
        SELECT f.*, c.name AS category_name, c.slug AS category_slug, c.color AS category_color,
               COALESCE((SELECT SUM(oi.quantity) FROM order_items oi WHERE oi.food_id = f.id), 0) AS orders_count
        FROM foods f
        JOIN categories c ON c.id = f.category_id
        WHERE f.id = ?
        """,
        (food_id,),
    ).fetchone()
    if not row:
        raise NotFoundError("Taom topilmadi")
    return row


def list_categories_handler(ctx: RequestContext) -> Response:
    ctx.require_user()
    rows = ctx.conn.execute(
        """
        SELECT c.id, c.name, c.slug, c.color, COUNT(f.id) AS foods_count
        FROM categories c
        LEFT JOIN foods f ON f.category_id = c.id
        GROUP BY c.id
        ORDER BY c.id
        """
    ).fetchall()
    return Response(
        200,
        {
            "categories": [
                {
                    "id": r["id"],
                    "name": r["name"],
                    "slug": r["slug"],
                    "color": r["color"],
                    "foodsCount": int(r["foods_count"]),
                }
                for r in rows
            ]
        },
    )


def list_foods_handler(ctx: RequestContext) -> Response:
    ctx.require_user()
    category = ctx.query_param("category")
    search = ctx.query_param("search").lower()
    available = ctx.query_param("available")

    clauses: List[str] = []
    params: List[Any] = []

    if category and category != "all":
        clauses.append("(c.slug = ? OR CAST(c.id AS TEXT) = ?)")
        params.extend([category, category])
    if search:
        clauses.append("(LOWER(f.name) LIKE ? OR LOWER(f.description) LIKE ?)")
        like_term = f"%{search}%"
        params.extend([like_term, like_term])
    if available in ("1", "true"):
        clauses.append("f.is_available = 1")
    elif available in ("0", "false"):
        clauses.append("f.is_available = 0")

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = ctx.conn.execute(
        f"""
        SELECT f.*, c.name AS category_name, c.slug AS category_slug, c.color AS category_color,
               COALESCE((SELECT SUM(oi.quantity) FROM order_items oi WHERE oi.food_id = f.id), 0) AS orders_count
        FROM foods f
        JOIN categories c ON c.id = f.category_id
        {where_sql}
        ORDER BY f.is_available DESC, orders_count DESC, f.id DESC
        """,
        params,
    ).fetchall()
    return Response(200, {"foods": [_serialize_food(r) for r in rows]})


def get_food_handler(ctx: RequestContext) -> Response:
    ctx.require_user()
    food_id = _parse_id(ctx.params["id"])
    row = _fetch_food(ctx.conn, food_id)
    return Response(200, {"food": _serialize_food(row)})


def create_food_handler(ctx: RequestContext) -> Response:
    ctx.require_admin()
    fields: Dict[str, str] = {}
    name = require_str(ctx.body, "name", "Taom nomi", fields, min_len=2, max_len=120)
    description = optional_str(ctx.body, "description", "Tavsif", fields, max_len=400)
    price = require_int(ctx.body, "price", "Narx", fields, min_val=1000, max_val=50_000_000)
    category_id = require_int(ctx.body, "categoryId", "Kategoriya", fields, min_val=1, max_val=9999)
    image_key = ctx.body.get("imageKey", "plov")
    if image_key not in VALID_IMAGE_KEYS:
        image_key = "plov"
    is_available = 1 if ctx.body.get("isAvailable", True) else 0

    if category_id is not None:
        cat = ctx.conn.execute("SELECT id FROM categories WHERE id = ?", (category_id,)).fetchone()
        if not cat:
            fields["categoryId"] = "Tanlangan kategoriya mavjud emas"

    ensure_no_errors(fields)

    now_iso = utc_iso()
    cur = ctx.conn.execute(
        """
        INSERT INTO foods (category_id, name, description, price, image_key, is_available, rating, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, 4.8, ?, ?)
        """,
        (category_id, name, description, price, image_key, is_available, now_iso, now_iso),
    )
    ctx.conn.commit()
    row = _fetch_food(ctx.conn, int(cur.lastrowid))
    return Response(201, {"food": _serialize_food(row)})


def update_food_handler(ctx: RequestContext) -> Response:
    ctx.require_admin()
    food_id = _parse_id(ctx.params["id"])
    existing = _fetch_food(ctx.conn, food_id)

    fields: Dict[str, str] = {}
    name = existing["name"]
    description = existing["description"]
    price = int(existing["price"])
    category_id = int(existing["category_id"])
    image_key = existing["image_key"]
    is_available = int(existing["is_available"])

    if "name" in ctx.body:
        name = require_str(ctx.body, "name", "Taom nomi", fields, min_len=2, max_len=120)
    if "description" in ctx.body:
        description = optional_str(ctx.body, "description", "Tavsif", fields, max_len=400)
    if "price" in ctx.body:
        parsed_price = require_int(ctx.body, "price", "Narx", fields, min_val=1000, max_val=50_000_000)
        if parsed_price is not None:
            price = parsed_price
    if "categoryId" in ctx.body:
        parsed_cat = require_int(ctx.body, "categoryId", "Kategoriya", fields, min_val=1, max_val=9999)
        if parsed_cat is not None:
            cat = ctx.conn.execute("SELECT id FROM categories WHERE id = ?", (parsed_cat,)).fetchone()
            if not cat:
                fields["categoryId"] = "Tanlangan kategoriya mavjud emas"
            else:
                category_id = parsed_cat
    if "imageKey" in ctx.body and ctx.body["imageKey"] in VALID_IMAGE_KEYS:
        image_key = ctx.body["imageKey"]
    if "isAvailable" in ctx.body:
        is_available = 1 if bool(ctx.body["isAvailable"]) else 0

    ensure_no_errors(fields)

    ctx.conn.execute(
        """
        UPDATE foods
        SET category_id = ?, name = ?, description = ?, price = ?, image_key = ?, is_available = ?, updated_at = ?
        WHERE id = ?
        """,
        (category_id, name, description, price, image_key, is_available, utc_iso(), food_id),
    )
    ctx.conn.commit()
    return Response(200, {"food": _serialize_food(_fetch_food(ctx.conn, food_id))})


def delete_food_handler(ctx: RequestContext) -> Response:
    ctx.require_admin()
    food_id = _parse_id(ctx.params["id"])
    _fetch_food(ctx.conn, food_id)

    used_count = ctx.conn.execute(
        "SELECT COUNT(*) FROM order_items WHERE food_id = ?",
        (food_id,),
    ).fetchone()[0]
    if used_count > 0:
        raise ConflictError(
            "Bu taom buyurtmalar tarixida ishlatilgan. Uni o‘chirish o‘rniga 'Mavjud emas' holatiga o‘tkazing."
        )

    ctx.conn.execute("UPDATE reviews SET food_id = NULL WHERE food_id = ?", (food_id,))
    ctx.conn.execute("DELETE FROM foods WHERE id = ?", (food_id,))
    ctx.conn.commit()
    return Response(200, {"deletedId": food_id})


def _parse_id(raw: str) -> int:
    try:
        val = int(raw)
        if val <= 0:
            raise ValueError
        return val
    except ValueError:
        raise ValidationError("Noto‘g‘ri identifikator")


def register_routes(router: Router) -> None:
    router.add("GET", "/api/categories", list_categories_handler)
    router.add("GET", "/api/foods", list_foods_handler)
    router.add("GET", "/api/foods/:id", get_food_handler)
    router.add("POST", "/api/foods", create_food_handler)
    router.add("PATCH", "/api/foods/:id", update_food_handler)
    router.add("DELETE", "/api/foods/:id", delete_food_handler)
