import os
import time
from typing import Any, Dict

import requests
from fastapi import APIRouter, Body, Depends, File, HTTPException, UploadFile

from app.auth import assert_owner, get_user_id
from app.db import get_supabase_admin

router = APIRouter(prefix="/api/users", tags=["users"])

USER_PUBLIC_SAFE_COLUMNS = "id,email,name,phone,role,avatar_url,created_at"
ALLOWED_AVATAR_MIME_TO_EXT = {
    "image/jpeg": "jpg",
    "image/jpg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}
MAX_AVATAR_BYTES = 5 * 1024 * 1024


@router.post("/profile")
@router.post("/sync")
def create_or_update_user(
    data: Dict[str, Any] = Body(...),
    auth_user_id: str = Depends(get_user_id),
):
    """Sync authenticated user profile without overwriting existing custom info or escalating roles."""
    body_id = data.get("id")
    if body_id and body_id != auth_user_id:
        raise HTTPException(status_code=403, detail="Forbidden: user ID mismatch")

    client = get_supabase_admin()
    user_id = auth_user_id

    try:
        email = str(data.get("email") or "").strip()

        existing_res = client.table("users").select(USER_PUBLIC_SAFE_COLUMNS).eq("id", user_id).maybe_single().execute()
        existing = existing_res.data if existing_res and hasattr(existing_res, "data") else None

        if existing:
            updates: Dict[str, Any] = {}
            if email and not existing.get("email"):
                updates["email"] = email
            if data.get("name") and not existing.get("name"):
                updates["name"] = str(data.get("name"))[:200]
            if data.get("avatar_url") and not existing.get("avatar_url"):
                updates["avatar_url"] = str(data.get("avatar_url"))[:1000]
            if data.get("phone") and not existing.get("phone"):
                updates["phone"] = str(data.get("phone"))[:40]

            if updates:
                client.table("users").update(updates).eq("id", user_id).execute()

            final = client.table("users").select(USER_PUBLIC_SAFE_COLUMNS).eq("id", user_id).single().execute()
            return final.data

        # Do NOT reassign primary ID of an existing active Clerk account by arbitrary email.
        # Only bridge strictly legacy non-Clerk rows if no active Clerk ID exists.
        if email:
            existing_by_email = (
                client.table("users")
                .select(USER_PUBLIC_SAFE_COLUMNS)
                .eq("email", email)
                .maybe_single()
                .execute()
            )
            legacy_row = existing_by_email.data if existing_by_email and hasattr(existing_by_email, "data") else None
            if legacy_row and not str(legacy_row.get("id") or "").startswith("user_"):
                client.table("users").update({"id": user_id}).eq("id", legacy_row["id"]).execute()
                final = client.table("users").select(USER_PUBLIC_SAFE_COLUMNS).eq("id", user_id).single().execute()
                return final.data

        payload: Dict[str, Any] = {
            "id": user_id,
            "name": str(data.get("name") or "User")[:200],
            "email": email,
            "avatar_url": str(data.get("avatar_url"))[:1000] if data.get("avatar_url") else None,
            "role": "user",
        }
        if data.get("phone"):
            payload["phone"] = str(data.get("phone"))[:40]
        client.table("users").insert(payload).execute()
        final = client.table("users").select(USER_PUBLIC_SAFE_COLUMNS).eq("id", user_id).single().execute()
        return final.data
    except HTTPException:
        raise
    except Exception as exc:
        print(f"CRITICAL: User Sync Error: {exc}")
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/{user_id}")
def get_user(user_id: str, auth_user_id: str = Depends(get_user_id)):
    """Get authenticated user profile."""
    assert_owner(user_id, auth_user_id)
    client = get_supabase_admin()
    try:
        data = client.table("users").select(USER_PUBLIC_SAFE_COLUMNS).eq("id", auth_user_id).maybe_single().execute()
        if not data or not getattr(data, "data", None):
            raise HTTPException(status_code=404, detail="User not found")
        return data.data
    except HTTPException:
        raise
    except Exception as exc:
        print(f"CRITICAL: User Profile Fetch Error: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/{user_id}/address")
def get_user_address(user_id: str, auth_user_id: str = Depends(get_user_id)):
    """Get saved address for authenticated user including phone number."""
    assert_owner(user_id, auth_user_id)
    client = get_supabase_admin()
    try:
        data = client.table("addresses").select("id,user_id,street,city,state,zip_code").eq("user_id", auth_user_id).maybe_single().execute()
        addr_dict = (data.data if data and hasattr(data, "data") else None) or {}
        if addr_dict:
            try:
                user_res = client.table("users").select("phone").eq("id", auth_user_id).maybe_single().execute()
                if user_res and user_res.data and user_res.data.get("phone"):
                    addr_dict["phone"] = user_res.data["phone"]
            except Exception as pe:
                print(f"Address phone hydration notice: {pe}")
        return addr_dict
    except Exception:
        return {}


@router.post("/{user_id}/address")
def save_user_address(
    user_id: str,
    address: Dict[str, Any] = Body(...),
    auth_user_id: str = Depends(get_user_id),
):
    """Save or update authenticated user shipping address and contact phone."""
    assert_owner(user_id, auth_user_id)
    client = get_supabase_admin()
    try:
        payload = {
            "user_id": auth_user_id,
            "street": str(address.get("street") or "")[:300],
            "city": str(address.get("city") or "")[:120],
            "state": str(address.get("state") or "")[:120],
            "zip_code": str(address.get("zip_code") or "")[:20],
        }

        phone = address.get("phone")
        if phone and str(phone).strip():
            try:
                client.table("users").update({"phone": str(phone).strip()[:40]}).eq("id", auth_user_id).execute()
            except Exception as pe:
                print(f"Phone update notice in save_user_address: {pe}")

        res_existing = client.table("addresses").select("user_id").eq("user_id", auth_user_id).maybe_single().execute()
        if res_existing and hasattr(res_existing, "data") and res_existing.data:
            client.table("addresses").update(payload).eq("user_id", auth_user_id).execute()
        else:
            client.table("addresses").insert(payload).execute()

        return {"status": "ok"}
    except Exception as exc:
        print(f"Address Save Error: {exc}")
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/{user_id}")
def update_user(
    user_id: str,
    updates: Dict[str, Any] = Body(...),
    auth_user_id: str = Depends(get_user_id),
):
    """Patch allowed profile fields for authenticated user only."""
    assert_owner(user_id, auth_user_id)
    client = get_supabase_admin()
    try:
        allowed: Dict[str, Any] = {}
        for key in ("name", "phone", "avatar_url"):
            if key in updates and updates[key] is not None and str(updates[key]).strip() != "":
                allowed[key] = str(updates[key]).strip()[:1000 if key == "avatar_url" else 200]
        if allowed:
            client.table("users").update(allowed).eq("id", auth_user_id).execute()
        final = client.table("users").select(USER_PUBLIC_SAFE_COLUMNS).eq("id", auth_user_id).maybe_single().execute()
        return (final.data if final and hasattr(final, "data") else None) or {"status": "ok"}
    except Exception as exc:
        print(f"User Update Error: {exc}")
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/{user_id}/avatar")
def upload_avatar(
    user_id: str,
    body: Dict[str, Any] = Body(...),
    auth_user_id: str = Depends(get_user_id),
):
    """Update authenticated user avatar URL."""
    assert_owner(user_id, auth_user_id)
    client = get_supabase_admin()
    avatar_url = str(body.get("avatar_url") or "").strip()[:1000]
    if avatar_url:
        if not avatar_url.startswith(("https://", "http://")):
            raise HTTPException(status_code=400, detail="Invalid avatar URL")
        client.table("users").update({"avatar_url": avatar_url}).eq("id", auth_user_id).execute()
    return {"status": "ok"}


@router.post("/{user_id}/avatar-upload")
def upload_avatar_file(
    user_id: str,
    file: UploadFile = File(...),
    auth_user_id: str = Depends(get_user_id),
):
    """Upload authenticated user avatar to Supabase Storage ('ecommerce' bucket)."""
    assert_owner(user_id, auth_user_id)
    content_type = (file.content_type or "").lower().strip()
    if content_type not in ALLOWED_AVATAR_MIME_TO_EXT:
        raise HTTPException(status_code=400, detail="Only JPEG, PNG, and WebP images are allowed")

    try:
        content = file.file.read()
        if not content or len(content) > MAX_AVATAR_BYTES:
            raise HTTPException(status_code=400, detail="Avatar size must be under 5 MB")

        ext = ALLOWED_AVATAR_MIME_TO_EXT[content_type]
        path = f"avatars/{auth_user_id}_{int(time.time())}.{ext}"
        client = get_supabase_admin()

        try:
            client.storage.from_("ecommerce").upload(path, content, {"content-type": content_type})
        except Exception:
            client.storage.from_("ecommerce").update(path, content, {"content-type": content_type})

        url_res = client.storage.from_("ecommerce").get_public_url(path)
        public_url = (
            url_res.public_url
            if hasattr(url_res, "public_url")
            else (url_res if isinstance(url_res, str) else url_res.get("publicUrl", ""))
        )

        if not public_url:
            raise HTTPException(status_code=500, detail="Failed to retrieve public URL from Supabase storage")

        client.table("users").update({"avatar_url": public_url}).eq("id", auth_user_id).execute()
        return {"status": "ok", "url": public_url}
    except HTTPException:
        raise
    except Exception as exc:
        print(f"Avatar upload to bucket failed: {exc}")
        raise HTTPException(status_code=500, detail=str(exc))


@router.delete("/account")
def delete_account(auth_user_id: str = Depends(get_user_id)):
    """Delete or anonymize the authenticated user's AuraMart account and delete Clerk login."""
    client = get_supabase_admin()
    try:
        # Remove cart, wishlist, and saved addresses immediately
        for tbl in ("cart", "wishlist", "addresses"):
            try:
                client.table(tbl).delete().eq("user_id", auth_user_id).execute()
            except Exception:
                pass

        orders_res = (
            client.table("orders")
            .select("id")
            .eq("user_id", auth_user_id)
            .limit(1)
            .execute()
        )
        has_orders = bool(orders_res and getattr(orders_res, "data", None))

        if has_orders:
            client.table("users").update(
                {
                    "name": "Deleted User",
                    "email": f"deleted_{auth_user_id}@deleted.auramart.local",
                    "phone": None,
                    "avatar_url": None,
                }
            ).eq("id", auth_user_id).execute()
        else:
            client.table("users").delete().eq("id", auth_user_id).execute()

        clerk_deleted = False
        clerk_secret = (os.getenv("CLERK_SECRET_KEY") or "").strip()
        if clerk_secret:
            resp = requests.delete(
                f"https://api.clerk.com/v1/users/{auth_user_id}",
                headers={"Authorization": f"Bearer {clerk_secret}"},
                timeout=10,
            )
            clerk_deleted = resp.status_code in (200, 204, 404)

        return {
            "success": True,
            "deleted": True,
            "clerk_deleted": clerk_deleted,
            "retained_order_records": has_orders,
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to delete account: {exc}")
