import { API_BASE } from './base'
import type { DiagnosisHistory } from './types'

export interface AccountUser { id: string; name: string; email: string; picture?: string | null; device_id?: string | null }
export interface AccountSession { token: string; user: AccountUser }

const KEY = 'krishinetra-session'

/** The session lives in sessionStorage, so every browser tab can be a different signed-in farmer. */
export function readSession(): AccountSession | null {
  try {
    const raw = sessionStorage.getItem(KEY)
    return raw ? JSON.parse(raw) as AccountSession : null
  } catch {
    return null
  }
}

export function saveSession(session: AccountSession | null) {
  if (session) sessionStorage.setItem(KEY, JSON.stringify(session))
  else sessionStorage.removeItem(KEY)
}

export async function signInWithGoogle(credential: string): Promise<AccountSession> {
  let response: Response
  try {
    response = await fetch(`${API_BASE}/auth/google`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ credential }),
    })
  } catch {
    throw new Error('Could not reach the server. Check your connection and try again.')
  }
  const payload = await response.json().catch(() => null) as { detail?: unknown; access_token?: string; user?: AccountUser } | null
  if (!response.ok || !payload?.access_token || !payload.user) {
    throw new Error(typeof payload?.detail === 'string' ? payload.detail : 'Google sign-in failed. Try again.')
  }
  return { token: payload.access_token, user: payload.user }
}

/** An API error that keeps the HTTP status, so a 401 can sign the farmer out. */
export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message)
  }
}

/** True when the server no longer accepts this session (expired token or deleted account). */
export const isSignedOutError = (caught: unknown) => caught instanceof ApiError && caught.status === 401

async function call<T>(path: string, init: RequestInit = {}, token?: string): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    })
  } catch {
    throw new Error('Could not reach the server. Check your connection and try again.')
  }
  const payload = await response.json().catch(() => null) as { detail?: unknown } | null
  if (!response.ok) {
    const detail = payload?.detail
    throw new ApiError(typeof detail === 'string' ? detail : Array.isArray(detail) ? 'Please check the details you entered.' : 'Something went wrong. Try again.', response.status)
  }
  return payload as T
}

type SessionPayload = { access_token: string; user: AccountUser }
const toSession = (p: SessionPayload): AccountSession => ({ token: p.access_token, user: p.user })

export const registerAccount = async (name: string, email: string, password: string) =>
  toSession(await call<SessionPayload>('/auth/register', { method: 'POST', body: JSON.stringify({ name, email, password }) }))

export const loginAccount = async (email: string, password: string) =>
  toSession(await call<SessionPayload>('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }))

export interface MyAlert {
  cluster_id: number
  disease: string
  crop?: string | null
  distance_km: number
  n_farmers?: number | null
  message: string
  confirmed_at?: string | null
  simulated?: boolean
}

export const setMyLocation = (token: string, lat: number, lon: number) =>
  call<{ cell: string }>('/me/location', { method: 'PUT', body: JSON.stringify({ lat, lon }) }, token)

/** Results this farmer chose to share; the server stores only those. */
export const fetchMyDiagnoses = (token: string) => call<DiagnosisHistory[]>('/me/diagnoses', {}, token)

export const fetchMyAlerts = async (token: string) =>
  (await call<{ cell: string | null; alerts: MyAlert[] }>('/me/alerts', {}, token))

/** Live warnings: the server pushes an event the moment an officer confirms an outbreak near this farmer. */
export function watchMyAlerts(token: string, onAlert: (alert: MyAlert) => void): () => void {
  const source = new EventSource(`${API_BASE}/me/alerts/stream?token=${encodeURIComponent(token)}`)
  source.addEventListener('alert', (event) => {
    try { onAlert(JSON.parse((event as MessageEvent).data) as MyAlert) } catch { /* ignore a bad event */ }
  })
  return () => source.close()
}

/** Officer side: fires whenever a cluster is created, grows or is decided. */
export function watchClusters(token: string, onChange: () => void): () => void {
  const source = new EventSource(`${API_BASE}/clusters/stream?token=${encodeURIComponent(token)}`)
  source.addEventListener('clusters', onChange)
  return () => source.close()
}
