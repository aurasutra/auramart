import { createClient, type SupabaseClient } from "@supabase/supabase-js";

function isServiceRoleKey(token: string | undefined): boolean {
  if (!token) return false;
  try {
    const parts = token.split(".");
    if (parts.length !== 3) return false;
    const payload = JSON.parse(atob(parts[1].replace(/-/g, "+").replace(/_/g, "/")));
    return payload?.role === "service_role";
  } catch {
    return false;
  }
}

const SUPABASE_URL = import.meta.env.VITE_SUPABASE_URL || import.meta.env.NEXT_PUBLIC_SUPABASE_URL;
const RAW_KEY =
  import.meta.env.VITE_SUPABASE_ANON_KEY ||
  import.meta.env.NEXT_PUBLIC_SUPABASE_ANON_KEY ||
  import.meta.env.VITE_SUPABASE_KEY;

if (isServiceRoleKey(RAW_KEY)) {
  throw new Error(
    "SECURITY: A Supabase service_role key must NEVER be exposed in VITE_* frontend env vars. Use VITE_SUPABASE_ANON_KEY instead."
  );
}

export const supabase: SupabaseClient | null =
  SUPABASE_URL && RAW_KEY ? createClient(SUPABASE_URL, RAW_KEY) : null;
