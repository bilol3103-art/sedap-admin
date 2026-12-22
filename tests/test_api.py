"""In-process REST API tests covering auth, RBAC, validation, orders, wallet, and persistence."""

from pathlib import Path
import tempfile
import unittest
from urllib.parse import urlsplit

from server.config import Config
from server.db import init_db
from server.main import build_router, dispatch_api_request


class SedapApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "test.db"
        self.config = Config(
            host="127.0.0.1",
            port=0,
            db_path=self.db_path,
            static_dir=Path(__file__).resolve().parent.parent / "src",
            session_ttl_hours=2,
            cookie_secure=False,
            seed_demo=True,
        )
        init_db(self.db_path, seed_demo=True)
        self.router = build_router()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _request(self, method: str, full_path: str, body=None, cookie: str = None):
        parsed = urlsplit(full_path)
        headers = {"Accept": "application/json"}
        if cookie:
            headers["Cookie"] = cookie
        resp = dispatch_api_request(
            config=self.config,
            router=self.router,
            method=method,
            path=parsed.path,
            raw_query=parsed.query,
            headers=headers,
            body=body or {},
        )
        return resp.status, resp.payload, resp.headers or {}

    def _login(self, email: str, password: str) -> str:
        status, _, headers = self._request("POST", "/api/auth/login", {"email": email, "password": password})
        self.assertEqual(status, 200)
        set_cookie = headers.get("Set-Cookie") or headers.get("set-cookie")
        self.assertIsNotNone(set_cookie)
        return set_cookie.split(";", 1)[0]

    def test_health_and_unauthenticated_access(self) -> None:
        status, data, _ = self._request("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "ok")

        for path in ("/api/orders", "/api/foods", "/api/customers", "/api/dashboard", "/api/wallet"):
            st, _, _ = self._request("GET", path)
            self.assertEqual(st, 401, f"{path} must require authentication")

    def test_login_logout_flow(self) -> None:
        bad_status, _, _ = self._request("POST", "/api/auth/login", {"email": "admin@sedap.uz", "password": "wrong"})
        self.assertEqual(bad_status, 401)

        cookie = self._login("admin@sedap.uz", "Admin123!")
        st, me_data, _ = self._request("GET", "/api/auth/me", cookie=cookie)
        self.assertEqual(st, 200)
        self.assertEqual(me_data["user"]["role"], "admin")

        out_st, _, _ = self._request("POST", "/api/auth/logout", cookie=cookie)
        self.assertEqual(out_st, 200)

        after_st, _, _ = self._request("GET", "/api/auth/me", cookie=cookie)
        self.assertEqual(after_st, 401)

    def test_order_creation_pricing_validation_and_wallet_sync(self) -> None:
        cookie = self._login("admin@sedap.uz", "Admin123!")

        _, wallet_before, _ = self._request("GET", "/api/wallet", cookie=cookie)
        balance_before = wallet_before["summary"]["balance"]

        # Validation error: empty items -> 422
        st, err, _ = self._request(
            "POST",
            "/api/orders",
            {"customerId": 1, "orderType": "delivery", "items": []},
            cookie=cookie,
        )
        self.assertEqual(st, 422)
        self.assertIn("items", err["fields"])

        # Validation error: quantity 0 -> 422
        st, err, _ = self._request(
            "POST",
            "/api/orders",
            {"customerId": 1, "orderType": "delivery", "items": [{"foodId": 1, "quantity": 0}]},
            cookie=cookie,
        )
        self.assertEqual(st, 422)
        self.assertIn("items", err["fields"])

        # Unavailable food (cheesecake in seed) -> 422
        _, foods_data, _ = self._request("GET", "/api/foods?available=0", cookie=cookie)
        unavail_id = foods_data["foods"][0]["id"]
        st, _, _ = self._request(
            "POST",
            "/api/orders",
            {"customerId": 1, "orderType": "delivery", "items": [{"foodId": unavail_id, "quantity": 1}]},
            cookie=cookie,
        )
        self.assertEqual(st, 422)

        # Valid order: server must ignore spoofed totalAmount & calculate strictly from DB price
        _, avail_foods, _ = self._request("GET", "/api/foods?available=1", cookie=cookie)
        target_food = avail_foods["foods"][0]
        expected_total = target_food["price"] * 2

        st, created, _ = self._request(
            "POST",
            "/api/orders",
            {
                "customerId": 1,
                "orderType": "delivery",
                "totalAmount": 1,
                "createdById": 999,
                "items": [{"foodId": target_food["id"], "quantity": 2}],
                "note": "Test buyurtma",
            },
            cookie=cookie,
        )
        self.assertEqual(st, 201)
        order_id = created["order"]["id"]
        self.assertEqual(created["order"]["totalAmount"], expected_total)
        self.assertEqual(created["order"]["status"], "pending")
        self.assertEqual(created["order"]["createdById"], 1)

        # Persistence check: re-fetch orders list
        _, orders_list, _ = self._request("GET", "/api/orders?status=pending", cookie=cookie)
        self.assertTrue(any(o["id"] == order_id for o in orders_list["orders"]))

        # Invalid transition: pending -> delivered directly is forbidden (422)
        st, _, _ = self._request("PATCH", f"/api/orders/{order_id}/status", {"status": "delivered"}, cookie=cookie)
        self.assertEqual(st, 422)

        # Valid transitions: pending -> preparing -> delivered
        st, _, _ = self._request("PATCH", f"/api/orders/{order_id}/status", {"status": "preparing"}, cookie=cookie)
        self.assertEqual(st, 200)
        st, delivered, _ = self._request("PATCH", f"/api/orders/{order_id}/status", {"status": "delivered"}, cookie=cookie)
        self.assertEqual(st, 200)
        self.assertEqual(delivered["order"]["status"], "delivered")

        # Terminal state cannot go back -> 422
        st, _, _ = self._request("PATCH", f"/api/orders/{order_id}/status", {"status": "pending"}, cookie=cookie)
        self.assertEqual(st, 422)

        # Wallet balance automatically increased by expected_total
        _, wallet_after, _ = self._request("GET", "/api/wallet", cookie=cookie)
        self.assertEqual(wallet_after["summary"]["balance"], balance_before + expected_total)

        # Deleting a food referenced in orders returns 409 Conflict
        del_st, _, _ = self._request("DELETE", f"/api/foods/{target_food['id']}", cookie=cookie)
        self.assertEqual(del_st, 409)

    def test_rbac_staff_restrictions(self) -> None:
        staff_cookie = self._login("staff@sedap.uz", "Staff123!")

        st, _, _ = self._request(
            "POST",
            "/api/foods",
            {"name": "Ruxsatsiz", "categoryId": 1, "price": 25000},
            cookie=staff_cookie,
        )
        self.assertEqual(st, 403)

        st, _, _ = self._request("DELETE", "/api/foods/1", cookie=staff_cookie)
        self.assertEqual(st, 403)

        st, _, _ = self._request("PATCH", "/api/reviews/1", {"status": "hidden"}, cookie=staff_cookie)
        self.assertEqual(st, 403)

        st, _, _ = self._request("DELETE", "/api/reviews/1", cookie=staff_cookie)
        self.assertEqual(st, 403)

        st, _, _ = self._request(
            "POST",
            "/api/wallet/transactions",
            {"type": "expense", "amount": 50000, "description": "Ruxsatsiz xarajat"},
            cookie=staff_cookie,
        )
        self.assertEqual(st, 403)

        # Staff CAN read dashboard and create customers
        dash_st, dash, _ = self._request("GET", "/api/dashboard", cookie=staff_cookie)
        self.assertEqual(dash_st, 200)
        self.assertIn("kpis", dash)

        cust_st, cust, _ = self._request(
            "POST",
            "/api/customers",
            {"fullName": "Test Mijoz", "phone": "+998 90 999 88 77"},
            cookie=staff_cookie,
        )
        self.assertEqual(cust_st, 201)
        self.assertEqual(cust["customer"]["fullName"], "Test Mijoz")

        # Duplicate phone -> 409
        dup_st, _, _ = self._request(
            "POST",
            "/api/customers",
            {"fullName": "Takroriy Mijoz", "phone": "+998 90 999 88 77"},
            cookie=staff_cookie,
        )
        self.assertEqual(dup_st, 409)

    def test_admin_food_review_wallet_and_analytics(self) -> None:
        cookie = self._login("admin@sedap.uz", "Admin123!")

        st, created, _ = self._request(
            "POST",
            "/api/foods",
            {"name": "Buxorocha Manti", "categoryId": 1, "price": 36000, "imageKey": "somsa"},
            cookie=cookie,
        )
        self.assertEqual(st, 201)
        food_id = created["food"]["id"]

        st, updated, _ = self._request("PATCH", f"/api/foods/{food_id}", {"price": 39000}, cookie=cookie)
        self.assertEqual(st, 200)
        self.assertEqual(updated["food"]["price"], 39000)

        st, _, _ = self._request("DELETE", f"/api/foods/{food_id}", cookie=cookie)
        self.assertEqual(st, 200)

        st, rev, _ = self._request(
            "POST",
            "/api/reviews",
            {"customerId": 1, "foodId": 1, "rating": 5, "comment": "A’lo darajadagi xizmat"},
            cookie=cookie,
        )
        self.assertEqual(st, 201)
        rev_id = rev["review"]["id"]
        st, hidden_rev, _ = self._request("PATCH", f"/api/reviews/{rev_id}", {"status": "hidden"}, cookie=cookie)
        self.assertEqual(st, 200)
        self.assertEqual(hidden_rev["review"]["status"], "hidden")
        st, _, _ = self._request("DELETE", f"/api/reviews/{rev_id}", cookie=cookie)
        self.assertEqual(st, 200)

        st, tx, _ = self._request(
            "POST",
            "/api/wallet/transactions",
            {"type": "expense", "amount": 100000, "description": "Un va yog‘ xaridi"},
            cookie=cookie,
        )
        self.assertEqual(st, 201)
        self.assertEqual(tx["transaction"]["amount"], 100000)

        st, analytics, _ = self._request("GET", "/api/analytics?days=30", cookie=cookie)
        self.assertEqual(st, 200)
        self.assertGreater(analytics["summary"]["ordersCount"], 0)

        st, cust_detail, _ = self._request("GET", "/api/customers/1", cookie=cookie)
        self.assertEqual(st, 200)
        self.assertGreater(len(cust_detail["orders"]), 0)


if __name__ == "__main__":
    unittest.main()
