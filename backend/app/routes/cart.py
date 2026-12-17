from fastapi import APIRouter, Depends, HTTPException

from app.auth import assert_owner, get_user_id
from app.db import get_supabase_admin
from app.models import CartItem

router = APIRouter(prefix="/api/cart", tags=["cart"])


@router.get("/{user_id}")
def get_cart(user_id: str, auth_user_id: str = Depends(get_user_id)):
    assert_owner(user_id, auth_user_id)
    try:
        client = get_supabase_admin()

        # Ensure user exists (Handshake)
        user_check = client.table("users").select("id").eq("id", auth_user_id).maybe_single().execute()
        if not user_check or not getattr(user_check, "data", None):
            try:
                client.table("users").insert({"id": auth_user_id, "name": "Authentic User", "role": "user"}).execute()
            except Exception as ue:
                print(f"User handshake notice: {ue}")

        cart_res = client.table("carts").select("id").eq("user_id", auth_user_id).maybe_single().execute()
        cart_data = getattr(cart_res, "data", None) if cart_res else None

        if cart_data:
            items = (
                client.table("cart_items")
                .select("id,cart_id,product_id,quantity,created_at,products(title,price,image_url)")
                .eq("cart_id", cart_data["id"])
                .execute()
            )
            return (items.data if items and hasattr(items, "data") else []) or []
        return []
    except HTTPException:
        raise
    except Exception as exc:
        print(f"ERROR in get_cart: {exc}")
        return []


@router.post("/{user_id}/add")
def add_to_cart(user_id: str, item: CartItem, auth_user_id: str = Depends(get_user_id)):
    assert_owner(user_id, auth_user_id)
    if item.quantity < 1 or item.quantity > 50:
        raise HTTPException(status_code=400, detail="Quantity must be between 1 and 50")

    try:
        client = get_supabase_admin()

        # Validate product exists
        prod_check = client.table("products").select("id").eq("id", item.product_id).maybe_single().execute()
        if not prod_check or not getattr(prod_check, "data", None):
            raise HTTPException(status_code=404, detail="Product not found")

        user_check = client.table("users").select("id").eq("id", auth_user_id).maybe_single().execute()
        if not user_check or not getattr(user_check, "data", None):
            try:
                client.table("users").insert({"id": auth_user_id, "name": "Authentic User", "role": "user"}).execute()
            except Exception as ue:
                print(f"User handshake notice: {ue}")

        cart_res = client.table("carts").select("id").eq("user_id", auth_user_id).maybe_single().execute()
        cart_data = getattr(cart_res, "data", None) if cart_res else None

        if not cart_data:
            try:
                new_cart = client.table("carts").insert({"user_id": auth_user_id}).execute()
                if new_cart and getattr(new_cart, "data", None):
                    cart_id = new_cart.data[0]["id"]
                else:
                    c_fetch = client.table("carts").select("id").eq("user_id", auth_user_id).execute()
                    cart_id = c_fetch.data[0]["id"]
            except Exception:
                c_fetch = client.table("carts").select("id").eq("user_id", auth_user_id).execute()
                cart_id = c_fetch.data[0]["id"]
        else:
            cart_id = cart_data["id"]

        existing = (
            client.table("cart_items")
            .select("id,quantity")
            .eq("cart_id", cart_id)
            .eq("product_id", item.product_id)
            .maybe_single()
            .execute()
        )
        existing_data = getattr(existing, "data", None) if existing else None

        if existing_data:
            new_qty = min(50, existing_data["quantity"] + item.quantity)
            client.table("cart_items").update({"quantity": new_qty}).eq("id", existing_data["id"]).eq("cart_id", cart_id).execute()
        else:
            client.table("cart_items").insert({
                "cart_id": cart_id,
                "product_id": item.product_id,
                "quantity": item.quantity,
            }).execute()

        return {"status": "ok", "cart_id": cart_id}
    except HTTPException:
        raise
    except Exception as exc:
        print(f"CRITICAL ERROR in add_to_cart: {exc}")
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/{user_id}/update/{cart_item_id}")
def update_cart_item(user_id: str, cart_item_id: int, quantity: int, auth_user_id: str = Depends(get_user_id)):
    assert_owner(user_id, auth_user_id)
    if quantity > 50:
        raise HTTPException(status_code=400, detail="Quantity exceeds maximum per item (50)")

    try:
        client = get_supabase_admin()
        cart_res = client.table("carts").select("id").eq("user_id", auth_user_id).maybe_single().execute()
        cart_data = getattr(cart_res, "data", None) if cart_res else None
        if not cart_data:
            raise HTTPException(status_code=404, detail="Cart not found")

        cart_id = cart_data["id"]
        if quantity > 0:
            res = client.table("cart_items").update({"quantity": quantity}).eq("id", cart_item_id).eq("cart_id", cart_id).execute()
        else:
            res = client.table("cart_items").delete().eq("id", cart_item_id).eq("cart_id", cart_id).execute()
        if not getattr(res, "data", None):
            raise HTTPException(status_code=404, detail="Cart item not found")
        return {"status": "ok"}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/{user_id}/remove/{cart_item_id}")
def remove_from_cart(user_id: str, cart_item_id: int, auth_user_id: str = Depends(get_user_id)):
    assert_owner(user_id, auth_user_id)
    try:
        client = get_supabase_admin()
        cart_res = client.table("carts").select("id").eq("user_id", auth_user_id).maybe_single().execute()
        cart_data = getattr(cart_res, "data", None) if cart_res else None
        if not cart_data:
            raise HTTPException(status_code=404, detail="Cart not found")

        client.table("cart_items").delete().eq("id", cart_item_id).eq("cart_id", cart_data["id"]).execute()
        return {"status": "ok"}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/{user_id}/clear")
def clear_user_cart(user_id: str, auth_user_id: str = Depends(get_user_id)):
    assert_owner(user_id, auth_user_id)
    try:
        client = get_supabase_admin()
        cart_res = client.table("carts").select("id").eq("user_id", auth_user_id).maybe_single().execute()
        cart_data = getattr(cart_res, "data", None) if cart_res else None
        if cart_data:
            client.table("cart_items").delete().eq("cart_id", cart_data["id"]).execute()
        return {"status": "ok"}
    except Exception as exc:
        print(f"Error clearing user cart: {exc}")
        raise HTTPException(status_code=400, detail=str(exc))
