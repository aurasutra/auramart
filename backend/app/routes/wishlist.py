from fastapi import APIRouter, Depends, HTTPException

from app.auth import assert_owner, get_user_id
from app.db import get_supabase_admin

router = APIRouter(prefix="/api/wishlist", tags=["wishlist"])


@router.get("/{user_id}")
def get_wishlist(user_id: str, auth_user_id: str = Depends(get_user_id)):
    assert_owner(user_id, auth_user_id)
    try:
        client = get_supabase_admin()
        data = client.table("wishlists").select("product_id").eq("user_id", auth_user_id).execute()
        return [item["product_id"] for item in (data.data or [])]
    except Exception as exc:
        print(f"Wishlist Error: {exc}")
        return []


@router.post("/{user_id}/{product_id}")
def add_to_wishlist(user_id: str, product_id: int, auth_user_id: str = Depends(get_user_id)):
    assert_owner(user_id, auth_user_id)
    try:
        client = get_supabase_admin()

        user_check = client.table("users").select("id").eq("id", auth_user_id).maybe_single().execute()
        if not user_check or not getattr(user_check, "data", None):
            client.table("users").insert({"id": auth_user_id, "name": "Authentic User", "role": "user"}).execute()

        existing = (
            client.table("wishlists")
            .select("product_id")
            .eq("user_id", auth_user_id)
            .eq("product_id", product_id)
            .execute()
        )
        if not existing.data:
            client.table("wishlists").insert({"user_id": auth_user_id, "product_id": product_id}).execute()
        return {"status": "ok"}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/{user_id}/{product_id}")
def remove_from_wishlist(user_id: str, product_id: int, auth_user_id: str = Depends(get_user_id)):
    assert_owner(user_id, auth_user_id)
    try:
        client = get_supabase_admin()
        client.table("wishlists").delete().eq("user_id", auth_user_id).eq("product_id", product_id).execute()
        return {"status": "ok"}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
