import os
import time
from typing import Dict

import requests
from fastapi import APIRouter, Body, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel

from app.auth import require_admin
from app.db import get_supabase_admin

router = APIRouter(tags=["admin"], dependencies=[Depends(require_admin)])

ALLOWED_ORDER_STATUSES = {
    "pending_payment",
    "confirmed",
    "processing",
    "shipped",
    "out_for_delivery",
    "delivered",
    "cancelled",
    "refunded",
}
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024

class Product(BaseModel):
    title: str
    description: str
    price: float
    category: str
    image_url: str
    is_sale: bool
    sold: bool
    stock: int = 10

@router.get("/api/admin/orders")
def get_all_orders(limit: int = 200, offset: int = 0):
    try:
      safe_limit = max(1, min(int(limit or 200), 500))
      safe_offset = max(0, int(offset or 0))
      client = get_supabase_admin()
      try:
        data = client.table("orders").select("id,user_id,total_price,payment_method,status,created_at, users(name, email, phone)").order("created_at", desc=True).range(safe_offset, safe_offset + safe_limit - 1).execute()
      except Exception:
        data = client.table("orders").select("id,user_id,total_price,payment_method,status,created_at").order("created_at", desc=True).range(safe_offset, safe_offset + safe_limit - 1).execute()
      return data.data or []
    except Exception:
        return []

@router.get("/api/admin/orders/{order_id}")
def get_order_detail(order_id: int):
    try:
        client = get_supabase_admin()
        order_res = client.table("orders").select("*, users(name, email, phone)").eq("id", order_id).maybe_single().execute()
        if not order_res.data:
            raise HTTPException(status_code=404, detail="Order not found")
        items = client.table("order_items").select("*, products(title, image_url)").eq("order_id", order_id).execute()
        uid = order_res.data.get("user_id")
        addr_res = client.table("addresses").select("*").eq("user_id", uid).maybe_single().execute()
        return {"order": order_res.data, "items": items.data or [], "address": addr_res.data}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/api/admin/orders/{order_id}/status")
def update_order_status(order_id: int, status: str):
    clean_status = str(status or "").strip().lower()
    if clean_status not in ALLOWED_ORDER_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid order status")
    try:
        client = get_supabase_admin()
        res = client.table("orders").update({"status": clean_status}).eq("id", order_id).execute()
        if not res.data:
            raise HTTPException(status_code=404, detail="Order not found")
        return {"status": "ok"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/api/admin/users")
def get_all_users(limit: int = 200, offset: int = 0):
    try:
        safe_limit = max(1, min(int(limit or 200), 500))
        safe_offset = max(0, int(offset or 0))
        client = get_supabase_admin()
        data = client.table("users").select("id,email,name,phone,role,avatar_url,created_at, addresses(city,state,zip_code)").order("created_at", desc=True).range(safe_offset, safe_offset + safe_limit - 1).execute()
        return data.data or []
    except Exception:
        return []

@router.get("/api/admin/stats")
def get_admin_stats():
    try:
        client = get_supabase_admin()
        revenue_res = client.table("orders").select("total_price").neq("status", "cancelled").execute()
        total_revenue = sum(o.get("total_price", 0) for o in (revenue_res.data or []))
        orders_res = client.table("orders").select("id", count="exact").limit(1).execute()
        total_orders = orders_res.count if getattr(orders_res, 'count', None) is not None else len(orders_res.data or [])
        pending_res = client.table("orders").select("id", count="exact").in_("status", ["pending_payment", "confirmed", "processing"]).limit(1).execute()
        pending_orders = pending_res.count if getattr(pending_res, 'count', None) is not None else len(pending_res.data or [])
        prod_res = client.table("products").select("id", count="exact").limit(1).execute()
        total_products = prod_res.count if getattr(prod_res, 'count', None) is not None else len(prod_res.data or [])
        user_res = client.table("users").select("id", count="exact").limit(1).execute()
        total_users = user_res.count if getattr(user_res, 'count', None) is not None else len(user_res.data or [])
        return {"total_orders": total_orders, "total_revenue": total_revenue, "pending_orders": pending_orders, "total_products": total_products, "total_users": total_users}
    except Exception:
        return {"total_revenue": 0, "total_orders": 0, "pending_orders": 0, "total_products": 0, "total_users": 0}

@router.post("/api/admin/upload/product-image/{product_id}")
def upload_image(product_id: int, file: UploadFile = File(...)):
    content_type = (file.content_type or "").lower().strip()
    if content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=400, detail="Only JPEG, PNG, or WebP images are allowed")
    try:
        client = get_supabase_admin()
        content = file.file.read()
        if not content or len(content) > MAX_IMAGE_BYTES:
            raise HTTPException(status_code=400, detail="Image size must be under 5 MB")
        ext = "jpg" if "jpeg" in content_type or "jpg" in content_type else ("png" if "png" in content_type else "webp")
        path = f"products/{product_id}/{int(time.time())}.{ext}"
        try:
            client.storage.from_("ecommerce").upload(path, content, {"content-type": content_type})
        except Exception:
            client.storage.from_("ecommerce").update(path, content, {"content-type": content_type})
        url_res = client.storage.from_("ecommerce").get_public_url(path)
        public_url = url_res.public_url if hasattr(url_res, 'public_url') else (url_res if isinstance(url_res, str) else url_res.get("publicUrl", ""))
        client.table("products").update({"image_url": public_url}).eq("id", product_id).execute()
        return {"url": public_url}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/api/admin/upload/temp")
def upload_temp_image(file: UploadFile = File(...)):
    content_type = (file.content_type or "").lower().strip()
    if content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=400, detail="Only JPEG, PNG, or WebP images are allowed")
    try:
        client = get_supabase_admin()
        content = file.file.read()
        if not content or len(content) > MAX_IMAGE_BYTES:
            raise HTTPException(status_code=400, detail="Image size must be under 5 MB")
        ext = "jpg" if "jpeg" in content_type or "jpg" in content_type else ("png" if "png" in content_type else "webp")
        path = f"temp/{int(time.time())}.{ext}"
        client.storage.from_("ecommerce").upload(path, content, {"content-type": content_type})
        url_res = client.storage.from_("ecommerce").get_public_url(path)
        public_url = url_res.public_url if hasattr(url_res, 'public_url') else (url_res if isinstance(url_res, str) else url_res.get("publicUrl", ""))
        return {"url": public_url}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.patch("/api/admin/products/{id}/stock")
def update_stock(id: int, data: Dict[str, int] = Body(...)):
    client = get_supabase_admin()
    stock = data.get("stock", 0)
    client.table("products").update({"stock": stock}).eq("id", id).execute()
    return {"status": "ok"}

@router.post("/api/admin/products")
def create_product(product: Product):
    client = get_supabase_admin()
    res = client.table("products").insert(product.model_dump()).execute()
    return res.data[0]

@router.put("/api/admin/products/{id}")
def update_product(id: int, product: Product):
    client = get_supabase_admin()
    res = client.table("products").update(product.model_dump()).eq("id", id).execute()
    return res.data[0]

@router.delete("/api/admin/products/{id}")
def delete_product(id: int):
    client = get_supabase_admin()
    try:
        # 1. Critical Check: Order History
        orders = client.table("order_items").select("id").eq("product_id", id).execute()
        if orders and hasattr(orders, "data") and len(orders.data) > 0:
            raise Exception("Cannot delete product with existing order history. It must be kept for financial records.")

        # 2. Cleanup non-critical dependencies
        # Table names verified by route inspections
        client.table("reviews").delete().eq("product_id", id).execute()
        client.table("cart_items").delete().eq("product_id", id).execute()
        client.table("wishlists").delete().eq("product_id", id).execute()
        
        # 3. Final Delete
        client.table("products").delete().eq("id", id).execute()
        return {"status": "ok"}
    except Exception as e:
        msg = str(e)
        if "foreign key constraint" in msg.lower():
            if "order_items" in msg.lower():
                msg = "Cannot delete: Product is in order history."
            elif "reviews" in msg.lower():
                msg = "Please clear product reviews first."
        
        print(f"Admin Delete Error: {e}")
        raise HTTPException(status_code=400, detail=msg)

@router.post("/api/admin/sync-clerk-users")
def sync_clerk_users():
    secret_key = os.getenv("CLERK_SECRET_KEY")
    if not secret_key:
        raise HTTPException(status_code=500, detail="CLERK_SECRET_KEY not set")
    try:
        headers = {"Authorization": f"Bearer {secret_key}"}
        res = requests.get("https://api.clerk.com/v1/users?limit=500", headers=headers)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail="Clerk API Error")
        clerk_users = res.json()
        client = get_supabase_admin()
        synced = 0
        for u in clerk_users:
            uid = u.get("id")
            email = u.get("email_addresses")[0].get("email_address") if u.get("email_addresses") else "unknown@email.com"
            name = f"{u.get('first_name') or ''} {u.get('last_name') or ''}".strip() or email.split("@")[0]
            avatar = u.get("image_url")
            payload = {"id": uid, "email": email, "name": name, "avatar_url": avatar}
            try:
                res_existing = client.table("users").select("role").eq("id", uid).maybe_single().execute()
                if not res_existing or not hasattr(res_existing, "data") or not res_existing.data:
                    payload["role"] = "user"
                else:
                    payload["role"] = res_existing.data.get("role", "user")
                client.table("users").upsert(payload, on_conflict="id").execute()
                synced += 1
            except Exception:
                pass
        return {"status": "ok", "total_in_clerk": len(clerk_users), "synced": synced, "failed": len(clerk_users) - synced}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
