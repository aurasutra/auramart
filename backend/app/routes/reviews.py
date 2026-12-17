from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from app.auth import assert_owner, get_user_id
from app.db import get_supabase_admin
from app.models import Review

router = APIRouter(prefix="/api/reviews", tags=["reviews"])


@router.post("")
@router.post("/", include_in_schema=False)
def create_review(
    review: Review,
    user_id: Optional[str] = None,
    auth_user_id: str = Depends(get_user_id),
):
    assert_owner(user_id, auth_user_id)
    if review.rating < 1 or review.rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")

    try:
        client = get_supabase_admin()

        user_check = client.table("users").select("id").eq("id", auth_user_id).maybe_single().execute()
        if not user_check or not getattr(user_check, "data", None):
            client.table("users").insert({"id": auth_user_id, "name": "Verified User", "role": "user"}).execute()

        order_id = None
        purchase_check = client.table("orders").select("id").eq("user_id", auth_user_id).execute()
        if purchase_check.data:
            order_ids = [o["id"] for o in purchase_check.data]
            item_check = (
                client.table("order_items")
                .select("order_id")
                .in_("order_id", order_ids)
                .eq("product_id", review.product_id)
                .limit(1)
                .execute()
            )
            if item_check.data:
                order_id = item_check.data[0]["order_id"]

        data = {
            "product_id": review.product_id,
            "user_id": auth_user_id,
            "rating": review.rating,
            "text": str(review.text or "").strip()[:2000],
            "order_id": order_id,
        }

        client.table("reviews").insert(data).execute()
        return {"status": "created"}
    except HTTPException:
        raise
    except Exception as exc:
        print(f"CRITICAL ERROR in create_review: {exc}")
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/product/{product_id}")
def get_product_reviews(product_id: int):
    try:
        client = get_supabase_admin()
        data = (
            client.table("reviews")
            .select("id,order_id,user_id,product_id,rating,text,created_at,users(name,avatar_url)")
            .eq("product_id", product_id)
            .order("created_at", desc=True)
            .execute()
        )
        return data.data or []
    except Exception:
        return []


@router.get("/user/{user_id}")
def get_user_reviews(user_id: str, auth_user_id: str = Depends(get_user_id)):
    """Fetch all reviews created by the authenticated user with product details."""
    assert_owner(user_id, auth_user_id)
    try:
        client = get_supabase_admin()
        data = (
            client.table("reviews")
            .select("id,order_id,user_id,product_id,rating,text,created_at,products(id,title,image_url,price)")
            .eq("user_id", auth_user_id)
            .order("created_at", desc=True)
            .execute()
        )
        return data.data or []
    except Exception as exc:
        print(f"Error fetching reviews for user {auth_user_id}: {exc}")
        return []


@router.get("/order/{order_id}")
def get_order_reviews(order_id: int, auth_user_id: str = Depends(get_user_id)):
    client = get_supabase_admin()
    order_res = client.table("orders").select("id,user_id").eq("id", order_id).maybe_single().execute()
    order_row = order_res.data if order_res and hasattr(order_res, "data") else None
    if not order_row:
        raise HTTPException(status_code=404, detail="Order not found")
    assert_owner(order_row.get("user_id"), auth_user_id)

    data = client.table("reviews").select("id,order_id,user_id,product_id,rating,text,created_at").eq("order_id", order_id).execute()
    return data.data or []


@router.delete("/{review_id}")
def delete_review(review_id: int, auth_user_id: str = Depends(get_user_id)):
    try:
        client = get_supabase_admin()
        existing = client.table("reviews").select("id,user_id").eq("id", review_id).maybe_single().execute()
        row = existing.data if existing and hasattr(existing, "data") else None
        if not row:
            raise HTTPException(status_code=404, detail="Review not found")
        assert_owner(row.get("user_id"), auth_user_id)

        client.table("reviews").delete().eq("id", review_id).eq("user_id", auth_user_id).execute()
        return {"status": "deleted"}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/{review_id}")
def update_review(review_id: int, review: Review, auth_user_id: str = Depends(get_user_id)):
    if review.rating < 1 or review.rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")

    try:
        client = get_supabase_admin()
        existing = client.table("reviews").select("id,user_id").eq("id", review_id).maybe_single().execute()
        row = existing.data if existing and hasattr(existing, "data") else None
        if not row:
            raise HTTPException(status_code=404, detail="Review not found")
        assert_owner(row.get("user_id"), auth_user_id)

        data = {
            "rating": review.rating,
            "text": str(review.text or "").strip()[:2000],
        }
        client.table("reviews").update(data).eq("id", review_id).eq("user_id", auth_user_id).execute()
        return {"status": "updated"}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
