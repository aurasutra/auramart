import axios from 'axios';

const SUPABASE_URL = (
  process.env.EXPO_PUBLIC_SUPABASE_URL ||
  process.env.NEXT_PUBLIC_SUPABASE_URL ||
  process.env.SUPABASE_URL ||
  ''
).replace(/\/+$/, '');
const SUPABASE_KEY =
  process.env.EXPO_PUBLIC_SUPABASE_ANON_KEY ||
  process.env.EXPO_PUBLIC_SUPABASE_KEY ||
  process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY ||
  process.env.SUPABASE_ANON_KEY ||
  '';

export const supabaseApi = axios.create({
  baseURL: SUPABASE_URL ? `${SUPABASE_URL}/rest/v1` : '',
  headers: {
    apikey: SUPABASE_KEY,
    Authorization: SUPABASE_KEY ? `Bearer ${SUPABASE_KEY}` : '',
    'Content-Type': 'application/json',
    Prefer: 'return=representation',
  },
  timeout: 12000,
});

export { SUPABASE_URL, SUPABASE_KEY };
