from fastapi import APIRouter, Response
from app.db import get_supabase_client

router = APIRouter(prefix="/api/products", tags=["products"])

PRODUCT_LIST_COLUMNS = "id,title,description,price,category,image_url,is_sale,sold,stock,created_at,reviews(rating)"


def _attach_rating_stats(prod: dict):
    revs = prod.pop("reviews", []) or []
    ratings = [r["rating"] for r in revs if isinstance(r, dict) and r.get("rating") is not None]
    if ratings:
        prod["avg_rating"] = round(sum(ratings) / len(ratings), 1)
        prod["review_count"] = len(ratings)
    else:
        prod["avg_rating"] = None
        prod["review_count"] = 0


@router.get("/categories")
def get_categories(response: Response):
    response.headers["Cache-Control"] = "public, max-age=300, stale-while-revalidate=900"
    try:
        client = get_supabase_client()
        data = client.table("categories").select("id,name").order("id", desc=False).execute()
        return data.data or []
    except Exception as e:
        print(f"Error fetching categories: {e}")
        return []


@router.get("/most-bought")
def get_most_bought(response: Response):
    response.headers["Cache-Control"] = "public, max-age=120, stale-while-revalidate=600"
    try:
        client = get_supabase_client()
        data = client.table("order_items").select("product_id, sum(quantity)").group_by("product_id").order_by("sum(quantity)", desc=True).limit(10).execute()
        return data.data or []
    except Exception as e:
        print(f"Error fetching most bought: {e}")
        return []


@router.get("")
@router.get("/", include_in_schema=False)
def get_products(
    response: Response,
    category: str = None,
    min_price: float = None,
    max_price: float = None,
    search: str = None,
    limit: int = 100,
    offset: int = 0,
):
    response.headers["Cache-Control"] = "public, max-age=60, stale-while-revalidate=300"
    try:
        safe_limit = max(1, min(int(limit or 100), 200))
        safe_offset = max(0, int(offset or 0))
        client = get_supabase_client()
        query = client.table("products").select(PRODUCT_LIST_COLUMNS)

        if category:
            query = query.eq("category", category)
        if min_price is not None:
            query = query.gte("price", min_price)
        if max_price is not None:
            query = query.lte("price", max_price)
        if search:
            query = query.ilike("title", f"%{search}%")

        data = query.order("id", desc=False).range(safe_offset, safe_offset + safe_limit - 1).execute()
        raw_products = data.data or []

        for p in raw_products:
            _attach_rating_stats(p)

        return raw_products
    except Exception as e:
        print(f"Error fetching products: {e}")
        return []


@router.get("/{product_id}")
def get_product(product_id: int, response: Response):
    response.headers["Cache-Control"] = "public, max-age=60, stale-while-revalidate=300"
    try:
        client = get_supabase_client()
        data = client.table("products").select(PRODUCT_LIST_COLUMNS).eq("id", product_id).single().execute()
        prod = data.data or {}
        if prod:
            _attach_rating_stats(prod)
        return prod
    except Exception as e:
        print(f"Error fetching product {product_id}: {e}")
        return {}
