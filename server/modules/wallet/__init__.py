"""Wallet balance and transactions ledger module."""

from typing import Dict

from server.router import Router
from server.shared.http_utils import RequestContext, Response
from server.shared.security import utc_iso
from server.shared.validators import ensure_no_errors, require_enum, require_int, require_str


def get_wallet_handler(ctx: RequestContext) -> Response:
    ctx.require_user()
    totals_row = ctx.conn.execute(
        """
        SELECT
            COALESCE(SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END), 0) AS total_income,
            COALESCE(SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END), 0) AS total_expense,
            COALESCE(SUM(CASE WHEN type = 'refund' THEN amount ELSE 0 END), 0) AS total_refund
        FROM wallet_transactions
        """
    ).fetchone()

    total_income = int(totals_row["total_income"])
    total_expense = int(totals_row["total_expense"])
    total_refund = int(totals_row["total_refund"])
    balance = total_income - total_expense - total_refund

    tx_type = ctx.query_param("type")
    if tx_type in ("income", "expense", "refund"):
        rows = ctx.conn.execute(
            """
            SELECT wt.*, u.name AS created_by_name, o.order_code
            FROM wallet_transactions wt
            JOIN users u ON u.id = wt.created_by
            LEFT JOIN orders o ON o.id = wt.reference_order_id
            WHERE wt.type = ?
            ORDER BY wt.created_at DESC, wt.id DESC
            LIMIT 100
            """,
            (tx_type,),
        ).fetchall()
    else:
        rows = ctx.conn.execute(
            """
            SELECT wt.*, u.name AS created_by_name, o.order_code
            FROM wallet_transactions wt
            JOIN users u ON u.id = wt.created_by
            LEFT JOIN orders o ON o.id = wt.reference_order_id
            ORDER BY wt.created_at DESC, wt.id DESC
            LIMIT 100
            """
        ).fetchall()

    return Response(
        200,
        {
            "summary": {
                "balance": balance,
                "totalIncome": total_income,
                "totalExpense": total_expense,
                "totalRefund": total_refund,
            },
            "transactions": [
                {
                    "id": r["id"],
                    "type": r["type"],
                    "amount": int(r["amount"]),
                    "orderCode": r["order_code"],
                    "description": r["description"],
                    "createdByName": r["created_by_name"],
                    "createdAt": r["created_at"],
                }
                for r in rows
            ],
        },
    )


def create_transaction_handler(ctx: RequestContext) -> Response:
    user = ctx.require_admin()
    fields: Dict[str, str] = {}
    tx_type = require_enum(ctx.body, "type", "Tranzaksiya turi", {"income", "expense", "refund"}, fields)
    amount = require_int(ctx.body, "amount", "Summa", fields, min_val=1000, max_val=500_000_000)
    description = require_str(ctx.body, "description", "Izoh", fields, min_len=3, max_len=240)
    ensure_no_errors(fields)

    now_iso = utc_iso()
    cur = ctx.conn.execute(
        """
        INSERT INTO wallet_transactions (type, amount, reference_order_id, description, created_by, created_at)
        VALUES (?, ?, NULL, ?, ?, ?)
        """,
        (tx_type, amount, description, user["id"], now_iso),
    )
    ctx.conn.commit()
    return Response(
        201,
        {
            "transaction": {
                "id": int(cur.lastrowid),
                "type": tx_type,
                "amount": amount,
                "orderCode": None,
                "description": description,
                "createdByName": user["name"],
                "createdAt": now_iso,
            }
        },
    )


def register_routes(router: Router) -> None:
    router.add("GET", "/api/wallet", get_wallet_handler)
    router.add("POST", "/api/wallet/transactions", create_transaction_handler)
