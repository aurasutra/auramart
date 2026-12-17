import base64
import hashlib
import hmac
import os
import time
import uuid
from typing import Any, Dict, List

import requests
from fastapi import APIRouter, Body, Depends, HTTPException

from app.auth import assert_owner, fetch_clerk_verified_emails, get_user_id
from app.db import get_supabase_admin

router = APIRouter(tags=["orders"])


def _verify_razorpay_signature(order_id: str, payment_id: str, signature: str, key_secret: str) -> bool:
    message = f"{order_id}|{payment_id}".encode("utf-8")
    expected = hmac.new(key_secret.encode("utf-8"), message, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, str(signature or "").strip())


def _compute_authoritative_cart(client, raw_items: List[Dict[str, Any]]) -> tuple[float, List[Dict[str, Any]]]:
    """Resolve products from DB, validate availability & stock, and compute server-authoritative totals."""
    if not isinstance(raw_items, list) or len(raw_items) == 0:
        raise HTTPException(status_code=400, detail="Order must include at least one item")

    qty_by_pid: Dict[int, int] = {}
    for entry in raw_items:
        try:
            pid = int(entry.get("product_id"))
            qty = int(entry.get("quantity", 1))
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail="Invalid product_id or quantity")
        if qty < 1 or qty > 50:
            raise HTTPException(status_code=400, detail="Item quantity must be between 1 and 50")
        qty_by_pid[pid] = qty_by_pid.get(pid, 0) + qty

    prod_res = (
        client.table("products")
        .select("id,title,price,stock,sold")
        .in_("id", list(qty_by_pid.keys()))
        .execute()
    )
    prod_rows = prod_res.data or []
    prod_map = {int(p["id"]): p for p in prod_rows if p.get("id") is not None}

    missing_ids = [pid for pid in qty_by_pid if pid not in prod_map]
    if missing_ids:
        raise HTTPException(
            status_code=400,
            detail={"message": "Some cart items are no longer available", "missing_ids": missing_ids},
        )

    line_items: List[Dict[str, Any]] = []
    total_price = 0.0
    for pid, qty in qty_by_pid.items():
        product = prod_map[pid]
        if bool(product.get("sold")):
            raise HTTPException(status_code=400, detail=f"Product '{product.get('title', pid)}' is sold out")
        current_stock = int(product.get("stock") or 0)
        if current_stock < qty:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient stock for '{product.get('title', pid)}' (available: {current_stock})",
            )
        unit_price = float(product.get("price") or 0.0)
        if unit_price <= 0:
            raise HTTPException(status_code=400, detail=f"Invalid price configuration for product {pid}")

        total_price += unit_price * qty
        line_items.append({
            "product_id": pid,
            "quantity": qty,
            "unit_price": round(unit_price, 2),
            "current_stock": current_stock,
        })

    return round(total_price, 2), line_items


def _fetch_and_verify_razorpay_order(
    razorpay_order_id: str,
    expected_amount_paise: int,
    expected_uid: str,
    key_id: str,
    key_secret: str,
) -> Dict[str, Any]:
    auth_str = f"{key_id}:{key_secret}"
    b64_auth = base64.b64encode(auth_str.encode()).decode()
    try:
        resp = requests.get(
            f"https://api.razorpay.com/v1/orders/{razorpay_order_id}",
            headers={"Authorization": f"Basic {b64_auth}"},
            timeout=10,
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Unable to reach payment gateway: {exc}")

    if resp.status_code != 200:
        raise HTTPException(status_code=400, detail="Invalid Razorpay order reference")

    rzp_order = resp.json() or {}
    if int(rzp_order.get("amount") or 0) != int(expected_amount_paise):
        raise HTTPException(status_code=400, detail="Payment amount does not match authoritative order total")
    if str(rzp_order.get("currency") or "").upper() != "INR":
        raise HTTPException(status_code=400, detail="Invalid Razorpay currency")

    order_owner = (rzp_order.get("notes") or {}).get("user_id")
    if order_owner and order_owner != expected_uid:
        raise HTTPException(status_code=403, detail="Razorpay order belongs to a different user")

    return rzp_order


@router.post("/api/orders/create")
def create_order(
    data: dict = Body(...),
    auth_user_id: str = Depends(get_user_id),
):
    """Authoritative order creation with verified Clerk identity, server-side pricing, stock validation, and Razorpay HMAC + amount verification."""
    assert_owner(data.get("user_id"), auth_user_id)
    uid = auth_user_id

    try:
        client = get_supabase_admin()

        payment_method_raw = str(data.get("payment_method") or "COD").strip().lower()
        if payment_method_raw not in ("cod", "razorpay"):
            raise HTTPException(status_code=400, detail="Unsupported payment method")

        # Authoritative price calculation from products table (never trust client total_price/price)
        server_total, line_items = _compute_authoritative_cart(client, data.get("items") or [])
        server_amount_paise = int(round(server_total * 100))

        normalized_method = "Razorpay" if payment_method_raw == "razorpay" else "COD"
        razorpay_payment_id = str(data.get("razorpay_payment_id") or "").strip()
        razorpay_order_id = str(data.get("razorpay_order_id") or "").strip()
        razorpay_signature = str(data.get("razorpay_signature") or "").strip()

        if normalized_method == "Razorpay":
            if not razorpay_payment_id or not razorpay_order_id or not razorpay_signature:
                raise HTTPException(
                    status_code=400,
                    detail="razorpay_payment_id, razorpay_order_id, and razorpay_signature are required",
                )

            # Idempotency guard against duplicate submissions / payment replay
            existing_pay = (
                client.table("payments")
                .select("id,order_id,razorpay_id")
                .eq("razorpay_id", razorpay_payment_id)
                .maybe_single()
                .execute()
            )
            existing_pay_row = existing_pay.data if existing_pay and hasattr(existing_pay, "data") else None
            if existing_pay_row and existing_pay_row.get("order_id"):
                existing_order = (
                    client.table("orders")
                    .select("id,user_id,total_price")
                    .eq("id", existing_pay_row["order_id"])
                    .maybe_single()
                    .execute()
                )
                existing_order_row = existing_order.data if existing_order and hasattr(existing_order, "data") else None
                if existing_order_row and existing_order_row.get("user_id") == uid:
                    return {
                        "status": "ok",
                        "order_id": existing_order_row["id"],
                        "total_price": existing_order_row.get("total_price", server_total),
                        "idempotent": True,
                    }
                raise HTTPException(status_code=409, detail="Payment transaction already linked to another order")

            key_id = (os.environ.get("RAZORPAY_KEY_ID") or os.environ.get("NEXT_PUBLIC_RAZORPAY_KEY_ID") or "").strip()
            key_secret = (os.environ.get("RAZORPAY_KEY_SECRET") or "").strip()
            if not key_id or not key_secret:
                raise HTTPException(status_code=500, detail="Payment verification is not configured on server")

            if not _verify_razorpay_signature(razorpay_order_id, razorpay_payment_id, razorpay_signature, key_secret):
                raise HTTPException(status_code=400, detail="Invalid Razorpay payment signature")

            _fetch_and_verify_razorpay_order(
                razorpay_order_id=razorpay_order_id,
                expected_amount_paise=server_amount_paise,
                expected_uid=uid,
                key_id=key_id,
                key_secret=key_secret,
            )

        # 1. Sync User Profile safely without altering role
        email = str(data.get("email") or "").strip()
        try:
            existing_user = client.table("users").select("id,role").eq("id", uid).maybe_single().execute()
            if existing_user and getattr(existing_user, "data", None):
                user_updates: Dict[str, Any] = {}
                if data.get("phone"):
                    user_updates["phone"] = str(data.get("phone"))[:40]
                if data.get("name"):
                    user_updates["name"] = str(data.get("name"))[:200]
                if user_updates:
                    client.table("users").update(user_updates).eq("id", uid).execute()
            else:
                name = str(data.get("name") or (email.split("@")[0] if email else "User"))[:200]
                user_payload: Dict[str, Any] = {"id": uid, "email": email, "name": name, "role": "user"}
                if data.get("phone"):
                    user_payload["phone"] = str(data.get("phone"))[:40]
                client.table("users").insert(user_payload).execute()
        except Exception as ue:
            print(f"User sync in create_order failed (non-critical): {ue}")

        # 2. Save Address
        address = data.get("address")
        if isinstance(address, dict):
            try:
                addr_payload = {"user_id": uid}
                for key in ["street", "city", "state", "zip_code"]:
                    if address.get(key):
                        addr_payload[key] = str(address.get(key))[:300]
                res_addr = client.table("addresses").select("user_id").eq("user_id", uid).maybe_single().execute()
                if res_addr and hasattr(res_addr, "data") and res_addr.data:
                    client.table("addresses").update(addr_payload).eq("user_id", uid).execute()
                else:
                    client.table("addresses").insert(addr_payload).execute()
            except Exception as ae:
                print(f"Address save failed: {ae}")

        # 3. Create Order Record (status & total enforced server-side)
        order_payload = {
            "user_id": uid,
            "total_price": server_total,
            "payment_method": normalized_method,
            "status": "confirmed",
        }
        order_res = client.table("orders").insert(order_payload).execute()
        if not order_res.data:
            raise HTTPException(status_code=500, detail="Failed to insert order record")

        oid = order_res.data[0]["id"]

        # 4. Create Order Items & Decrement Stock
        formatted_items = []
        for item in line_items:
            formatted_items.append({
                "order_id": oid,
                "product_id": item["product_id"],
                "quantity": item["quantity"],
                "price": item["unit_price"],
            })
            try:
                new_stock = max(0, item["current_stock"] - item["quantity"])
                client.table("products").update({"stock": new_stock}).eq("id", item["product_id"]).execute()
            except Exception as se:
                print(f"Stock sync failed for product {item['product_id']}: {se}")

        client.table("order_items").insert(formatted_items).execute()

        # 5. Record Verified Razorpay Payment
        if normalized_method == "Razorpay":
            try:
                payment_payload = {
                    "order_id": oid,
                    "amount": server_total,
                    "status": "completed",
                    "razorpay_id": razorpay_payment_id,
                }
                client.table("payments").insert(payment_payload).execute()
            except Exception as pe:
                print(f"Payment record warning: {pe}")

        # 6. Clear user cart items in DB
        try:
            cart_res = client.table("carts").select("id").eq("user_id", uid).maybe_single().execute()
            if cart_res and hasattr(cart_res, "data") and cart_res.data:
                client.table("cart_items").delete().eq("cart_id", cart_res.data["id"]).execute()
        except Exception as ce:
            print(f"Cart cleanup notice: {ce}")

        return {"status": "ok", "order_id": oid, "total_price": server_total}
    except HTTPException:
        raise
    except Exception as exc:
        print(f"Order Placement Failed: {exc}")
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/api/orders/user/{user_id}")
def get_user_orders(
    user_id: str,
    limit: int = 30,
    offset: int = 0,
    auth_user_id: str = Depends(get_user_id),
):
    """Personalised order tracking for the authenticated user (batched, no N+1 queries)."""
    assert_owner(user_id, auth_user_id)
    try:
        client = get_supabase_admin()
        safe_limit = max(1, min(int(limit or 30), 100))
        safe_offset = max(0, int(offset or 0))
        res = (
            client.table("orders")
            .select("id,user_id,total_price,payment_method,status,created_at")
            .eq("user_id", auth_user_id)
            .order("created_at", desc=True)
            .range(safe_offset, safe_offset + safe_limit - 1)
            .execute()
        )
        orders_data = res.data or []
        if not orders_data:
            return []

        order_ids = [o["id"] for o in orders_data if o.get("id") is not None]

        addr_res = client.table("addresses").select("id,user_id,street,city,state,zip_code").eq("user_id", auth_user_id).maybe_single().execute()
        shared_address = addr_res.data if addr_res and hasattr(addr_res, "data") else None

        items_by_order: dict = {}
        all_product_ids = set()
        if order_ids:
            items_res = (
                client.table("order_items")
                .select("id,order_id,product_id,quantity,price")
                .in_("order_id", order_ids)
                .execute()
            )
            for it in (items_res.data or []):
                oid = it.get("order_id")
                items_by_order.setdefault(oid, []).append(it)
                if it.get("product_id"):
                    all_product_ids.add(it["product_id"])

        p_map: dict = {}
        if all_product_ids:
            try:
                p_res = client.table("products").select("id,title,image_url,price,category").in_("id", list(all_product_ids)).execute()
                p_map = {p["id"]: p for p in (p_res.data or [])}
            except Exception as pe:
                print(f"Product hydration error for orders: {pe}")

        for order in orders_data:
            items = items_by_order.get(order["id"], [])
            for it in items:
                pid = it.get("product_id")
                if pid in p_map:
                    it["products"] = p_map[pid]
            order["order_items"] = items
            order["address"] = shared_address

        return orders_data
    except Exception as exc:
        print(f"Fetch Orders Error: {exc}")
        return []


@router.get("/api/payments/user/{user_id}")
def get_user_payments(user_id: str, auth_user_id: str = Depends(get_user_id)):
    """Fetch complete payment transaction history for the authenticated user."""
    assert_owner(user_id, auth_user_id)
    try:
        client = get_supabase_admin()
        orders_res = (
            client.table("orders")
            .select("id,total_price,payment_method,status,created_at")
            .eq("user_id", auth_user_id)
            .order("created_at", desc=True)
            .execute()
        )
        orders = orders_res.data or []
        if not orders:
            return []

        order_ids = [o["id"] for o in orders]
        payments_res = (
            client.table("payments")
            .select("id,order_id,amount,status,razorpay_id,created_at")
            .in_("order_id", order_ids)
            .order("created_at", desc=True)
            .execute()
        )
        payments = payments_res.data or []
        payment_by_order = {p["order_id"]: p for p in payments}

        transactions = []
        for o in orders:
            p = payment_by_order.get(o["id"])
            is_rzp = str(o.get("payment_method", "")).lower() == "razorpay"
            is_confirmed = str(o.get("status", "")).lower() in ["confirmed", "completed", "delivered"]

            transactions.append({
                "id": p["id"] if p else f"tx_{o['id']}",
                "order_id": o["id"],
                "amount": p["amount"] if p else o.get("total_price", 0),
                "payment_method": o.get("payment_method", "COD"),
                "status": "completed" if (is_rzp or is_confirmed) else (o.get("status") if o.get("status") == "cancelled" else "pending"),
                "razorpay_id": p.get("razorpay_id") if p else None,
                "created_at": p.get("created_at") if p else o.get("created_at"),
            })

        return transactions
    except Exception as exc:
        print(f"Error fetching payments for user {auth_user_id}: {exc}")
        return []


@router.put("/api/orders/{order_id}/cancel")
def cancel_user_order(order_id: int, auth_user_id: str = Depends(get_user_id)):
    try:
        client = get_supabase_admin()
        order = client.table("orders").select("id,user_id,status").eq("id", order_id).maybe_single().execute()
        row = order.data if order and hasattr(order, "data") else None
        if not row:
            raise HTTPException(status_code=404, detail="Order not found")

        assert_owner(row.get("user_id"), auth_user_id)

        if row["status"] not in ["pending_payment", "confirmed", "processing"]:
            raise HTTPException(status_code=400, detail=f"Cannot cancel in {row['status']} state")

        client.table("orders").update({"status": "cancelled"}).eq("id", order_id).eq("user_id", auth_user_id).execute()
        return {"status": "ok"}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/api/orders/repair")
def repair_orders(
    data: dict = Body(default={}),
    auth_user_id: str = Depends(get_user_id),
):
    """Safely claim orphaned legacy non-Clerk orders matching the user's Clerk-verified email."""
    assert_owner(data.get("user_id"), auth_user_id)
    verified_emails = fetch_clerk_verified_emails(auth_user_id)
    if not verified_emails:
        raise HTTPException(status_code=403, detail="Verified email from Clerk is required for order recovery")

    try:
        client = get_supabase_admin()
        user_ids_res = client.table("users").select("id").in_("email", verified_emails).execute()
        # Only reassign strictly legacy non-Clerk records; never reassign orders belonging to another Clerk `user_*` account
        legacy_ids = [
            u["id"]
            for u in (user_ids_res.data or [])
            if u.get("id") and u["id"] != auth_user_id and not str(u["id"]).startswith("user_")
        ]
        if not legacy_ids:
            return {"status": "ok", "count": 0}

        res = client.table("orders").update({"user_id": auth_user_id}).in_("user_id", legacy_ids).execute()
        return {"status": "ok", "count": len(res.data or [])}
    except HTTPException:
        raise
    except Exception as exc:
        print(f"Repair Error: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/api/orders/razorpay/create-order")
def create_razorpay_order(
    data: dict = Body(...),
    auth_user_id: str = Depends(get_user_id),
):
    """Create a Razorpay order with server-computed authoritative amount from cart items."""
    try:
        key_id = (os.environ.get("RAZORPAY_KEY_ID") or os.environ.get("NEXT_PUBLIC_RAZORPAY_KEY_ID") or "").strip()
        key_secret = (os.environ.get("RAZORPAY_KEY_SECRET") or "").strip()
        if not key_id or not key_secret:
            raise HTTPException(status_code=500, detail="Payment gateway not configured")

        client = get_supabase_admin()
        server_total, _ = _compute_authoritative_cart(client, data.get("items") or [])
        amount_in_paise = int(round(server_total * 100))

        raw_receipt = str(data.get("receipt") or f"rcpt_{int(time.time())}_{uuid.uuid4().hex[:6]}")[:40]
        raw_notes = data.get("notes") if isinstance(data.get("notes"), dict) else {}
        notes = {**raw_notes, "user_id": auth_user_id}

        auth_str = f"{key_id}:{key_secret}"
        b64_auth = base64.b64encode(auth_str.encode()).decode()

        resp = requests.post(
            "https://api.razorpay.com/v1/orders",
            headers={"Authorization": f"Basic {b64_auth}", "Content-Type": "application/json"},
            json={
                "amount": amount_in_paise,
                "currency": "INR",
                "receipt": raw_receipt,
                "notes": notes,
            },
            timeout=10,
        )

        if resp.status_code not in (200, 201):
            raise HTTPException(status_code=resp.status_code, detail=resp.text)

        order_data = resp.json()
        return {
            "success": True,
            "order": order_data,
            "key_id": key_id,
            "server_total": server_total,
        }
    except HTTPException:
        raise
    except Exception as exc:
        print(f"Error creating Razorpay order: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))
