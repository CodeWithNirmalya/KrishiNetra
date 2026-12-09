import { useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'
import './FarmerPwaPage.css'
import { fetchDiagnosisHistory, registerDevice } from '../api/client'
import { diagnoseLeaf } from '../api/diagnosisApi'
import type { DiagnosisHistory, DiagnosisResult } from '../api/types'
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

interface FarmerProfile {
  name: string
  village: string
  crop: string
  deviceRegistered: boolean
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

const VILLAGES = [
  { id: 'village-a', nameKey: 'privacy.villages.a' },
  { id: 'village-b', nameKey: 'privacy.villages.b' },
  { id: 'village-c', nameKey: 'privacy.villages.c' },
]
const SUPPORTED_CROPS = ['tomato', 'potato', 'paddy']
const DEVICE_KEY = 'krishinetra_w2_device_id'

function readJson<T>(key: string, fallback: T): T {
  try {
    const value = localStorage.getItem(key)
    return value ? JSON.parse(value) as T : fallback
  } catch {
    return fallback
  }
}

function App() {
  const { t } = useTranslation()
  const [view, setView] = useState<View>(() => localStorage.getItem('krishinetra-profile') ? 'home' : 'auth')
  const [authMode, setAuthMode] = useState<'login' | 'register'>('login')
  const [authName, setAuthName] = useState('')
  const [profile, setProfile] = useState<FarmerProfile>(() => readJson<FarmerProfile>('krishinetra-profile', {
    name: '', village: 'Demo Village A', crop: 'tomato', deviceRegistered: false,
  }))
  const [crop, setCrop] = useState(SUPPORTED_CROPS.includes(profile.crop) ? profile.crop : 'tomato')
  const [consent, setConsent] = useState(() => localStorage.getItem('krishinetra-location-consent') === 'true')
  const [selectedVillage, setSelectedVillage] = useState(() => localStorage.getItem('krishinetra-village') || VILLAGES[0].id)
  const [deviceId, setDeviceId] = useState<string | null>(() => localStorage.getItem(DEVICE_KEY))
  const [coordinates, setCoordinates] = useState<{ lat: number; lon: number } | null>(null)
  const [locationMessage, setLocationMessage] = useState('')
  const [photo, setPhoto] = useState<File | null>(null)
  const [previewUrl, setPreviewUrl] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<DiagnosisResult | null>(null)
  const [history, setHistory] = useState<HistoryEntry[]>(() => readJson<HistoryEntry[]>('krishinetra-history', []))
  const [serverHistory, setServerHistory] = useState<DiagnosisHistory[]>([])
  const [serverHistoryError, setServerHistoryError] = useState('')
  const [installPrompt, setInstallPrompt] = useState<BeforeInstallPromptEvent | null>(null)
  const [updateAvailable, setUpdateAvailable] = useState(false)
  const [online, setOnline] = useState(navigator.onLine)
  const [notificationsRead, setNotificationsRead] = useState(() => localStorage.getItem('krishinetra-notifications-read') === 'true')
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

  useEffect(() => {
    if (!deviceId) return
    let active = true
    fetchDiagnosisHistory(deviceId)
      .then((rows) => {
        if (!active) return
        setServerHistory(rows)
        setServerHistoryError('')
      })
      .catch((caught: unknown) => {
        if (active) {
          setServerHistoryError(caught instanceof Error ? caught.message : t('history.serverError'))
        }
      })
    return () => { active = false }
  }, [deviceId, t])

  const persistProfile = (nextProfile: FarmerProfile) => {
    setProfile(nextProfile)
    localStorage.setItem('krishinetra-profile', JSON.stringify(nextProfile))
  }

  const changeConsent = (nextConsent: boolean) => {
    setConsent(nextConsent)
    localStorage.setItem('krishinetra-location-consent', String(nextConsent))
    if (!nextConsent) {
      setCoordinates(null)
      setLocationMessage(t('privacy.locationDisabled'))
    } else {
      setLocationMessage(t('privacy.locationPrompt'))
    }
  }

  const requestLocation = () => {
    setLocationMessage('')
    if (!navigator.geolocation) {
      setLocationMessage(t('privacy.locationUnsupported'))
      return
    }
    setLoading(true)
    navigator.geolocation.getCurrentPosition(
      async ({ coords }) => {
        try {
          let currentDeviceId = deviceId
          if (currentDeviceId) {
            try {
              const rows = await fetchDiagnosisHistory(currentDeviceId)
              setServerHistory(rows)
            } catch (caught) {
              if (!(caught instanceof Error && 'status' in caught && caught.status === 404)) {
                throw caught
              }
              currentDeviceId = null
            }
          }
          if (!currentDeviceId) {
            const device = await registerDevice(undefined, coords.latitude, coords.longitude)
            currentDeviceId = device.device_id
            localStorage.setItem(DEVICE_KEY, currentDeviceId)
            setDeviceId(currentDeviceId)
          }
          setCoordinates({ lat: coords.latitude, lon: coords.longitude })
          setLocationMessage(t('privacy.locationReady'))
        } catch (caught) {
          setCoordinates(null)
          setLocationMessage(caught instanceof Error ? caught.message : t('privacy.locationFailed'))
        } finally {
          setLoading(false)
        }
      },
      () => {
        setLoading(false)
        setLocationMessage(t('privacy.locationDenied'))
      },
      { enableHighAccuracy: false, timeout: 15000 },
    )
  }

  const chooseVillage = (id: string) => {
    setSelectedVillage(id)
    localStorage.setItem('krishinetra-village', id)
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
    if (!photo || loading) return
    if (!online) {
      setError(t('offline.diagnosis'))
      return
    }
    if (consent && (!coordinates || !deviceId)) {
      setError(t('privacy.locationRequired'))
      return
    }
    setLoading(true)
    setError('')
    try {
      const response = await diagnoseLeaf({
        image: photo,
        crop,
        consent,
        deviceId: consent ? deviceId ?? undefined : undefined,
        lat: consent ? coordinates?.lat : undefined,
        lon: consent ? coordinates?.lon : undefined,
      })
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
      localStorage.setItem('krishinetra-history', JSON.stringify(nextHistory))
      if (response.stored && deviceId) {
        try {
          setServerHistory(await fetchDiagnosisHistory(deviceId))
          setServerHistoryError('')
        } catch (caught) {
          setServerHistoryError(caught instanceof Error ? caught.message : t('history.serverError'))
        }
      }
      setView('result')
    } catch (caught) {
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

  const logout = () => {
    localStorage.removeItem('krishinetra-profile')
    setProfile({ name: '', village: 'Demo Village A', crop: 'tomato', deviceRegistered: false })
    setView('auth')
  }

  if (view === 'auth') {
    return (
      <div className="farmer-pwa app-shell auth-shell">
        <main className="auth-main">
          <div className="auth-brand"><span className="brand-mark">K</span><h1>KrishiNetra</h1></div>
          <div className="auth-card">
            <div className="segmented" aria-label={t('auth.mode')}>
              <button className={authMode === 'login' ? 'active' : ''} onClick={() => setAuthMode('login')}>{t('auth.login')}</button>
              <button className={authMode === 'register' ? 'active' : ''} onClick={() => setAuthMode('register')}>{t('auth.register')}</button>
            </div>
            <form onSubmit={(event) => { event.preventDefault(); if (!authName.trim()) return; persistProfile({ name: authName.trim(), village: profile.village || 'Demo Village A', crop: 'tomato', deviceRegistered: false }); setView('home') }}>
              <h2>{authMode === 'login' ? t('auth.loginTitle') : t('auth.registerTitle')}</h2>
              <p>{t('auth.localDemo')}</p>
              <label><span>{t('profile.name')}</span><input value={authName} onChange={(event) => setAuthName(event.target.value)} required /></label>
              {authMode === 'register' && (
                <label><span>{t('profile.village')}</span><select onChange={(event) => setProfile({ ...profile, village: event.target.value })}>
                  {VILLAGES.map((village) => <option key={village.id}>{t(village.nameKey)}</option>)}
                </select></label>
              )}
              <button className="primary-button" type="submit">{authMode === 'login' ? t('auth.login') : t('auth.create')}</button>
            </form>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '8px' }}>
              <Link to="/" className="officer-link">← {t('nav.home')}</Link>
              <Link to="/officer" className="officer-link">{t('nav.officerLogin')}</Link>
            </div>
          </div>
        </main>
      </div>
    )
  }

  return (
    <div className="farmer-pwa app-shell">
      <header className="topbar">
        <button className="brand" onClick={() => setView('home')} aria-label={t('nav.home')}>
          <span className="brand-mark" aria-hidden="true">K</span><span>KrishiNetra</span>
        </button>
        <span className={online ? 'network online' : 'network offline'}>{online ? t('offline.online') : t('offline.offline')}</span>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <Link to="/" className="officer-link">{t('nav.home')}</Link>
          <Link to="/officer" className="officer-link">{t('nav.officerLogin')}</Link>
        </div>
      </header>
      {!online && <div className="offline-banner" role="status">{t('offline.banner')}</div>}
      {updateAvailable && <div className="update-banner" role="status"><span>{t('pwa.update')}</span><button onClick={() => window.location.reload()}>{t('pwa.refresh')}</button></div>}
      <main>
        {view === 'home' && (
          <section className="home-view">
            <div className="welcome-row"><div><p className="eyebrow">{t('home.eyebrow')}</p><h1>{t('home.welcome', { name: profile.name })}</h1></div><button className="avatar" onClick={() => setView('profile')} aria-label={t('profile.title')}>{profile.name.slice(0, 1).toUpperCase() || 'F'}</button></div>
            <div className="hero-card">
              <p className="eyebrow">{t('home.title')}</p>
              <h2>{t('home.description')}</h2>
              <button className="primary-button light" onClick={() => setView('capture')}>{t('home.scan')}</button>
            </div>
            <div className="dashboard-grid">
              <button className="dashboard-card" onClick={() => setView('capture')}><span>1</span><strong>{t('dashboard.scan')}</strong></button>
              <button className="dashboard-card" onClick={() => setView('history')}><span>{history.length}</span><strong>{t('dashboard.history')}</strong></button>
              <button className="dashboard-card" onClick={() => setView('notifications')}><span>{notificationsRead ? 0 : 2}</span><strong>{t('dashboard.alerts')}</strong></button>
            </div>
            <div className="privacy-card">
              <h2>{t('privacy.title')}</h2><p>{t('privacy.description')}</p>
              <label className="toggle-row"><input type="checkbox" checked={consent} onChange={(event) => changeConsent(event.target.checked)} /><span>{t('privacy.consent')}</span></label>
              {consent && (
                <div className="location-controls">
                  <button className="secondary-button" type="button" onClick={requestLocation} disabled={loading}>
                    {t('privacy.useLocation')}
                  </button>
                  <p role="status">{locationMessage || t('privacy.locationPrompt')}</p>
                </div>
              )}
              <label>
                <span>{t('privacy.village')}</span>
                <select value={selectedVillage} onChange={(event) => chooseVillage(event.target.value)}>
                  {VILLAGES.map((village) => <option key={village.id} value={village.id}>{t(village.nameKey)}</option>)}
                </select>
              </label>
              <p className="demo-note">{t('privacy.villageDemo')}</p>
            </div>
            {installPrompt && <button className="install-button" onClick={install}>{t('pwa.install')}</button>}
            {!installPrompt && <p className="install-help">{t('pwa.installHelp')}</p>}
          </section>
        )}

        {view === 'capture' && (
          <section className="capture-view" aria-labelledby="capture-title">
            <h1 id="capture-title">{t('capture.title')}</h1><p>{t('capture.instructions')}</p>
            <label className="crop-field"><span>{t('capture.crop')}</span><select value={crop} onChange={(event) => setCrop(event.target.value)}>
              <option value="tomato">{t('capture.crops.tomato')}</option><option value="potato">{t('capture.crops.potato')}</option><option value="paddy">{t('capture.crops.paddy')}</option>
            </select></label>
            <input ref={fileInputRef} className="visually-hidden" type="file" accept="image/jpeg,image/png,image/webp" capture="environment" onChange={(event) => {
              const file = event.target.files?.[0]
              event.target.value = ''
              void handleFile(file)
            }} />
            {!previewUrl ? (
              <button className="photo-button" onClick={() => fileInputRef.current?.click()}><span aria-hidden="true">+</span><strong>{t('capture.choose')}</strong><small>{t('capture.cameraHint')}</small></button>
            ) : (
              <div className="preview-card"><img src={previewUrl} alt={t('capture.previewAlt')} /><div className="preview-actions"><button className="secondary-button" onClick={() => fileInputRef.current?.click()}>{t('capture.replace')}</button><button className="text-button" onClick={() => { setPhoto(null); setPreviewUrl('') }}>{t('capture.remove')}</button></div></div>
            )}
            {error && <div className="error-box" role="alert">{error}</div>}
            {loading && <p className="status" role="status">{t('capture.processing')}</p>}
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
              {result.heatmap_b64 && <figure><img src={`data:image/png;base64,${result.heatmap_b64}`} alt={t('result.heatmapAlt')} /><figcaption>{t('result.heatmapFallback')}</figcaption></figure>}
              {result.advice.length > 0 && <div className="advice-card"><h2>{t('result.advice')}</h2><ul>{result.advice.map((item, index) => <li key={`${index}-${item}`}>{item}</li>)}</ul></div>}
              <p className="advisory">{result.disclaimer || t('result.advisory')}</p>
              <p className="status">{result.stored ? t('result.shared') : t('result.notShared')}</p>
              <div className="result-actions"><button className="primary-button" onClick={resetCapture}>{t('result.scanAnother')}</button><button className="secondary-button" onClick={() => setView('history')}>{t('dashboard.history')}</button></div>
            </>}
          </section>
        )}

        {view === 'history' && (
          <section>
            <h1>{t('history.title')}</h1>
            <h2>{t('history.localTitle')}</h2>
            <p className="demo-note">{t('history.localNote')}</p>
            {history.length === 0 ? <div className="empty-card"><p>{t('history.empty')}</p><button className="primary-button" onClick={resetCapture}>{t('history.start')}</button></div> : <div className="history-list">{history.map((entry) => <article className="history-card" key={entry.id}><div><small>{new Date(entry.createdAt).toLocaleString()}</small><h2>{entry.disease || t('history.uncertain')}</h2><p>{t('history.crop')}: {entry.crop}</p></div>{typeof entry.confidence === 'number' && <strong>{Math.round(entry.confidence * 100)}%</strong>}</article>)}</div>}
            <h2>{t('history.serverTitle')}</h2>
            <p className="demo-note">{t('history.serverNote')}</p>
            {serverHistoryError && <p className="error-box" role="alert">{t('history.serverError')}: {serverHistoryError}</p>}
            {serverHistory.length === 0 ? <p>{t('history.serverEmpty')}</p> : <div className="history-list">{serverHistory.map((entry) => <article className="history-card" key={entry.id}><div><small>{new Date(entry.created_at).toLocaleString()}</small><h2>{entry.disease.replace('___', ' - ').replace(/_/g, ' ')}</h2><p>{t('history.crop')}: {entry.crop}</p></div><strong>{Math.round(entry.confidence * 100)}%</strong></article>)}</div>}
          </section>
        )}

        {view === 'notifications' && (
          <section><h1>{t('notifications.title')}</h1><p className="demo-note">{t('notifications.localOnly')}</p><button className="secondary-button" onClick={() => { setNotificationsRead(true); localStorage.setItem('krishinetra-notifications-read', 'true') }}>{t('notifications.markRead')}</button><div className="notification-list">
            <article className="notification-card"><span aria-hidden="true">i</span><div><h2>{t('notifications.advisoryTitle')}</h2><p>{t('notifications.advisoryBody')}</p><small>{t('notifications.demo')}</small></div></article>
            <article className="notification-card"><span aria-hidden="true">!</span><div><h2>{t('notifications.weatherTitle')}</h2><p>{t('notifications.weatherBody')}</p><small>{t('notifications.demo')}</small></div></article>
          </div></section>
        )}

        {view === 'profile' && (
          <section><h1>{t('profile.title')}</h1><form className="profile-card" onSubmit={(event) => { event.preventDefault(); persistProfile({ ...profile, crop }); setView('home') }}>
            <label><span>{t('profile.name')}</span><input value={profile.name} onChange={(event) => setProfile({ ...profile, name: event.target.value })} required /></label>
            <label><span>{t('profile.village')}</span><select value={profile.village} onChange={(event) => setProfile({ ...profile, village: event.target.value })}>{VILLAGES.map((village) => <option key={village.id}>{t(village.nameKey)}</option>)}</select></label>
            <label><span>{t('profile.crop')}</span><select value={SUPPORTED_CROPS.includes(profile.crop) ? profile.crop : 'tomato'} onChange={(event) => { setProfile({ ...profile, crop: event.target.value }); setCrop(event.target.value) }}><option value="tomato">{t('capture.crops.tomato')}</option><option value="potato">{t('capture.crops.potato')}</option><option value="paddy">{t('capture.crops.paddy')}</option></select></label>
            <div className="device-card"><h2>{t('profile.deviceTitle')}</h2><p>{deviceId ? t('profile.backendDeviceRegistered') : t('profile.backendDeviceNotRegistered')}</p>{deviceId && <p>{t('profile.deviceId')}: {deviceId}</p>}<p>{profile.deviceRegistered ? t('profile.deviceRegistered') : t('profile.deviceNotRegistered')}</p><button type="button" className="secondary-button" onClick={() => persistProfile({ ...profile, deviceRegistered: true })}>{t('profile.registerDevice')}</button></div>
            <button className="primary-button" type="submit">{t('profile.save')}</button><button type="button" className="text-button logout" onClick={logout}>{t('profile.logout')}</button>
          </form></section>
        )}
      </main>
      <nav className="bottom-nav" aria-label={t('nav.main')}>
        <button className={view === 'home' ? 'active' : ''} onClick={() => setView('home')}><span>⌂</span>{t('nav.homeLabel')}</button>
        <button className={view === 'capture' ? 'active' : ''} onClick={() => setView('capture')}><span>+</span>{t('nav.scan')}</button>
        <button className={view === 'history' ? 'active' : ''} onClick={() => setView('history')}><span>↶</span>{t('nav.history')}</button>
        <button className={view === 'notifications' ? 'active' : ''} onClick={() => setView('notifications')}><span>!</span>{t('nav.alerts')}</button>
        <button className={view === 'profile' ? 'active' : ''} onClick={() => setView('profile')}><span>●</span>{t('nav.profile')}</button>
      </nav>
    </div>
  )
}

export default App
