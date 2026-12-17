from __future__ import annotations
import os
from typing import Optional
from supabase import create_client, Client
from dotenv import load_dotenv

# Ensure env is loaded before accessing variables
load_dotenv()

# Module-level singleton — prevents Errno 16 "Device or resource busy"
# in Vercel serverless where creating multiple httpx clients causes socket conflicts
_supabase_client: Optional[Client] = None
_supabase_admin_client: Optional[Client] = None


def _resolve_supabase_creds(prefer_admin: bool = True) -> tuple[Optional[str], Optional[str]]:
    url = os.getenv("SUPABASE_URL") or os.getenv("NEXT_PUBLIC_SUPABASE_URL") or os.getenv("VITE_SUPABASE_URL")
    if prefer_admin:
        key = (
            os.getenv("SUPABASE_SERVICE_KEY")
            or os.getenv("SUPABASE_SERVICE_ROLE_KEY")
            or os.getenv("SUPABASE_ADMIN_KEY")
            or os.getenv("SUPABASE_KEY")
            or os.getenv("SUPABASE_ANON_KEY")
            or os.getenv("NEXT_PUBLIC_SUPABASE_ANON_KEY")
            or os.getenv("VITE_SUPABASE_KEY")
        )
    else:
        key = (
            os.getenv("SUPABASE_ANON_KEY")
            or os.getenv("NEXT_PUBLIC_SUPABASE_ANON_KEY")
            or os.getenv("SUPABASE_KEY")
            or os.getenv("VITE_SUPABASE_KEY")
            or os.getenv("SUPABASE_SERVICE_KEY")
            or os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        )
    return url, key


def get_supabase_client() -> Client:
    global _supabase_client
    if _supabase_client is None:
        url, key = _resolve_supabase_creds(prefer_admin=False)
        if not url or not key:
            print(f"CRITICAL ERROR: Supabase config missing. URL: {bool(url)}, Key: {bool(key)}")
        _supabase_client = create_client(url, key)
    return _supabase_client

def get_supabase_admin() -> Client:
    global _supabase_admin_client
    if _supabase_admin_client is None:
        url, key = _resolve_supabase_creds(prefer_admin=True)
        if not url or not key:
            print(f"CRITICAL ERROR: Supabase admin config missing. URL: {bool(url)}, Key: {bool(key)}")
        _supabase_admin_client = create_client(url, key)
    return _supabase_admin_client
