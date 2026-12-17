import base64
import os
import time
from typing import Any, Dict, Optional

import jwt
import requests
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.db import get_supabase_admin

security = HTTPBearer(auto_error=False)

_JWKS_CACHE: Dict[str, Any] = {"keys": None, "url": None, "expires_at": 0.0}
_JWKS_TTL_SECONDS = 300.0


def _derive_jwks_url() -> Optional[str]:
    explicit = os.getenv("CLERK_JWKS_URL")
    if explicit:
        return explicit.strip()

    pub = (
        os.getenv("CLERK_PUBLISHABLE_KEY")
        or os.getenv("CLERK_PUBLIC_KEY")
        or os.getenv("VITE_CLERK_PUBLISHABLE_KEY")
        or os.getenv("EXPO_PUBLIC_CLERK_PUBLISHABLE_KEY")
        or ""
    ).strip()
    if pub.startswith(("pk_live_", "pk_test_")):
        parts = pub.split("_", 2)
        if len(parts) == 3:
            b64 = parts[2]
            padded = b64 + "=" * (-len(b64) % 4)
            try:
                domain = base64.b64decode(padded).decode("utf-8").rstrip("$").strip()
                if domain and "." in domain:
                    return f"https://{domain}/.well-known/jwks.json"
            except Exception:
                pass
    return None


def get_jwks(force_refresh: bool = False) -> Dict[str, Any]:
    """Fetch and cache Clerk JWKS with a short TTL."""
    jwks_url = _derive_jwks_url()
    if not jwks_url:
        raise HTTPException(status_code=500, detail="CLERK_JWKS_URL is not configured")

    now = time.monotonic()
    if (
        not force_refresh
        and _JWKS_CACHE["keys"] is not None
        and _JWKS_CACHE["url"] == jwks_url
        and now < _JWKS_CACHE["expires_at"]
    ):
        return _JWKS_CACHE["keys"]

    try:
        response = requests.get(jwks_url, timeout=5)
        response.raise_for_status()
        payload = response.json()
        _JWKS_CACHE["keys"] = payload
        _JWKS_CACHE["url"] = jwks_url
        _JWKS_CACHE["expires_at"] = now + _JWKS_TTL_SECONDS
        return payload
    except Exception as exc:
        print(f"Error fetching JWKS: {exc}")
        raise HTTPException(status_code=500, detail="JWKS fetch failed")


async def verify_clerk_token(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> Dict[str, Any]:
    """Verify Clerk RS256 Bearer JWT using Clerk JWKS."""
    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=401, detail="Authentication required")

    token = credentials.credentials
    try:
        header = jwt.get_unverified_header(token)
        kid = header.get("kid")
        if not kid:
            raise HTTPException(status_code=401, detail="Invalid token header")

        jwks = get_jwks(force_refresh=False)
        jwk_data = next((k for k in jwks.get("keys", []) if k.get("kid") == kid), None)
        if not jwk_data:
            jwks = get_jwks(force_refresh=True)
            jwk_data = next((k for k in jwks.get("keys", []) if k.get("kid") == kid), None)

        if not jwk_data:
            raise HTTPException(status_code=401, detail="Invalid signing key")

        public_key = jwt.algorithms.RSAAlgorithm.from_jwk(jwk_data)
        decoded = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            leeway=10,
            options={"verify_aud": False},
        )

        if not decoded.get("sub"):
            raise HTTPException(status_code=401, detail="Invalid token subject")

        return decoded
    except HTTPException:
        raise
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=401, detail=f"Invalid token: {exc}")
    except Exception as exc:
        raise HTTPException(status_code=401, detail=f"Auth failed: {exc}")


async def get_user_id(token_data: Dict[str, Any] = Depends(verify_clerk_token)) -> str:
    """Extract verified user ID (Clerk `sub`) from Bearer token."""
    sub = token_data.get("sub")
    if not sub or not isinstance(sub, str):
        raise HTTPException(status_code=401, detail="Invalid user identity")
    return sub


def assert_owner(target_user_id: Optional[str], auth_user_id: str) -> str:
    """Verify the target user_id matches the authenticated user when supplied."""
    if target_user_id and target_user_id != auth_user_id:
        raise HTTPException(status_code=403, detail="Forbidden: cross-user access denied")
    return auth_user_id


def fetch_clerk_verified_emails(clerk_user_id: str) -> list[str]:
    """Retrieve verified email addresses from Clerk Backend API for a verified user ID."""
    secret_key = (os.getenv("CLERK_SECRET_KEY") or "").strip()
    if not secret_key:
        return []
    try:
        res = requests.get(
            f"https://api.clerk.com/v1/users/{clerk_user_id}",
            headers={"Authorization": f"Bearer {secret_key}"},
            timeout=5,
        )
        if res.status_code != 200:
            return []
        u = res.json() or {}
        emails: list[str] = []
        for entry in u.get("email_addresses") or []:
            addr = (entry.get("email_address") or "").strip().lower()
            ver = (entry.get("verification") or {}).get("status")
            if addr and ver == "verified":
                emails.append(addr)
        return emails
    except Exception:
        return []


def _configured_admin_emails() -> set[str]:
    raw = os.getenv("ADMIN_EMAILS") or os.getenv("ADMIN_EMAIL") or ""
    return {
        item.strip().lower()
        for item in raw.split(",")
        if item and item.strip()
    }


async def require_admin(token_data: Dict[str, Any] = Depends(verify_clerk_token)) -> str:
    """Verify the caller holds an admin role or verified configured admin email."""
    sub = token_data.get("sub")
    if not sub or not isinstance(sub, str):
        raise HTTPException(status_code=401, detail="Invalid token")

    try:
        client = get_supabase_admin()
        user_res = (
            client.table("users")
            .select("id,email,role")
            .eq("id", sub)
            .maybe_single()
            .execute()
        )
        db_user = user_res.data if user_res and hasattr(user_res, "data") else None
        if db_user and str(db_user.get("role") or "").strip().lower() == "admin":
            return sub
    except Exception as exc:
        print(f"Admin role DB check error: {exc}")

    admin_emails = _configured_admin_emails()
    if admin_emails:
        token_email = str(token_data.get("email") or "").strip().lower()
        if token_email and token_email in admin_emails:
            return sub
        verified_emails = fetch_clerk_verified_emails(sub)
        if any(e in admin_emails for e in verified_emails):
            return sub

    raise HTTPException(status_code=403, detail="Admin access required")
