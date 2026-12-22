"""Reviews and moderation module."""

import sqlite3
from typing import Any, Dict, List

from server.router import Router
from server.shared.errors import NotFoundError, ValidationError
from server.shared.http_utils import RequestContext, Response
from server.shared.security import utc_iso
from server.shared.validators import ensure_no_errors, require_enum, require_int, require_str


def _serialize_review(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "customerId": row["customer_id"],
        "customerName": row["customer_name"],
        "foodId": row["food_id"],
        "foodName": row["food_name"] or "Umumiy xizmat",
        "rating": int(row["rating"]),
        "comment": row["comment"],
        "status": row["status"],
        "createdAt": row["created_at"],
    }


def _fetch_review(conn: sqlite3.Connection, review_id: int) -> sqlite3.Row:
    row = conn.execute(
        """
        SELECT r.*, c.full_name AS customer_name, f.name AS food_name
        FROM reviews r
        JOIN customers c ON c.id = r.customer_id
        LEFT JOIN foods f ON f.id = r.food_id
        WHERE r.id = ?
        """,
        (review_id,),
    ).fetchone()
    if not row:
        raise NotFoundError("Sharh topilmadi")
    return row


def list_reviews_handler(ctx: RequestContext) -> Response:
    ctx.require_user()
    status = ctx.query_param("status")
    rating = ctx.query_param("rating")

    clauses: List[str] = []
    params: List[Any] = []
    if status in ("published", "hidden"):
        clauses.append("r.status = ?")
        params.append(status)
    if rating in ("1", "2", "3", "4", "5"):
        clauses.append("r.rating = ?")
        params.append(int(rating))

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = ctx.conn.execute(
        f"""
        SELECT r.*, c.full_name AS customer_name, f.name AS food_name
        FROM reviews r
        JOIN customers c ON c.id = r.customer_id
        LEFT JOIN foods f ON f.id = r.food_id
        {where_sql}
        ORDER BY r.created_at DESC, r.id DESC
        """,
        params,
    ).fetchall()

    dist_rows = ctx.conn.execute(
        "SELECT rating, COUNT(*) AS cnt FROM reviews WHERE status = 'published' GROUP BY rating"
    ).fetchall()
    distribution = {str(i): 0 for i in range(1, 6)}
    total_pub = 0
    weighted_sum = 0
    for d in dist_rows:
        distribution[str(d["rating"])] = int(d["cnt"])
        total_pub += int(d["cnt"])
        weighted_sum += int(d["rating"]) * int(d["cnt"])

    avg_rating = round(weighted_sum / total_pub, 1) if total_pub else 0.0
    return Response(
        200,
        {
            "reviews": [_serialize_review(r) for r in rows],
            "summary": {
                "averageRating": avg_rating,
                "totalPublished": total_pub,
                "distribution": distribution,
            },
        },
    )


def create_review_handler(ctx: RequestContext) -> Response:
    ctx.require_user()
    fields: Dict[str, str] = {}
    customer_id = require_int(ctx.body, "customerId", "Mijoz", fields, min_val=1, max_val=999999)
    rating = require_int(ctx.body, "rating", "Baho", fields, min_val=1, max_val=5)
    comment = require_str(ctx.body, "comment", "Sharh matni", fields, min_len=3, max_len=500)

    food_id = None
    raw_food_id = ctx.body.get("foodId")
    if raw_food_id not in (None, "", 0, "0"):
        food_id = require_int(ctx.body, "foodId", "Taom", fields, min_val=1, max_val=999999)
        if food_id is not None:
            f_exists = ctx.conn.execute("SELECT id FROM foods WHERE id = ?", (food_id,)).fetchone()
            if not f_exists:
                fields["foodId"] = "Tanlangan taom topilmadi"

    if customer_id is not None:
        c_exists = ctx.conn.execute("SELECT id FROM customers WHERE id = ?", (customer_id,)).fetchone()
        if not c_exists:
            fields["customerId"] = "Tanlangan mijoz topilmadi"

    ensure_no_errors(fields)

    cur = ctx.conn.execute(
        """
        INSERT INTO reviews (customer_id, food_id, rating, comment, status, created_at)
        VALUES (?, ?, ?, ?, 'published', ?)
        """,
        (customer_id, food_id, rating, comment, utc_iso()),
    )
    ctx.conn.commit()
    return Response(201, {"review": _serialize_review(_fetch_review(ctx.conn, int(cur.lastrowid)))})


def update_review_handler(ctx: RequestContext) -> Response:
    ctx.require_admin()
    review_id = _parse_id(ctx.params["id"])
    _fetch_review(ctx.conn, review_id)

    fields: Dict[str, str] = {}
    status = require_enum(ctx.body, "status", "Holat", {"published", "hidden"}, fields)
    ensure_no_errors(fields)

    ctx.conn.execute("UPDATE reviews SET status = ? WHERE id = ?", (status, review_id))
    ctx.conn.commit()
    return Response(200, {"review": _serialize_review(_fetch_review(ctx.conn, review_id))})


def delete_review_handler(ctx: RequestContext) -> Response:
    ctx.require_admin()
    review_id = _parse_id(ctx.params["id"])
    _fetch_review(ctx.conn, review_id)
    ctx.conn.execute("DELETE FROM reviews WHERE id = ?", (review_id,))
    ctx.conn.commit()
    return Response(200, {"deletedId": review_id})


def _parse_id(raw: str) -> int:
    try:
        val = int(raw)
        if val <= 0:
            raise ValueError
        return val
    except ValueError:
        raise ValidationError("Noto‘g‘ri identifikator")


def register_routes(router: Router) -> None:
    router.add("GET", "/api/reviews", list_reviews_handler)
    router.add("POST", "/api/reviews", create_review_handler)
    router.add("PATCH", "/api/reviews/:id", update_review_handler)
    router.add("DELETE", "/api/reviews/:id", delete_review_handler)
