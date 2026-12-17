import base64
import hashlib
import hmac
import io
import json
import os
import sys
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

import app.auth as auth_mod
import app.routes.admin as admin_route
import app.routes.cart as cart_route
import app.routes.orders as orders_route
import app.routes.products as products_route
import app.routes.reviews as reviews_route
import app.routes.users as users_route
import app.routes.wishlist as wishlist_route
from main import app


def _generate_rsa_pair():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()
    jwk_dict = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(public_key))
    jwk_dict["kid"] = "test-kid-1"
    jwk_dict["alg"] = "RS256"
    jwk_dict["use"] = "sig"
    return private_key, jwk_dict


class FakeQuery:
    def __init__(self, store, table_name: str):
        self.store = store
        self.table_name = table_name
        self.op = "select"
        self.payload = None
        self.filters = []
        self._single = False
        self.count_mode = None
        self._limit = None
        self._range = None
        self._order = None

    def select(self, cols="*", count=None):
        self.op = "select"
        self.count_mode = count
        return self

    def insert(self, data):
        self.op = "insert"
        self.payload = data
        return self

    def update(self, data):
        self.op = "update"
        self.payload = data
        return self

    def upsert(self, data, on_conflict=None):
        self.op = "upsert"
        self.payload = data
        return self

    def delete(self):
        self.op = "delete"
        return self

    def eq(self, col, val):
        self.filters.append(("eq", col, val))
        return self

    def neq(self, col, val):
        self.filters.append(("neq", col, val))
        return self

    def in_(self, col, vals):
        self.filters.append(("in", col, set(vals)))
        return self

    def order(self, col, desc=False):
        self._order = (col, desc)
        return self

    def limit(self, n):
        self._limit = n
        return self

    def range(self, start, end):
        self._range = (start, end)
        return self

    def maybe_single(self):
        self._single = True
        return self

    def single(self):
        self._single = True
        return self

    def _matches(self, row):
        for kind, col, val in self.filters:
            rv = row.get(col)
            if kind == "eq" and rv != val:
                return False
            if kind == "neq" and rv == val:
                return False
            if kind == "in" and rv not in val:
                return False
        return True

    def execute(self):
        rows = self.store.tables.setdefault(self.table_name, [])

        if self.op == "insert":
            items = self.payload if isinstance(self.payload, list) else [self.payload]
            inserted = []
            for item in items:
                rec = dict(item)
                if "id" not in rec:
                    rec["id"] = self.store.next_id(self.table_name)
                if "created_at" not in rec:
                    rec["created_at"] = "2026-12-17T10:00:00Z"
                rows.append(rec)
                inserted.append(dict(rec))
            return SimpleNamespace(data=inserted, count=len(inserted))

        if self.op == "upsert":
            items = self.payload if isinstance(self.payload, list) else [self.payload]
            out = []
            for item in items:
                rec = dict(item)
                existing = next((r for r in rows if r.get("id") == rec.get("id")), None)
                if existing:
                    existing.update(rec)
                    out.append(dict(existing))
                else:
                    if "id" not in rec:
                        rec["id"] = self.store.next_id(self.table_name)
                    rows.append(rec)
                    out.append(dict(rec))
            return SimpleNamespace(data=out, count=len(out))

        if self.op == "update":
            updated = []
            for r in rows:
                if self._matches(r):
                    r.update(self.payload)
                    updated.append(dict(r))
            return SimpleNamespace(data=updated, count=len(updated))

        if self.op == "delete":
            kept = []
            deleted = []
            for r in rows:
                if self._matches(r):
                    deleted.append(dict(r))
                else:
                    kept.append(r)
            self.store.tables[self.table_name] = kept
            return SimpleNamespace(data=deleted, count=len(deleted))

        matched = [dict(r) for r in rows if self._matches(r)]
        if self._order:
            col, desc = self._order
            matched.sort(key=lambda r: str(r.get(col, "")), reverse=bool(desc))
        total_count = len(matched)
        if self._range:
            s, e = self._range
            matched = matched[s : e + 1]
        if self._limit is not None:
            matched = matched[: self._limit]

        # Minimal foreign-key hydration used in routes
        if self.table_name == "cart_items":
            pmap = {p["id"]: p for p in self.store.tables.get("products", [])}
            for r in matched:
                r["products"] = pmap.get(r.get("product_id"))
        elif self.table_name == "reviews":
            umap = {u["id"]: u for u in self.store.tables.get("users", [])}
            pmap = {p["id"]: p for p in self.store.tables.get("products", [])}
            for r in matched:
                u = umap.get(r.get("user_id"))
                if u:
                    r["users"] = {"name": u.get("name"), "avatar_url": u.get("avatar_url")}
                p = pmap.get(r.get("product_id"))
                if p:
                    r["products"] = {"id": p["id"], "title": p["title"], "image_url": p.get("image_url"), "price": p.get("price")}

        if self._single:
            return SimpleNamespace(data=matched[0] if matched else None, count=total_count)
        return SimpleNamespace(data=matched, count=total_count if self.count_mode else None)


class FakeSupabase:
    def __init__(self):
        self._seq = {"carts": 10, "cart_items": 100, "orders": 210, "order_items": 310, "payments": 400, "reviews": 510, "wishlists": 600, "addresses": 700}
        self.tables = {
            "products": [
                {"id": 1, "title": "Ashwagandha Gold", "description": "Herbal", "price": 499.0, "category": "Ayurveda", "image_url": "https://img/1.jpg", "is_sale": False, "sold": False, "stock": 10},
                {"id": 2, "title": "Sold Out Elixir", "description": "Empty", "price": 299.0, "category": "Ayurveda", "image_url": "https://img/2.jpg", "is_sale": False, "sold": False, "stock": 0},
                {"id": 3, "title": "Marked Sold", "description": "Sold", "price": 199.0, "category": "Ayurveda", "image_url": "https://img/3.jpg", "is_sale": False, "sold": True, "stock": 5},
            ],
            "categories": [{"id": 1, "name": "Ayurveda"}],
            "users": [
                {"id": "user_a", "email": "alice@example.com", "name": "Alice", "phone": "9000000001", "role": "user", "avatar_url": ""},
                {"id": "user_b", "email": "bob@example.com", "name": "Bob", "phone": "9000000002", "role": "user", "avatar_url": ""},
                {"id": "user_admin", "email": "admin@aurasutra.org", "name": "Admin", "phone": "9000000009", "role": "admin", "avatar_url": ""},
                {"id": "legacy_abc", "email": "alice@example.com", "name": "Legacy Alice", "phone": "", "role": "user", "avatar_url": ""},
            ],
            "addresses": [
                {"id": 1, "user_id": "user_b", "street": "Bob Street", "city": "Mumbai", "state": "MH", "zip_code": "400001"},
            ],
            "carts": [
                {"id": 1, "user_id": "user_a"},
                {"id": 2, "user_id": "user_b"},
            ],
            "cart_items": [
                {"id": 51, "cart_id": 2, "product_id": 1, "quantity": 1},
            ],
            "wishlists": [
                {"id": 61, "user_id": "user_b", "product_id": 1},
            ],
            "orders": [
                {"id": 201, "user_id": "user_b", "total_price": 499.0, "payment_method": "COD", "status": "confirmed", "created_at": "2026-12-17T08:00:00Z"},
                {"id": 202, "user_id": "legacy_abc", "total_price": 499.0, "payment_method": "COD", "status": "delivered", "created_at": "2026-11-01T08:00:00Z"},
                {"id": 203, "user_id": "user_other_clerk", "total_price": 499.0, "payment_method": "COD", "status": "delivered", "created_at": "2026-11-02T08:00:00Z"},
            ],
            "order_items": [
                {"id": 301, "order_id": 201, "product_id": 1, "quantity": 1, "price": 499.0},
            ],
            "payments": [],
            "reviews": [
                {"id": 501, "order_id": 201, "user_id": "user_b", "product_id": 1, "rating": 5, "text": "Great", "created_at": "2026-12-17T09:00:00Z"},
            ],
        }

    def next_id(self, table: str) -> int:
        self._seq[table] = self._seq.get(table, 1000) + 1
        return self._seq[table]

    def table(self, table_name: str):
        return FakeQuery(self, table_name)


class AuraMartSecurityRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.priv_key, cls.jwk = _generate_rsa_pair()
        cls.rogue_key, _ = _generate_rsa_pair()
        cls.pem = cls.priv_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
        cls.rogue_pem = cls.rogue_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )

    def make_jwt(self, sub: str, exp_offset: int = 3600, kid: str = "test-kid-1", use_rogue: bool = False) -> str:
        now = int(time.time())
        key = self.rogue_pem if use_rogue else self.pem
        return jwt.encode(
            {"sub": sub, "iat": now, "exp": now + exp_offset},
            key,
            algorithm="RS256",
            headers={"kid": kid},
        )

    def setUp(self):
        self.db = FakeSupabase()
        self.client = TestClient(app)
        self.patches = [
            patch.object(auth_mod, "get_jwks", return_value={"keys": [self.jwk]}),
            patch.object(auth_mod, "get_supabase_admin", return_value=self.db),
            patch.object(admin_route, "get_supabase_admin", return_value=self.db),
            patch.object(cart_route, "get_supabase_admin", return_value=self.db),
            patch.object(orders_route, "get_supabase_admin", return_value=self.db),
            patch.object(products_route, "get_supabase_client", return_value=self.db),
            patch.object(reviews_route, "get_supabase_admin", return_value=self.db),
            patch.object(users_route, "get_supabase_admin", return_value=self.db),
            patch.object(wishlist_route, "get_supabase_admin", return_value=self.db),
            patch.dict(
                os.environ,
                {
                    "RAZORPAY_KEY_ID": "rzp_test_123",
                    "RAZORPAY_KEY_SECRET": "test_secret_xyz",
                    "ADMIN_EMAILS": "admin@aurasutra.org",
                },
                clear=False,
            ),
        ]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()

    def auth_headers(self, sub: str):
        return {"Authorization": f"Bearer {self.make_jwt(sub)}"}

    def test_public_endpoints_accessible(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/api/products").status_code, 200)
        self.assertEqual(self.client.get("/api/reviews/product/1").status_code, 200)

    def test_unauthenticated_private_endpoints_return_401(self):
        checks = [
            ("GET", "/api/cart/user_a", None),
            ("POST", "/api/cart/user_a/add", {"product_id": 1, "quantity": 1}),
            ("GET", "/api/wishlist/user_a", None),
            ("POST", "/api/wishlist/user_a/1", None),
            ("GET", "/api/users/user_a", None),
            ("PUT", "/api/users/user_a", {"name": "X"}),
            ("POST", "/api/users/sync", {"id": "user_a"}),
            ("GET", "/api/orders/user/user_a", None),
            ("GET", "/api/payments/user/user_a", None),
            ("POST", "/api/orders/create", {"user_id": "user_a", "items": [{"product_id": 1, "quantity": 1}]}),
            ("POST", "/api/orders/repair", {"user_id": "user_a"}),
            ("POST", "/api/reviews/", {"product_id": 1, "rating": 5, "text": "Nice"}),
            ("GET", "/api/admin/stats", None),
            ("GET", "/api/admin/orders", None),
        ]
        for method, url, body in checks:
            res = self.client.request(method, url, json=body)
            self.assertEqual(res.status_code, 401, f"Expected 401 for {method} {url}, got {res.status_code}")

    def test_expired_and_forged_jwt_rejected(self):
        expired = {"Authorization": f"Bearer {self.make_jwt('user_a', exp_offset=-120)}"}
        forged_sig = {"Authorization": f"Bearer {self.make_jwt('user_a', use_rogue=True)}"}
        unknown_kid = {"Authorization": f"Bearer {self.make_jwt('user_a', kid='unknown-kid')}"}

        for headers in (expired, forged_sig, unknown_kid):
            self.assertEqual(self.client.get("/api/cart/user_a", headers=headers).status_code, 401)
            self.assertEqual(self.client.get("/api/orders/user/user_a", headers=headers).status_code, 401)

    def test_cross_user_idor_blocked_with_403(self):
        headers = self.auth_headers("user_a")
        checks = [
            ("GET", "/api/cart/user_b", None),
            ("POST", "/api/cart/user_b/add", {"product_id": 1, "quantity": 1}),
            ("GET", "/api/wishlist/user_b", None),
            ("POST", "/api/wishlist/user_b/1", None),
            ("DELETE", "/api/wishlist/user_b/1", None),
            ("GET", "/api/users/user_b", None),
            ("GET", "/api/users/user_b/address", None),
            ("PUT", "/api/users/user_b", {"name": "Hijack"}),
            ("GET", "/api/orders/user/user_b", None),
            ("GET", "/api/payments/user/user_b", None),
            ("PUT", "/api/orders/201/cancel", None),
            ("POST", "/api/orders/create", {"user_id": "user_b", "items": [{"product_id": 1, "quantity": 1}]}),
            ("POST", "/api/orders/repair", {"user_id": "user_b"}),
            ("GET", "/api/reviews/user/user_b", None),
            ("GET", "/api/reviews/order/201", None),
            ("PUT", "/api/reviews/501", {"product_id": 1, "rating": 1, "text": "Tamper"}),
            ("DELETE", "/api/reviews/501", None),
            ("PUT", "/api/cart/user_b/update/51?quantity=2", None),
            ("DELETE", "/api/cart/user_b/remove/51", None),
            ("DELETE", "/api/cart/user_b/clear", None),
        ]
        for method, url, body in checks:
            res = self.client.request(method, url, headers=headers, json=body)
            self.assertEqual(res.status_code, 403, f"Expected 403 IDOR block for {method} {url}, got {res.status_code}")

        # Cart item ID 51 belongs to user_b (cart_id 2), must not mutate by user_a
        self.assertEqual(self.client.put("/api/cart/user_a/update/51?quantity=2", headers=headers).status_code, 404)
        self.client.delete("/api/cart/user_a/remove/51", headers=headers)
        self.assertTrue(any(c["id"] == 51 for c in self.db.tables["cart_items"]))

    def test_role_escalation_blocked_on_user_sync_and_update(self):
        headers = self.auth_headers("user_a")
        res = self.client.post("/api/users/sync", headers=headers, json={"id": "user_a", "email": "alice@example.com", "role": "admin"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["role"], "user")

        res2 = self.client.put("/api/users/user_a", headers=headers, json={"role": "admin", "name": "Alice Updated"})
        self.assertEqual(res2.status_code, 200)
        alice = next(u for u in self.db.tables["users"] if u["id"] == "user_a")
        self.assertEqual(alice["role"], "user")
        self.assertEqual(self.client.get("/api/admin/stats", headers=headers).status_code, 403)

    def test_server_side_authoritative_pricing_and_stock_validation(self):
        headers = self.auth_headers("user_a")
        # Tampered client price=1 and total_price=1 must be ignored; product 1 costs 499 x 2 = 998
        res = self.client.post(
            "/api/orders/create",
            headers=headers,
            json={
                "user_id": "user_a",
                "payment_method": "COD",
                "total_price": 1.0,
                "items": [{"product_id": 1, "quantity": 2, "price": 1.0}],
            },
        )
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["total_price"], 998.0)

        created_order = next(o for o in self.db.tables["orders"] if o["id"] == body["order_id"])
        self.assertEqual(created_order["total_price"], 998.0)
        self.assertEqual(next(p for p in self.db.tables["products"] if p["id"] == 1)["stock"], 8)

        # Out of stock & marked sold products must fail
        res_oos = self.client.post("/api/orders/create", headers=headers, json={"payment_method": "COD", "items": [{"product_id": 2, "quantity": 1}]})
        self.assertEqual(res_oos.status_code, 400)
        res_sold = self.client.post("/api/orders/create", headers=headers, json={"payment_method": "COD", "items": [{"product_id": 3, "quantity": 1}]})
        self.assertEqual(res_sold.status_code, 400)

    def test_razorpay_order_signature_amount_and_idempotency(self):
        headers_a = self.auth_headers("user_a")
        headers_b = self.auth_headers("user_b")

        with patch.object(orders_route.requests, "post") as mock_post:
            mock_post.return_value = SimpleNamespace(status_code=200, json=lambda: {"id": "order_rzp_1", "amount": 99800, "currency": "INR"}, text="ok")
            create_rzp = self.client.post(
                "/api/orders/razorpay/create-order",
                headers=headers_a,
                json={"amount": 1, "items": [{"product_id": 1, "quantity": 2}]},
            )
            self.assertEqual(create_rzp.status_code, 200)
            sent_json = mock_post.call_args.kwargs["json"]
            self.assertEqual(sent_json["amount"], 99800)
            self.assertEqual(sent_json["notes"]["user_id"], "user_a")

        # 1) Reject bad HMAC signature
        res_bad_sig = self.client.post(
            "/api/orders/create",
            headers=headers_a,
            json={
                "payment_method": "Razorpay",
                "razorpay_order_id": "order_rzp_1",
                "razorpay_payment_id": "pay_1",
                "razorpay_signature": "deadbeef",
                "items": [{"product_id": 1, "quantity": 2}],
            },
        )
        self.assertEqual(res_bad_sig.status_code, 400)

        valid_sig = hmac.new(b"test_secret_xyz", b"order_rzp_1|pay_1", hashlib.sha256).hexdigest()

        # 2) Reject Razorpay amount mismatch
        with patch.object(orders_route.requests, "get", return_value=SimpleNamespace(status_code=200, json=lambda: {"id": "order_rzp_1", "amount": 100, "currency": "INR", "notes": {"user_id": "user_a"}})):
            res_mismatch = self.client.post(
                "/api/orders/create",
                headers=headers_a,
                json={
                    "payment_method": "Razorpay",
                    "razorpay_order_id": "order_rzp_1",
                    "razorpay_payment_id": "pay_1",
                    "razorpay_signature": valid_sig,
                    "items": [{"product_id": 1, "quantity": 2}],
                },
            )
            self.assertEqual(res_mismatch.status_code, 400)

        # 3) Reject Razorpay order belonging to another user
        with patch.object(orders_route.requests, "get", return_value=SimpleNamespace(status_code=200, json=lambda: {"id": "order_rzp_1", "amount": 99800, "currency": "INR", "notes": {"user_id": "user_b"}})):
            res_stolen = self.client.post(
                "/api/orders/create",
                headers=headers_a,
                json={
                    "payment_method": "Razorpay",
                    "razorpay_order_id": "order_rzp_1",
                    "razorpay_payment_id": "pay_1",
                    "razorpay_signature": valid_sig,
                    "items": [{"product_id": 1, "quantity": 2}],
                },
            )
            self.assertEqual(res_stolen.status_code, 403)

        # 4) Valid verified payment succeeds cleanly & idempotent retry works without double order
        with patch.object(orders_route.requests, "get", return_value=SimpleNamespace(status_code=200, json=lambda: {"id": "order_rzp_1", "amount": 99800, "currency": "INR", "notes": {"user_id": "user_a"}})):
            ok_payload = {
                "payment_method": "Razorpay",
                "razorpay_order_id": "order_rzp_1",
                "razorpay_payment_id": "pay_1",
                "razorpay_signature": valid_sig,
                "items": [{"product_id": 1, "quantity": 2}],
            }
            res_ok = self.client.post("/api/orders/create", headers=headers_a, json=ok_payload)
            self.assertEqual(res_ok.status_code, 200)
            oid1 = res_ok.json()["order_id"]

            res_retry = self.client.post("/api/orders/create", headers=headers_a, json=ok_payload)
            self.assertEqual(res_retry.status_code, 200)
            self.assertTrue(res_retry.json().get("idempotent"))
            self.assertEqual(res_retry.json()["order_id"], oid1)
            self.assertEqual(next(p for p in self.db.tables["products"] if p["id"] == 1)["stock"], 8)

            # 5) Another user replaying same razorpay_payment_id gets 409 Conflict
            res_replay = self.client.post("/api/orders/create", headers=headers_b, json=ok_payload)
            self.assertEqual(res_replay.status_code, 409)

    def test_order_repair_verified_email_and_legacy_only(self):
        headers_a = self.auth_headers("user_a")
        with patch.object(orders_route, "fetch_clerk_verified_emails", return_value=[]):
            self.assertEqual(self.client.post("/api/orders/repair", headers=headers_a, json={}).status_code, 403)

        # Even if someone shares email with another Clerk user, repair must only move non-user_* legacy records
        self.db.tables["users"].append({"id": "user_other_clerk", "email": "alice@example.com", "name": "Other Clerk", "role": "user"})
        with patch.object(orders_route, "fetch_clerk_verified_emails", return_value=["alice@example.com"]):
            res = self.client.post("/api/orders/repair", headers=headers_a, json={})
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()["count"], 1)
            self.assertEqual(next(o for o in self.db.tables["orders"] if o["id"] == 202)["user_id"], "user_a")
            self.assertEqual(next(o for o in self.db.tables["orders"] if o["id"] == 203)["user_id"], "user_other_clerk")

    def test_admin_endpoints_and_upload_validation(self):
        user_headers = self.auth_headers("user_a")
        admin_headers = self.auth_headers("user_admin")

        self.assertEqual(self.client.get("/api/admin/stats", headers=user_headers).status_code, 403)
        self.assertEqual(self.client.put("/api/admin/orders/201/status?status=shipped", headers=user_headers).status_code, 403)

        self.assertEqual(self.client.get("/api/admin/stats", headers=admin_headers).status_code, 200)
        self.assertEqual(self.client.put("/api/admin/orders/201/status?status=hacked", headers=admin_headers).status_code, 400)
        self.assertEqual(self.client.put("/api/admin/orders/201/status?status=shipped", headers=admin_headers).status_code, 200)

        # Disallow non-image MIME on admin upload
        bad_file = {"file": ("evil.svg", io.BytesIO(b"<svg></svg>"), "image/svg+xml")}
        self.assertEqual(self.client.post("/api/admin/upload/temp", headers=admin_headers, files=bad_file).status_code, 400)

    def test_cart_quantity_and_product_validation(self):
        headers = self.auth_headers("user_a")
        self.assertEqual(self.client.post("/api/cart/user_a/add", headers=headers, json={"product_id": 1, "quantity": 0}).status_code, 400)
        self.assertEqual(self.client.post("/api/cart/user_a/add", headers=headers, json={"product_id": 1, "quantity": 99}).status_code, 400)
        self.assertEqual(self.client.post("/api/cart/user_a/add", headers=headers, json={"product_id": 9999, "quantity": 1}).status_code, 404)
        ok_res = self.client.post("/api/cart/user_a/add", headers=headers, json={"product_id": 1, "quantity": 2})
        self.assertEqual(ok_res.status_code, 200)
        cart_list = self.client.get("/api/cart/user_a", headers=headers)
        self.assertEqual(cart_list.status_code, 200)
        self.assertEqual(len(cart_list.json()), 1)
        self.assertEqual(cart_list.json()[0]["quantity"], 2)


if __name__ == "__main__":
    unittest.main()
