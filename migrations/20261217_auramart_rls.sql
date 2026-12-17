-- ============================================================================
-- AURAMART INDEPENDENT SUPABASE — LEAST-PRIVILEGE & RLS HARDENING MIGRATION
-- Target: AuraMart Supabase Project (vokrukesufnllcmyqirj.supabase.co)
-- Generated: 2026-12-17 | Phase 2 Remediation (PROPOSED — DO NOT AUTO-RUN ON PROD)
--
-- IMPORTANT FRONTEND REALTIME PREREQUISITE:
--   Live read-only PostgREST probe showed HTTP 200 on ALL 11 AuraMart tables
--   (products, categories, users, addresses, carts, cart_items, orders,
--   order_items, payments, reviews, wishlists) using only VITE_SUPABASE_ANON_KEY.
--   Because Ecommerce-app/backend now verifies Clerk JWTs and queries private
--   tables via `get_supabase_admin()` (SUPABASE_SERVICE_KEY), backend routes
--   will NOT break when `anon` access to private tables is revoked.
--   HOWEVER, Ecommerce-app/frontend/src/pages/Orders.tsx subscribes directly
--   to Supabase Realtime (`postgres_changes` on `public.orders`) with the anon
--   client. Migrate Orders.tsx realtime updates to Clerk->Supabase JWT auth OR
--   backend SSE / explicit refresh BEFORE deploying this migration, or live
--   Realtime order-status push on web will stop receiving anonymous updates.
-- ============================================================================

BEGIN;

-- Revoke broad default DML from anon/authenticated on private tables
REVOKE ALL ON TABLE
  public.users,
  public.addresses,
  public.carts,
  public.cart_items,
  public.orders,
  public.order_items,
  public.payments,
  public.wishlists,
  public.reviews
FROM anon, authenticated, PUBLIC;

-- Allow read-only catalog browsing if direct PostgREST reads on catalog remain used
REVOKE INSERT, UPDATE, DELETE, TRUNCATE, TRIGGER, REFERENCES ON TABLE
  public.products,
  public.categories
FROM anon, authenticated, PUBLIC;
GRANT SELECT ON TABLE public.products, public.categories TO anon, authenticated;

-- Enable RLS across all 11 tables
ALTER TABLE public.products ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.categories ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.addresses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.carts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.cart_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.order_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.payments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.wishlists ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.reviews ENABLE ROW LEVEL SECURITY;

-- Public read-only catalog policies
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_policies WHERE schemaname='public' AND tablename='products' AND policyname='products_public_read') THEN
    CREATE POLICY products_public_read ON public.products FOR SELECT TO anon, authenticated USING (true);
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_policies WHERE schemaname='public' AND tablename='categories' AND policyname='categories_public_read') THEN
    CREATE POLICY categories_public_read ON public.categories FOR SELECT TO anon, authenticated USING (true);
  END IF;
END
$$;

-- Lock down future default privileges in public schema
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public
  REVOKE ALL ON TABLES FROM anon, authenticated, PUBLIC;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public
  REVOKE ALL ON SEQUENCES FROM anon, authenticated, PUBLIC;

COMMIT;
