import { useEffect, useRef, useState } from 'react'

declare global {
  interface Window {
    google?: {
      accounts: {
        id: {
          initialize: (config: { client_id: string; callback: (response: { credential: string }) => void }) => void
          renderButton: (el: HTMLElement, options: Record<string, unknown>) => void
        }
      }
    }
  }
}

const CLIENT_ID = (import.meta.env.VITE_GOOGLE_CLIENT_ID as string | undefined)?.trim()
const SCRIPT = 'https://accounts.google.com/gsi/client'

export default function GoogleSignIn({ onCredential, busy, error }: { onCredential: (credential: string) => void; busy?: boolean; error?: string }) {
  const holder = useRef<HTMLDivElement>(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    if (!CLIENT_ID) return
    let cancelled = false
    const render = () => {
      if (cancelled || !holder.current || !window.google) return
      window.google.accounts.id.initialize({
        client_id: CLIENT_ID,
        callback: ({ credential }) => onCredential(credential),
      })
      window.google.accounts.id.renderButton(holder.current, { theme: 'outline', size: 'large', shape: 'pill', text: 'continue_with', width: 320 })
    }
    if (window.google) render()
    else {
      const script = document.createElement('script')
      script.src = SCRIPT
      script.async = true
      script.onload = render
      script.onerror = () => setFailed(true)
      document.head.appendChild(script)
    }
    return () => { cancelled = true }
  }, [onCredential])

  if (!CLIENT_ID) return null
  return (
    <div className="google-signin">
      <div ref={holder} className={busy ? 'google-busy' : undefined} />
      {busy && <p className="demo-note" role="status">Signing you in…</p>}
      {error && <p className="error-box" role="alert">{error}</p>}
      {failed && <p className="demo-note">Google sign-in could not load. Check your connection, or use your email and password.</p>}
    </div>
  )
}
