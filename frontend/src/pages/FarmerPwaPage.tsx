import { useCallback, useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'
import './FarmerPwaPage.css'
import { diagnoseLeaf } from '../api/diagnosisApi'
import {
  fetchMyAlerts,
  fetchMyDiagnoses,
  isSignedOutError,
  loginAccount,
  readSession,
  registerAccount,
  saveSession,
  setMyLocation,
  signInWithGoogle,
  watchMyAlerts,
} from '../api/accountApi'
import type { AccountSession, MyAlert } from '../api/accountApi'
import type { DiagnosisHistory, DiagnosisResult } from '../api/types'
import { VILLAGE_PRESETS, villageForCell } from '../api/villages'
import GoogleSignIn from '../components/farmer/GoogleSignIn'
import HeatMapOverlay from '../components/farmer/HeatMapOverlay'
import {
  MAX_UPLOAD_IMAGE_BYTES,
  validateImageFile,
  resizeImage,
} from '../utils/image'

type View = 'auth' | 'home' | 'capture' | 'result' | 'history' | 'notifications' | 'profile'

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>
}

interface HistoryEntry {
  id: string
  crop: string
  disease?: string
  confidence?: number
  advice: string[]
  retake: boolean
  stored: boolean
  createdAt: string
}

const SUPPORTED_CROPS = ['tomato', 'potato', 'paddy']
/** Google sign-in shows only when the project has a Google client ID configured. */
const googleEnabled = Boolean((import.meta.env.VITE_GOOGLE_CLIENT_ID as string | undefined)?.trim())

/** Per-account preferences kept in this browser. Sign-in itself is the server's session token, never these. */
const prefKey = (name: 'history' | 'consent' | 'crop' | 'seen-alerts', userId: string) => `krishinetra-${name}-${userId}`

function readJson<T>(key: string, fallback: T): T {
  try {
    const value = localStorage.getItem(key)
    return value ? JSON.parse(value) as T : fallback
  } catch {
    return fallback
  }
}

const diseaseText = (disease: string) => disease.replace('___', ' - ').replace(/_/g, ' ')

function App() {
  const { t } = useTranslation()
  const [session, setSession] = useState<AccountSession | null>(() => readSession())
  const [view, setView] = useState<View>(() => readSession() ? 'home' : 'auth')
  const [authMode, setAuthMode] = useState<'login' | 'register'>('login')
  const [authName, setAuthName] = useState('')
  const [authEmail, setAuthEmail] = useState('')
  const [authPassword, setAuthPassword] = useState('')
  const [authError, setAuthError] = useState('')
  const [signingIn, setSigningIn] = useState(false)
  const [crop, setCrop] = useState(() => {
    const current = readSession()
    const saved = current ? localStorage.getItem(prefKey('crop', current.user.id)) : null
    return saved && SUPPORTED_CROPS.includes(saved) ? saved : 'tomato'
  })
  const [consent, setConsent] = useState(() => {
    const current = readSession()
    return current ? localStorage.getItem(prefKey('consent', current.user.id)) === 'true' : false
  })
  const [farmCell, setFarmCell] = useState<string | null>(null)
  const [locating, setLocating] = useState(false)
  const [locationMessage, setLocationMessage] = useState('')
  const [photo, setPhoto] = useState<File | null>(null)
  const [previewUrl, setPreviewUrl] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<DiagnosisResult | null>(null)
  const [history, setHistory] = useState<HistoryEntry[]>(() => {
    const current = readSession()
    return current ? readJson<HistoryEntry[]>(prefKey('history', current.user.id), []) : []
  })
  const [serverHistory, setServerHistory] = useState<DiagnosisHistory[]>([])
  const [serverHistoryError, setServerHistoryError] = useState('')
  const [alerts, setAlerts] = useState<MyAlert[]>([])
  const [seenAlerts, setSeenAlerts] = useState<number[]>(() => {
    const current = readSession()
    return current ? readJson<number[]>(prefKey('seen-alerts', current.user.id), []) : []
  })
  const [alertToast, setAlertToast] = useState<MyAlert | null>(null)
  const [installPrompt, setInstallPrompt] = useState<BeforeInstallPromptEvent | null>(null)
  const [updateAvailable, setUpdateAvailable] = useState(false)
  const [online, setOnline] = useState(navigator.onLine)
  const fileInputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    const handleInstallPrompt = (event: Event) => {
      event.preventDefault()
      setInstallPrompt(event as BeforeInstallPromptEvent)
    }
    const handleOnline = () => setOnline(true)
    const handleOffline = () => setOnline(false)
    window.addEventListener('beforeinstallprompt', handleInstallPrompt)
    window.addEventListener('online', handleOnline)
    window.addEventListener('offline', handleOffline)
    if ('serviceWorker' in navigator) {
      navigator.serviceWorker.ready.then((registration) => {
        registration.addEventListener('updatefound', () => setUpdateAvailable(true))
      })
    }
    return () => {
      window.removeEventListener('beforeinstallprompt', handleInstallPrompt)
      window.removeEventListener('online', handleOnline)
      window.removeEventListener('offline', handleOffline)
    }
  }, [])

  useEffect(() => () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl)
  }, [previewUrl])

  /** Clears everything that belongs to the signed-in farmer. */
  const signOut = useCallback((message = '') => {
    saveSession(null)
    setSession(null)
    setHistory([])
    setServerHistory([])
    setAlerts([])
    setSeenAlerts([])
    setFarmCell(null)
    setAlertToast(null)
    setConsent(false)
    setLocationMessage('')
    setAuthError(message)
    setView('auth')
  }, [])

  const handleSessionError = useCallback((caught: unknown) => {
    if (isSignedOutError(caught)) signOut(t('auth.expired'))
  }, [signOut, t])

  // Shared results, the saved farm location and current warnings all come from the account on the server.
  useEffect(() => {
    if (!session) return
    let active = true
    fetchMyDiagnoses(session.token)
      .then((rows) => { if (active) { setServerHistory(rows); setServerHistoryError('') } })
      .catch((caught: unknown) => {
        if (!active) return
        handleSessionError(caught)
        setServerHistoryError(caught instanceof Error ? caught.message : t('history.serverError'))
      })
    fetchMyAlerts(session.token)
      .then((data) => { if (active) { setAlerts(data.alerts); setFarmCell(data.cell) } })
      .catch((caught: unknown) => { if (active) handleSessionError(caught) })
    // The server pushes a warning the moment an officer confirms an outbreak near this farm.
    const stop = watchMyAlerts(session.token, (alert) => {
      setAlerts((current) => current.some((item) => item.cluster_id === alert.cluster_id) ? current : [alert, ...current])
      setAlertToast(alert)
    })
    return () => { active = false; stop() }
  }, [session, handleSessionError, t])

  const unreadAlerts = alerts.filter((alert) => !seenAlerts.includes(alert.cluster_id)).length

  /** Switches screens. Opening or leaving the alerts screen marks its warnings as read. */
  const go = (next: View) => {
    if ((next === 'notifications' || view === 'notifications') && session) {
      const ids = alerts.map((alert) => alert.cluster_id)
      setSeenAlerts(ids)
      localStorage.setItem(prefKey('seen-alerts', session.user.id), JSON.stringify(ids))
    }
    setView(next)
  }

  const changeConsent = (nextConsent: boolean) => {
    setConsent(nextConsent)
    if (session) localStorage.setItem(prefKey('consent', session.user.id), String(nextConsent))
    setLocationMessage(nextConsent ? (farmCell ? '' : t('privacy.locationPrompt')) : t('privacy.locationDisabled'))
  }

  const chooseCrop = (nextCrop: string) => {
    setCrop(nextCrop)
    if (session) localStorage.setItem(prefKey('crop', session.user.id), nextCrop)
  }

  /** Saves the farm's rough location on the account; the server keeps only the ~1 km grid cell. */
  const placeFarm = async (lat: number, lon: number) => {
    if (!session) return
    setLocating(true)
    setLocationMessage('')
    try {
      const placed = await setMyLocation(session.token, lat, lon)
      setFarmCell(placed.cell)
      setLocationMessage(t('privacy.locationReady'))
      const data = await fetchMyAlerts(session.token)
      setAlerts(data.alerts)
    } catch (caught) {
      handleSessionError(caught)
      setLocationMessage(caught instanceof Error ? caught.message : t('privacy.locationFailed'))
    } finally {
      setLocating(false)
    }
  }

  const chooseVillage = (id: string) => {
    const village = VILLAGE_PRESETS.find((item) => item.id === id)
    if (village) void placeFarm(village.lat, village.lon)
  }

  const requestLocation = () => {
    setLocationMessage('')
    if (!navigator.geolocation) {
      setLocationMessage(t('privacy.locationUnsupported'))
      return
    }
    setLocating(true)
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => { void placeFarm(coords.latitude, coords.longitude) },
      () => {
        setLocating(false)
        setLocationMessage(t('privacy.locationDenied'))
      },
      { enableHighAccuracy: false, timeout: 15000 },
    )
  }

  const handleFile = async (file?: File) => {
    setError('')
    if (!file) return
    const validation = validateImageFile(file)
    if (validation === 'type') {
      setError(t('capture.errors.type'))
      return
    }
    if (validation === 'size') {
      setError(t('capture.errors.size'))
      return
    }
    try {
      setLoading(true)
      const resized = await resizeImage(file, { maxDimension: 1600, quality: 0.82 })
      if (resized.size > MAX_UPLOAD_IMAGE_BYTES) {
        setError(t('capture.errors.compressedSize'))
        return
      }
      const resizedFile = new File([resized], 'leaf.jpg', { type: 'image/jpeg' })
      setPhoto(resizedFile)
      setPreviewUrl(URL.createObjectURL(resizedFile))
    } catch {
      setError(t('capture.errors.processing'))
    } finally {
      setLoading(false)
    }
  }

  const submitDiagnosis = async () => {
    if (!photo || loading || !session) return
    if (!online) {
      setError(t('offline.diagnosis'))
      return
    }
    if (consent && !farmCell) {
      setError(t('privacy.locationRequired'))
      return
    }
    setLoading(true)
    setError('')
    try {
      // The server takes the farm location from the account, so no coordinates are sent from here.
      const response = await diagnoseLeaf({ image: photo, token: session.token, crop, consent })
      setResult(response)
      const entry: HistoryEntry = {
        id: typeof crypto.randomUUID === 'function'
          ? crypto.randomUUID()
          : `${Date.now()}-${Math.random().toString(36).slice(2)}`,
        crop,
        disease: response.disease_name || response.disease || undefined,
        confidence: response.confidence,
        advice: response.advice,
        retake: response.retake,
        stored: response.stored,
        createdAt: new Date().toISOString(),
      }
      const nextHistory = [entry, ...history].slice(0, 50)
      setHistory(nextHistory)
      localStorage.setItem(prefKey('history', session.user.id), JSON.stringify(nextHistory))
      if (response.stored) {
        try {
          setServerHistory(await fetchMyDiagnoses(session.token))
          setServerHistoryError('')
        } catch (caught) {
          setServerHistoryError(caught instanceof Error ? caught.message : t('history.serverError'))
        }
      }
      setView('result')
    } catch (caught) {
      handleSessionError(caught)
      setError(caught instanceof Error ? caught.message : t('errors.network'))
    } finally {
      setLoading(false)
    }
  }

  const install = async () => {
    if (!installPrompt) return
    await installPrompt.prompt()
    await installPrompt.userChoice
    setInstallPrompt(null)
  }

  const resetCapture = () => {
    setView('capture')
    setPhoto(null)
    setPreviewUrl('')
    setResult(null)
    setError('')
  }

  const completeSignIn = (next: AccountSession) => {
    const id = next.user.id
    const savedCrop = localStorage.getItem(prefKey('crop', id))
    saveSession(next)
    setSession(next)
    setHistory(readJson<HistoryEntry[]>(prefKey('history', id), []))
    setSeenAlerts(readJson<number[]>(prefKey('seen-alerts', id), []))
    setConsent(localStorage.getItem(prefKey('consent', id)) === 'true')
    setCrop(savedCrop && SUPPORTED_CROPS.includes(savedCrop) ? savedCrop : 'tomato')
    setAlerts([])
    setFarmCell(null)
    setAuthPassword('')
    setView('home')
  }

  const signInWith = async (action: () => Promise<AccountSession>) => {
    setAuthError('')
    setSigningIn(true)
    try {
      completeSignIn(await action())
    } catch (caught) {
      setAuthError(caught instanceof Error ? caught.message : t('auth.failed'))
    } finally {
      setSigningIn(false)
    }
  }

  const handleGoogle = useCallback((credential: string) => {
    void signInWith(() => signInWithGoogle(credential))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  if (view === 'auth' || !session) {
    return (
      <div className="farmer-pwa app-shell auth-shell">
        <main className="auth-main">
          <div className="auth-brand"><span className="brand-mark">K</span><h1>KrishiNetra</h1></div>
          <div className="auth-card">
            <div className="segmented" aria-label={t('auth.mode')}>
              <button className={authMode === 'login' ? 'active' : ''} onClick={() => { setAuthMode('login'); setAuthError('') }}>{t('auth.login')}</button>
              <button className={authMode === 'register' ? 'active' : ''} onClick={() => { setAuthMode('register'); setAuthError('') }}>{t('auth.register')}</button>
            </div>
            <form onSubmit={(event) => {
              event.preventDefault()
              void signInWith(() => authMode === 'login'
                ? loginAccount(authEmail, authPassword)
                : registerAccount(authName, authEmail, authPassword))
            }}>
              <h2>{authMode === 'login' ? t('auth.loginTitle') : t('auth.registerTitle')}</h2>
              <p>{t('auth.accountNote')}</p>
              {authMode === 'register' && (
                <label><span>{t('profile.name')}</span><input value={authName} onChange={(event) => setAuthName(event.target.value)} required autoComplete="name" /></label>
              )}
              <label><span>{t('auth.email')}</span><input type="email" value={authEmail} onChange={(event) => setAuthEmail(event.target.value)} required autoComplete="email" /></label>
              <label><span>{t('auth.password')}</span><input type="password" value={authPassword} onChange={(event) => setAuthPassword(event.target.value)} required minLength={authMode === 'register' ? 8 : undefined} autoComplete={authMode === 'login' ? 'current-password' : 'new-password'} /></label>
              {authMode === 'register' && <p className="demo-note">{t('auth.passwordHint')}</p>}
              {authError && <div className="error-box" role="alert">{authError}</div>}
              <button className="primary-button" type="submit" disabled={signingIn}>{signingIn ? t('auth.wait') : authMode === 'login' ? t('auth.login') : t('auth.create')}</button>
            </form>
            {googleEnabled && <p className="auth-or">{t('auth.or')}</p>}
            <GoogleSignIn onCredential={handleGoogle} busy={signingIn} />
            <div className="auth-links">
              <Link to="/" className="officer-link">← {t('nav.home')}</Link>
              <Link to="/officer" className="officer-link">{t('nav.officerLogin')}</Link>
            </div>
          </div>
        </main>
      </div>
    )
  }

  const name = session.user.name
  const village = villageForCell(farmCell)

  /** Where the farm is: a test village or the phone's GPS. The server keeps only the ~1 km cell. */
  const farmPicker = (
    <div className="location-controls">
      <label>
        <span>{t('privacy.village')}</span>
        <select value={village?.id ?? (farmCell ? 'gps' : '')} disabled={locating} onChange={(event) => chooseVillage(event.target.value)}>
          {!farmCell && <option value="" disabled>{t('privacy.villageNone')}</option>}
          {farmCell && !village && <option value="gps" disabled>{t('privacy.gpsCell')}</option>}
          {VILLAGE_PRESETS.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
      </label>
      <button className="secondary-button" type="button" onClick={requestLocation} disabled={locating}>{t('privacy.useLocation')}</button>
      <p role="status">{locating ? t('privacy.saving') : locationMessage || (farmCell ? t('privacy.locationReady') : t('privacy.locationPrompt'))}</p>
      <p className="demo-note">{t('privacy.villageDemo')}</p>
    </div>
  )

  return (
    <div className="farmer-pwa app-shell">
      <header className="topbar">
        <button className="brand" onClick={() => go('home')} aria-label={t('nav.home')}>
          <span className="brand-mark" aria-hidden="true">K</span><span>KrishiNetra</span>
        </button>
        <span className={online ? 'network online' : 'network offline'}>{online ? t('offline.online') : t('offline.offline')}</span>
        <div className="topbar-links">
          <Link to="/" className="officer-link">{t('nav.homeLabel')}</Link>
          <Link to="/officer" className="officer-link">{t('nav.officerLogin')}</Link>
        </div>
      </header>
      {!online && <div className="offline-banner" role="status">{t('offline.banner')}</div>}
      {updateAvailable && <div className="update-banner" role="status"><span>{t('pwa.update')}</span><button onClick={() => window.location.reload()}>{t('pwa.refresh')}</button></div>}
      <main>
        {view === 'home' && (
          <section className="home-view">
            <div className="welcome-row"><div><p className="eyebrow">{t('home.eyebrow')}</p><h1>{t('home.welcome', { name })}</h1></div><button className="avatar" onClick={() => go('profile')} aria-label={t('profile.title')}>{name.slice(0, 1).toUpperCase() || 'F'}</button></div>
            <div className="hero-card">
              <p className="eyebrow">{t('home.title')}</p>
              <h2>{t('home.description')}</h2>
              <button className="primary-button light" onClick={() => go('capture')}>{t('home.scan')}</button>
            </div>
            <div className="dashboard-grid">
              <button className="dashboard-card" onClick={() => go('capture')}><span aria-hidden="true">+</span><strong>{t('dashboard.scan')}</strong></button>
              <button className="dashboard-card" onClick={() => go('history')}><span>{history.length}</span><strong>{t('dashboard.history')}</strong></button>
              <button className="dashboard-card" onClick={() => go('notifications')}><span>{unreadAlerts}</span><strong>{t('dashboard.alerts')}</strong></button>
            </div>
            <div className="privacy-card">
              <h2>{t('privacy.title')}</h2><p>{t('privacy.description')}</p>
              {farmPicker}
              <label className="toggle-row"><input type="checkbox" checked={consent} onChange={(event) => changeConsent(event.target.checked)} /><span>{t('privacy.consent')}</span></label>
            </div>
            {installPrompt && <button className="install-button" onClick={install}>{t('pwa.install')}</button>}
            {!installPrompt && <p className="install-help">{t('pwa.installHelp')}</p>}
          </section>
        )}

        {view === 'capture' && (
          <section className="capture-view" aria-labelledby="capture-title">
            <h1 id="capture-title">{t('capture.title')}</h1><p>{t('capture.instructions')}</p>
            <label className="crop-field"><span>{t('capture.crop')}</span><select value={crop} onChange={(event) => chooseCrop(event.target.value)}>
              {SUPPORTED_CROPS.map((item) => <option key={item} value={item}>{t(`capture.crops.${item}`)}</option>)}
            </select></label>
            <input ref={fileInputRef} className="visually-hidden" type="file" accept="image/jpeg,image/png,image/webp" capture="environment" tabIndex={-1} onChange={(event) => {
              const file = event.target.files?.[0]
              event.target.value = ''
              void handleFile(file)
            }} />
            {!previewUrl ? (
              <button className="photo-button" onClick={() => fileInputRef.current?.click()}><span aria-hidden="true">+</span><strong>{t('capture.choose')}</strong><small>{t('capture.cameraHint')}</small></button>
            ) : (
              <div className="preview-card"><img src={previewUrl} alt={t('capture.previewAlt')} /><div className="preview-actions"><button className="secondary-button" onClick={() => fileInputRef.current?.click()}>{t('capture.replace')}</button><button className="text-button" onClick={() => { setPhoto(null); setPreviewUrl('') }}>{t('capture.remove')}</button></div></div>
            )}
            <p className="demo-note">{consent ? (farmCell ? t('capture.sharingOn') : t('privacy.locationRequired')) : t('capture.sharingOff')}</p>
            {error && <div className="error-box" role="alert">{error}</div>}
            {loading && <p className="status" role="status">{photo ? t('capture.analyzing') : t('capture.processing')}</p>}
            <button className="primary-button" disabled={!photo || loading || !online} onClick={() => void submitDiagnosis()}>{loading ? t('capture.analyzing') : error ? t('capture.retry') : t('capture.submit')}</button>
          </section>
        )}

        {view === 'result' && result && (
          <section className="result-view" aria-labelledby="result-title">
            {result.retake ? <div className="retake-card" role="status"><h1 id="result-title">{t('result.retakeTitle')}</h1><p>{result.message || t('result.retakeDescription')}</p><button className="primary-button" onClick={resetCapture}>{t('result.retake')}</button></div> : <>
              <h1 id="result-title">{t('result.title')}</h1>
              {(result.disease_name || result.disease) && <div className="diagnosis-card"><p className="eyebrow">{t('result.disease')}</p><h2>{result.disease_name || result.disease}</h2></div>}
              {typeof result.confidence === 'number' && <p className="confidence"><strong>{t('result.confidence')}: {(result.confidence * 100).toFixed(1)}%</strong><span>{t('result.confidenceNote')}</span></p>}
              {result.severity_pct !== null && <p><strong>{t('result.severity')}:</strong> {Math.round(result.severity_pct)}%</p>}
              {result.heatmap_b64 && previewUrl && <HeatMapOverlay photoUrl={previewUrl} heatmapB64={result.heatmap_b64} alt={t('result.heatmapAlt')} />}
              {result.advice.length > 0 && <div className="advice-card"><h2>{t('result.advice')}</h2><ul>{result.advice.map((item, index) => <li key={`${index}-${item}`}>{item}</li>)}</ul></div>}
              <p className="advisory">{result.disclaimer || t('result.advisory')}</p>
              <p className="status">{result.stored ? t('result.shared') : t('result.notShared')}</p>
              <div className="result-actions"><button className="primary-button" onClick={resetCapture}>{t('result.scanAnother')}</button><button className="secondary-button" onClick={() => go('history')}>{t('dashboard.history')}</button></div>
            </>}
          </section>
        )}

        {view === 'history' && (
          <section>
            <h1>{t('history.title')}</h1>
            <h2>{t('history.localTitle')}</h2>
            <p className="demo-note">{t('history.localNote')}</p>
            {history.length === 0 ? <div className="empty-card"><p>{t('history.empty')}</p><button className="primary-button" onClick={resetCapture}>{t('history.start')}</button></div> : <div className="history-list">{history.map((entry) => <article className="history-card" key={entry.id}><div><small>{new Date(entry.createdAt).toLocaleString()}</small><h2>{entry.retake ? t('history.uncertain') : entry.disease || t('history.uncertain')}</h2><p>{t('history.crop')}: {entry.crop}</p></div>{typeof entry.confidence === 'number' && !entry.retake && <strong>{Math.round(entry.confidence * 100)}%</strong>}</article>)}</div>}
            <h2>{t('history.serverTitle')}</h2>
            <p className="demo-note">{t('history.serverNote')}</p>
            {serverHistoryError && <p className="error-box" role="alert">{t('history.serverError')}: {serverHistoryError}</p>}
            {serverHistory.length === 0 ? <p>{t('history.serverEmpty')}</p> : <div className="history-list">{serverHistory.map((entry) => <article className="history-card" key={entry.id}><div><small>{new Date(entry.created_at).toLocaleString()}</small><h2>{diseaseText(entry.disease)}</h2><p>{t('history.crop')}: {entry.crop}</p></div><strong>{Math.round(entry.confidence * 100)}%</strong></article>)}</div>}
          </section>
        )}

        {view === 'notifications' && (
          <section>
            <h1>{t('notifications.title')}</h1>
            <p className="demo-note">{t('notifications.liveNote')}</p>
            {!farmCell && (
              <div className="privacy-card">
                <h2>{t('notifications.setLocation')}</h2>
                {farmPicker}
              </div>
            )}
            {alerts.length === 0 ? (
              <div className="empty-card"><p>{farmCell ? t('notifications.none') : t('notifications.noneYet')}</p></div>
            ) : (
              <div className="notification-list">
                {alerts.map((alert) => (
                  <article className="notification-card" key={alert.cluster_id}>
                    <span aria-hidden="true">!</span>
                    <div>
                      <h2>{diseaseText(alert.disease)}</h2>
                      <p>{alert.message}</p>
                      <small>{t('notifications.distance', { km: alert.distance_km })}{alert.confirmed_at ? ` · ${new Date(alert.confirmed_at).toLocaleString()}` : ''}</small>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>
        )}

        {view === 'profile' && (
          <section>
            <h1>{t('profile.title')}</h1>
            <div className="profile-card">
              <div className="account-row">
                {session.user.picture
                  ? <img className="avatar" src={session.user.picture} alt="" referrerPolicy="no-referrer" />
                  : <span className="avatar">{name.slice(0, 1).toUpperCase() || 'F'}</span>}
                <div><strong>{name}</strong><p>{session.user.email}</p></div>
              </div>
              <label><span>{t('profile.crop')}</span><select value={crop} onChange={(event) => chooseCrop(event.target.value)}>
                {SUPPORTED_CROPS.map((item) => <option key={item} value={item}>{t(`capture.crops.${item}`)}</option>)}
              </select></label>
              <div className="device-card">
                <h2>{t('privacy.title')}</h2>
                {farmPicker}
                <label className="toggle-row"><input type="checkbox" checked={consent} onChange={(event) => changeConsent(event.target.checked)} /><span>{t('privacy.consent')}</span></label>
              </div>
              <button type="button" className="text-button logout" onClick={() => signOut()}>{t('profile.logout')}</button>
            </div>
          </section>
        )}
      </main>

      {alertToast && (
        <div className="live-toast" role="alert">
          <strong>{t('notifications.toastTitle')}</strong>
          <span>{diseaseText(alertToast.disease)} · {t('notifications.distance', { km: alertToast.distance_km })}</span>
          <div><button className="primary-button" onClick={() => { setAlertToast(null); go('notifications') }}>{t('notifications.view')}</button><button className="text-button" onClick={() => setAlertToast(null)}>{t('notifications.dismiss')}</button></div>
        </div>
      )}

      <nav className="bottom-nav" aria-label={t('nav.main')}>
        <button className={view === 'home' ? 'active' : ''} onClick={() => go('home')}><span>⌂</span>{t('nav.homeLabel')}</button>
        <button className={view === 'capture' || view === 'result' ? 'active' : ''} onClick={() => go('capture')}><span>+</span>{t('nav.scan')}</button>
        <button className={view === 'history' ? 'active' : ''} onClick={() => go('history')}><span>↶</span>{t('nav.history')}</button>
        <button className={view === 'notifications' ? 'active' : ''} onClick={() => go('notifications')}><span className={unreadAlerts > 0 ? 'has-unread' : undefined}>!</span>{t('nav.alerts')}</button>
        <button className={view === 'profile' ? 'active' : ''} onClick={() => go('profile')}><span>●</span>{t('nav.profile')}</button>
      </nav>
    </div>
  )
}

export default App
