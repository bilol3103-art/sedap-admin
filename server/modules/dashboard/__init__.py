"""Dashboard KPIs and analytics SQL aggregations."""

from datetime import timedelta
from typing import Any, Dict, List

from server.router import Router
from server.shared.http_utils import RequestContext, Response
from server.shared.security import utc_now

WEEKDAY_SHORT = ["Du", "Se", "Ch", "Pa", "Ju", "Sh", "Ya"]


def dashboard_handler(ctx: RequestContext) -> Response:
    ctx.require_user()

    counts = ctx.conn.execute(
        """
        SELECT
            COUNT(*) AS total_orders,
            COALESCE(SUM(CASE WHEN status = 'delivered' THEN 1 ELSE 0 END), 0) AS delivered_orders,
            COALESCE(SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END), 0) AS cancelled_orders,
            COALESCE(SUM(CASE WHEN status IN ('pending', 'preparing') THEN 1 ELSE 0 END), 0) AS active_orders,
            COALESCE(SUM(CASE WHEN status = 'delivered' THEN total_amount ELSE 0 END), 0) AS total_revenue
        FROM orders
        """
    ).fetchone()

    customers_count = ctx.conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    foods_count = ctx.conn.execute("SELECT COUNT(*) FROM foods WHERE is_available = 1").fetchone()[0]
    avg_rating_row = ctx.conn.execute(
        "SELECT COALESCE(AVG(rating), 0) FROM reviews WHERE status = 'published'"
    ).fetchone()[0]

    total_orders = int(counts["total_orders"])
    delivered = int(counts["delivered_orders"])
    cancelled = int(counts["cancelled_orders"])
    active = int(counts["active_orders"])
    total_revenue = int(counts["total_revenue"])

    # Last 7 days orders & revenue series
    now = utc_now()
    daily_orders: List[Dict[str, Any]] = []
    for i in range(6, -1, -1):
        day = (now - timedelta(days=i)).date()
        day_str = day.isoformat()
        row = ctx.conn.execute(
            """
            SELECT
                COUNT(*) AS orders_cnt,
                COALESCE(SUM(CASE WHEN status = 'delivered' THEN total_amount ELSE 0 END), 0) AS revenue
            FROM orders
            WHERE SUBSTR(created_at, 1, 10) = ?
            """,
            (day_str,),
        ).fetchone()
        daily_orders.append(
            {
                "date": day_str,
                "label": WEEKDAY_SHORT[day.weekday()],
                "orders": int(row["orders_cnt"]),
                "revenue": int(row["revenue"]),
            }
        )

    # Order type breakdown
    type_rows = ctx.conn.execute(
        "SELECT order_type, COUNT(*) AS cnt FROM orders GROUP BY order_type"
    ).fetchall()
    order_types = {r["order_type"]: int(r["cnt"]) for r in type_rows}

    # Recent orders
    recent_rows = ctx.conn.execute(
        """
        SELECT o.id, o.order_code, o.status, o.order_type, o.total_amount, o.created_at,
               c.full_name AS customer_name
        FROM orders o
        JOIN customers c ON c.id = o.customer_id
        ORDER BY o.created_at DESC
        LIMIT 6
        """
    ).fetchall()

    # Popular foods
    top_foods_rows = ctx.conn.execute(
        """
        SELECT f.id, f.name, f.price, f.image_key, c.name AS category_name, c.color AS category_color,
               COALESCE(SUM(oi.quantity), 0) AS sold_qty,
               COALESCE(SUM(oi.line_total), 0) AS revenue
        FROM foods f
        JOIN categories c ON c.id = f.category_id
        LEFT JOIN order_items oi ON oi.food_id = f.id
        GROUP BY f.id
        ORDER BY sold_qty DESC, f.id ASC
        LIMIT 5
        """
    ).fetchall()

    # Recent published reviews
    recent_reviews = ctx.conn.execute(
        """
        SELECT r.id, r.rating, r.comment, r.created_at, c.full_name AS customer_name, f.name AS food_name
        FROM reviews r
        JOIN customers c ON c.id = r.customer_id
        LEFT JOIN foods f ON f.id = r.food_id
        WHERE r.status = 'published'
        ORDER BY r.created_at DESC
        LIMIT 3
        """
    ).fetchall()

    # Donut percentages
    completion_pct = round((delivered / total_orders) * 100) if total_orders else 0
    cancel_pct = round((cancelled / total_orders) * 100) if total_orders else 0
    target_revenue = 5_000_000
    revenue_pct = min(100, round((total_revenue / target_revenue) * 100)) if target_revenue else 0

    return Response(
        200,
        {
            "kpis": {
                "totalOrders": total_orders,
                "deliveredOrders": delivered,
                "cancelledOrders": cancelled,
                "activeOrders": active,
                "totalRevenue": total_revenue,
                "customersCount": int(customers_count),
                "availableFoodsCount": int(foods_count),
                "averageRating": round(float(avg_rating_row), 1),
            },
            "donuts": [
                {"key": "completion", "label": "Bajarilgan buyurtmalar", "percent": completion_pct, "color": "#00B074"},
                {"key": "revenue", "label": "Oylik daromad maqsadi", "percent": revenue_pct, "color": "#2D9CDB"},
                {"key": "cancelled", "label": "Bekor qilish ulushi", "percent": cancel_pct, "color": "#FF5B5B"},
            ],
            "dailySeries": daily_orders,
            "orderTypes": {
                "delivery": order_types.get("delivery", 0),
                "dine_in": order_types.get("dine_in", 0),
                "takeaway": order_types.get("takeaway", 0),
            },
            "recentOrders": [
                {
                    "id": r["id"],
                    "orderCode": r["order_code"],
                    "customerName": r["customer_name"],
                    "orderType": r["order_type"],
                    "status": r["status"],
                    "totalAmount": int(r["total_amount"]),
                    "createdAt": r["created_at"],
                }
                for r in recent_rows
            ],
            "topFoods": [
                {
                    "id": r["id"],
                    "name": r["name"],
                    "price": int(r["price"]),
                    "imageKey": r["image_key"],
                    "categoryName": r["category_name"],
                    "categoryColor": r["category_color"],
                    "soldQty": int(r["sold_qty"]),
                    "revenue": int(r["revenue"]),
                }
                for r in top_foods_rows
            ],
            "recentReviews": [
                {
                    "id": r["id"],
                    "customerName": r["customer_name"],
                    "foodName": r["food_name"] or "Umumiy xizmat",
                    "rating": int(r["rating"]),
                    "comment": r["comment"],
                    "createdAt": r["created_at"],
                }
                for r in recent_reviews
            ],
        },
    )


def analytics_handler(ctx: RequestContext) -> Response:
    ctx.require_user()
    raw_days = ctx.query_param("days", "30")
    days = int(raw_days) if raw_days in ("7", "14", "30", "90") else 30
    since_iso = (utc_now() - timedelta(days=days)).strftime("%Y-%m-%dT00:00:00Z")

    summary = ctx.conn.execute(
        """
        SELECT
            COUNT(*) AS orders_count,
            COALESCE(SUM(CASE WHEN status = 'delivered' THEN total_amount ELSE 0 END), 0) AS revenue,
            COALESCE(AVG(CASE WHEN status = 'delivered' THEN total_amount END), 0) AS avg_check,
            COALESCE(SUM(CASE WHEN status = 'delivered' THEN 1 ELSE 0 END), 0) AS delivered_count
        FROM orders
        WHERE created_at >= ?
        """,
        (since_iso,),
    ).fetchone()

    category_rows = ctx.conn.execute(
        """
        SELECT c.name, c.color,
               COALESCE(SUM(oi.quantity), 0) AS qty,
               COALESCE(SUM(oi.line_total), 0) AS revenue
        FROM categories c
        LEFT JOIN foods f ON f.category_id = c.id
        LEFT JOIN order_items oi ON oi.food_id = f.id
        LEFT JOIN orders o ON o.id = oi.order_id AND o.status = 'delivered' AND o.created_at >= ?
        GROUP BY c.id
        ORDER BY revenue DESC
        """,
        (since_iso,),
    ).fetchall()

    timeline_rows = ctx.conn.execute(
        """
        SELECT SUBSTR(created_at, 1, 10) AS day,
               COUNT(*) AS orders_count,
               COALESCE(SUM(CASE WHEN status = 'delivered' THEN total_amount ELSE 0 END), 0) AS revenue
        FROM orders
        WHERE created_at >= ?
        GROUP BY day
        ORDER BY day ASC
        """,
        (since_iso,),
    ).fetchall()

    top_foods_rows = ctx.conn.execute(
        """
        SELECT f.name, f.image_key, c.name AS category_name,
               SUM(oi.quantity) AS sold_qty,
               SUM(oi.line_total) AS revenue
        FROM order_items oi
        JOIN orders o ON o.id = oi.order_id
        JOIN foods f ON f.id = oi.food_id
        JOIN categories c ON c.id = f.category_id
        WHERE o.status = 'delivered' AND o.created_at >= ?
        GROUP BY f.id
        ORDER BY revenue DESC
        LIMIT 8
        """,
        (since_iso,),
    ).fetchall()

    type_rows = ctx.conn.execute(
        """
        SELECT order_type, COUNT(*) AS cnt,
               COALESCE(SUM(CASE WHEN status = 'delivered' THEN total_amount ELSE 0 END), 0) AS revenue
        FROM orders
        WHERE created_at >= ?
        GROUP BY order_type
        """,
        (since_iso,),
    ).fetchall()

    return Response(
        200,
        {
            "days": days,
            "summary": {
                "ordersCount": int(summary["orders_count"]),
                "deliveredCount": int(summary["delivered_count"]),
                "revenue": int(summary["revenue"]),
                "averageCheck": round(float(summary["avg_check"])),
            },
            "byCategory": [
                {
                    "name": r["name"],
                    "color": r["color"],
                    "qty": int(r["qty"]),
                    "revenue": int(r["revenue"]),
                }
                for r in category_rows
            ],
            "timeline": [
                {
                    "date": r["day"],
                    "label": r["day"][5:],
                    "orders": int(r["orders_count"]),
                    "revenue": int(r["revenue"]),
                }
                for r in timeline_rows
            ],
            "topFoods": [
                {
                    "name": r["name"],
                    "imageKey": r["image_key"],
                    "categoryName": r["category_name"],
                    "soldQty": int(r["sold_qty"]),
                    "revenue": int(r["revenue"]),
                }
                for r in top_foods_rows
            ],
            "byOrderType": [
                {
                    "orderType": r["order_type"],
                    "count": int(r["cnt"]),
                    "revenue": int(r["revenue"]),
                }
                for r in type_rows
            ],
        },
    )


def register_routes(router: Router) -> None:
    router.add("GET", "/api/dashboard", dashboard_handler)
    router.add("GET", "/api/analytics", analytics_handler)
