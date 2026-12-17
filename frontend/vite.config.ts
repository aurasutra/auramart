import { defineConfig, loadEnv } from 'vite'
import react, { reactCompilerPreset } from '@vitejs/plugin-react'
import babel from '@rolldown/plugin-babel'

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const pick = (viteKey: string, plainKey: string) =>
    env[viteKey] || env[plainKey] || process.env[viteKey] || process.env[plainKey] || ''

  return {
    envPrefix: ['VITE_', 'NEXT_PUBLIC_'],
    define: {
      'import.meta.env.VITE_API_URL': JSON.stringify(pick('VITE_API_URL', 'API_URL')),
      'import.meta.env.VITE_CLERK_PUBLISHABLE_KEY': JSON.stringify(
        pick('VITE_CLERK_PUBLISHABLE_KEY', 'CLERK_PUBLISHABLE_KEY')
      ),
      'import.meta.env.VITE_RAZORPAY_KEY_ID': JSON.stringify(
        pick('VITE_RAZORPAY_KEY_ID', 'RAZORPAY_KEY_ID')
      ),
      'import.meta.env.VITE_SUPABASE_URL': JSON.stringify(
        pick('VITE_SUPABASE_URL', 'SUPABASE_URL')
      ),
    },
    plugins: [
      react(),
      babel({ presets: [reactCompilerPreset()] })
    ],
  }
})
