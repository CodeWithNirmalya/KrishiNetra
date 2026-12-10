import { useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import './App.css'
import { diagnoseLeaf, type DiagnosisResponse } from './services/diagnosisApi'
import { resizeImage } from './utils/image'
import LandingPage from './pages/LandingPage'

type View = 'landing' | 'auth' | 'home' | 'capture' | 'result' | 'history' | 'notifications' | 'profile'
type AuthRole = 'farmer' | 'officer'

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
  advice?: string
  retakeRequired: boolean
  createdAt: string
}

const VILLAGES = [
  { id: 'village-a', nameKey: 'privacy.villages.a', gridCell: 'demo-grid-12.34-78.56' },
  { id: 'village-b', nameKey: 'privacy.villages.b', gridCell: 'demo-grid-12.35-78.57' },
  { id: 'village-c', nameKey: 'privacy.villages.c', gridCell: 'demo-grid-12.36-78.58' },
]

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
  const [view, setView] = useState<View>(() => {
    const path = window.location.pathname
    if (path === '/farmer' || path.startsWith('/farmer/')) {
      return localStorage.getItem('krishinetra-profile') ? 'home' : 'auth'
    }
    return localStorage.getItem('krishinetra-profile') ? 'landing' : 'landing'
  })
  const [authMode, setAuthMode] = useState<'login' | 'register'>('login')
  const [authRole, setAuthRole] = useState<AuthRole>('farmer')
  const [authName, setAuthName] = useState('')
  const [authIdentifier, setAuthIdentifier] = useState('')
  const [authPassword, setAuthPassword] = useState('')
  const [authLoading, setAuthLoading] = useState(false)
  const [authError, setAuthError] = useState('')
  const [profile, setProfile] = useState<FarmerProfile>(() => readJson<FarmerProfile>('krishinetra-profile', {
    name: '', village: 'Demo Village A', crop: 'tomato', deviceRegistered: false,
  }))
  const [crop, setCrop] = useState(profile.crop || 'tomato')
  const [consent, setConsent] = useState(() => localStorage.getItem('krishinetra-location-consent') === 'true')
  const [selectedVillage, setSelectedVillage] = useState(() => localStorage.getItem('krishinetra-village') || VILLAGES[0].id)
  const [photo, setPhoto] = useState<File | null>(null)
  const [previewUrl, setPreviewUrl] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<DiagnosisResponse | null>(null)
  const [history, setHistory] = useState<HistoryEntry[]>(() => readJson<HistoryEntry[]>('krishinetra-history', []))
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
    const handlePopState = () => {
      const path = window.location.pathname
      if (path === '/farmer' || path.startsWith('/farmer/')) {
        setView(localStorage.getItem('krishinetra-profile') ? 'home' : 'auth')
      } else {
        setView('landing')
      }
    }
    window.addEventListener('popstate', handlePopState)
    return () => window.removeEventListener('popstate', handlePopState)
  }, [])

  const navigateRoute = (path: '/' | '/farmer' | '/officer', nextView: View) => {
    window.history.pushState({}, '', path)
    setView(nextView)
  }

  const persistProfile = (nextProfile: FarmerProfile) => {
    setProfile(nextProfile)
    localStorage.setItem('krishinetra-profile', JSON.stringify(nextProfile))
  }

  const changeConsent = (nextConsent: boolean) => {
    setConsent(nextConsent)
    localStorage.setItem('krishinetra-location-consent', String(nextConsent))
  }

  const chooseVillage = (id: string) => {
    setSelectedVillage(id)
    localStorage.setItem('krishinetra-village', id)
  }

  const handleFile = async (file?: File) => {
    setError('')
    if (!file) return
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      setError(t('capture.errors.type'))
      return
    }
    if (file.size > 12 * 1024 * 1024) {
      setError(t('capture.errors.size'))
      return
    }
    try {
      setLoading(true)
      const resized = await resizeImage(file, { maxDimension: 1600, quality: 0.82 })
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
    setLoading(true)
    setError('')
    try {
      const village = VILLAGES.find((item) => item.id === selectedVillage)
      const response = await diagnoseLeaf({
        image: photo,
        crop,
        consent,
        gridCell: consent ? village?.gridCell : undefined,
      })
      setResult(response)
      const entry: HistoryEntry = {
        id: typeof crypto.randomUUID === 'function'
          ? crypto.randomUUID()
          : `${Date.now()}-${Math.random().toString(36).slice(2)}`,
        crop,
        disease: response.disease,
        confidence: response.confidence,
        advice: response.advice,
        retakeRequired: response.retakeRequired,
        createdAt: new Date().toISOString(),
      }
      const nextHistory = [entry, ...history].slice(0, 50)
      setHistory(nextHistory)
      localStorage.setItem('krishinetra-history', JSON.stringify(nextHistory))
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
    localStorage.removeItem('krishinetra-role')
    setProfile({ name: '', village: 'Demo Village A', crop: 'tomato', deviceRegistered: false })
    navigateRoute('/', 'landing')
  }

  const openAuth = (role: AuthRole) => {
    setAuthRole(role)
    setAuthMode('login')
    setAuthIdentifier('')
    setAuthPassword('')
    setAuthError('')
    if (role === 'officer') {
      window.location.assign('/officer')
      return
    }
    navigateRoute('/farmer', 'auth')
  }

  if (view === 'landing') {
    return (
      <LandingPage
        onLogin={openAuth}
        farmerLabel={profile.name ? 'Open Farmer Dashboard' : 'Farmer Login'}
        onFarmerDashboard={() => navigateRoute('/farmer', profile.name ? 'home' : 'auth')}
      />
    )
  }

  if (view === 'auth') {
    return (
      <div className="app-shell auth-shell">
        <main className="auth-main">
          <div className="auth-brand"><span className="brand-mark">K</span><h1>KrishiNetra</h1></div>
          <div className="auth-card">
            <div className="auth-role-badge">{authRole === 'farmer' ? 'Farmer Portal' : 'Officer Portal'}</div>
            {authRole === 'farmer' ? (
              <>
                <div className="segmented" aria-label={t('auth.mode')}>
                  <button className={authMode === 'login' ? 'active' : ''} onClick={() => setAuthMode('login')}>{t('auth.login')}</button>
                  <button className={authMode === 'register' ? 'active' : ''} onClick={() => setAuthMode('register')}>{t('auth.register')}</button>
                </div>
                <form onSubmit={(event) => {
                  event.preventDefault()
                  const name = authName.trim() || authIdentifier.trim()
                  if (!name) return
                  persistProfile({ name, village: 'Demo Village A', crop: 'tomato', deviceRegistered: false })
                  localStorage.setItem('krishinetra-role', 'farmer')
                  navigateRoute('/farmer', 'home')
                }}>
                  <h2>{authMode === 'login' ? 'Farmer login' : 'Create farmer profile'}</h2>
                  <p>Frontend demo: profile details are stored only on this device.</p>
                  {authMode === 'register' && (
                    <label><span>{t('profile.name')}</span><input value={authName} onChange={(event) => setAuthName(event.target.value)} required /></label>
                  )}
                  {authMode === 'login' && (
                    <label><span>Mobile number or registered email</span><input value={authIdentifier} onChange={(event) => setAuthIdentifier(event.target.value)} required /></label>
                  )}
                  {authMode === 'register' && (
                    <label><span>{t('profile.village')}</span><select onChange={(event) => setProfile({ ...profile, village: event.target.value })}>
                      {VILLAGES.map((village) => <option key={village.id}>{t(village.nameKey)}</option>)}
                    </select></label>
                  )}
                  <button className="primary-button" type="submit">{authMode === 'login' ? 'Login as Farmer' : t('auth.create')}</button>
                </form>
              </>
            ) : (
              <form onSubmit={async (event) => {
                event.preventDefault()
                setAuthError('')
                setAuthLoading(true)
                await new Promise((resolve) => window.setTimeout(resolve, 500))
                setAuthLoading(false)
                setAuthError('Officer authentication is not connected yet. A backend login endpoint and authorized-role check are required.')
              }}>
                <h2>Officer login</h2>
                <p>Authorized agricultural monitoring access</p>
                <div className="demo-notice">Demo interface only — no credentials are sent or stored.</div>
                <label><span>Official email or assigned username</span><input value={authIdentifier} onChange={(event) => setAuthIdentifier(event.target.value)} required /></label>
                <label><span>Password</span><input type="password" value={authPassword} onChange={(event) => setAuthPassword(event.target.value)} required /></label>
                {authError && <div className="error-box" role="alert">{authError}</div>}
                <button className="primary-button" type="submit" disabled={authLoading}>{authLoading ? 'Checking…' : 'Login as Officer'}</button>
              </form>
            )}
            <button className="text-button auth-back" onClick={() => navigateRoute('/', 'landing')}>← Back to landing page</button>
          </div>
        </main>
      </div>
    )
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <button className="brand" onClick={() => navigateRoute('/farmer', 'home')} aria-label={t('nav.home')}>
          <span className="brand-mark" aria-hidden="true">K</span><span>KrishiNetra</span>
        </button>
        <div className="topbar-actions">
          <a className="role-switch-link" href="/">Landing</a>
          <a className="role-switch-link officer-link" href="/officer/">Officer</a>
          <span className={online ? 'network online' : 'network offline'}>{online ? t('offline.online') : t('offline.offline')}</span>
        </div>
      </header>
      {!online && <div className="offline-banner" role="status">{t('offline.banner')}</div>}
      {updateAvailable && <div className="update-banner" role="status"><span>{t('pwa.update')}</span><button onClick={() => window.location.reload()}>{t('pwa.refresh')}</button></div>}
      <main>
        {view === 'home' && (
          <section className="dashboard-view">
            <aside className="dashboard-sidebar" aria-label={t('nav.main')}>
              <button className="sidebar-link active" onClick={() => setView('home')}><span className="sidebar-icon">⌂</span>{t('nav.homeLabel')}</button>
              <button className="sidebar-link" onClick={() => setView('capture')}><span className="sidebar-icon">⌖</span>{t('nav.scan')}</button>
              <button className="sidebar-link" onClick={() => setView('history')}><span className="sidebar-icon">↶</span>{t('nav.history')}</button>
              <button className="sidebar-link" onClick={() => setView('notifications')}><span className="sidebar-icon">!</span>{t('nav.alerts')}</button>
              <button className="sidebar-link" onClick={() => setView('profile')}><span className="sidebar-icon">●</span>{t('nav.profile')}</button>
            </aside>

            <div className="dashboard-main">
              <div className="dashboard-heading">
                <div>
                  <p className="eyebrow">{t('home.eyebrow')}</p>
                  <h1>{t('home.welcome', { name: profile.name })}</h1>
                </div>
                <button className="avatar" onClick={() => setView('profile')} aria-label={t('profile.title')}>{profile.name.slice(0, 1).toUpperCase() || 'F'}</button>
              </div>

              <div className="dashboard-overview">
                <article className="metric-card">
                  <span className="metric-icon green">⌖</span>
                  <div><p>{t('dashboard.history')}</p><strong>{history.length}</strong><small>{history.length === 1 ? 'saved scan' : 'saved scans'}</small></div>
                </article>
                <article className="metric-card">
                  <span className="metric-icon amber">!</span>
                  <div><p>{t('dashboard.alerts')}</p><strong>{notificationsRead ? 0 : 2}</strong><small>{notificationsRead ? 'all caught up' : 'new alerts'}</small></div>
                </article>
                <article className="metric-card">
                  <span className="metric-icon blue">◉</span>
                  <div><p>Primary crop</p><strong>{t(`capture.crops.${profile.crop}`)}</strong><small>{profile.village}</small></div>
                </article>
              </div>

              <div className="dashboard-grid-main">
                <article className="hero-card dashboard-hero">
                  <div>
                    <p className="eyebrow">{t('home.title')}</p>
                    <h2>Protect today&apos;s harvest</h2>
                    <p>{t('home.description')}</p>
                  </div>
                  <button className="primary-button light" onClick={() => setView('capture')}>{t('home.scan')} <span aria-hidden="true">→</span></button>
                  <div className="leaf-illustration" aria-hidden="true"><span>◒</span></div>
                </article>

                <article className="privacy-card location-card">
                  <div className="card-heading"><div><p className="eyebrow">Location privacy</p><h2>{t('privacy.title')}</h2></div><span className={consent ? 'status-dot active' : 'status-dot'} /></div>
                  <p>{t('privacy.description')}</p>
                  <label className="toggle-row"><input type="checkbox" checked={consent} onChange={(event) => changeConsent(event.target.checked)} /><span>{t('privacy.consent')}</span></label>
                  {consent && <label><span>{t('privacy.village')}</span><select value={selectedVillage} onChange={(event) => chooseVillage(event.target.value)}>{VILLAGES.map((village) => <option key={village.id} value={village.id}>{t(village.nameKey)}</option>)}</select></label>}
                </article>
              </div>

              <div className="dashboard-bottom-grid">
                <article className="activity-card">
                  <div className="card-heading">
                    <div><p className="eyebrow">Recent activity</p><h2>{t('dashboard.history')}</h2></div>
                    <button className="text-button" onClick={() => setView('history')}>View all</button>
                  </div>
                  {history.length === 0 ? (
                    <div className="activity-empty"><span>⌖</span><div><strong>No scans yet</strong><p>Start a diagnosis to see it here.</p></div><button className="secondary-button" onClick={() => setView('capture')}>Scan now</button></div>
                  ) : (
                    <div className="activity-list">
                      {history.slice(0, 3).map((entry) => (
                        <button className="activity-row" key={entry.id} onClick={() => setView('history')}>
                          <span className="activity-leaf">♧</span>
                          <span className="activity-details"><strong>{entry.disease || t('history.uncertain')}</strong><small>{entry.crop} · {new Date(entry.createdAt).toLocaleDateString()}</small></span>
                          {typeof entry.confidence === 'number' && <span className="confidence-badge">{Math.round(entry.confidence * 100)}%</span>}
                        </button>
                      ))}
                    </div>
                  )}
                </article>

                <article className="advisory-card">
                  <div className="advisory-icon">i</div>
                  <div><p className="eyebrow">Field advisory</p><h2>Weather watch</h2><p>No live weather alert is available. Check local conditions before spraying or irrigation.</p></div>
                  <button className="text-button" onClick={() => setView('notifications')}>View alerts →</button>
                </article>
              </div>

              {installPrompt && <button className="install-button" onClick={install}>{t('pwa.install')}</button>}
              {!installPrompt && <p className="install-help">{t('pwa.installHelp')}</p>}
            </div>
          </section>
        )}

        {view === 'capture' && (
          <section className="capture-view" aria-labelledby="capture-title">
            <h1 id="capture-title">{t('capture.title')}</h1><p>{t('capture.instructions')}</p>
            <label className="crop-field"><span>{t('capture.crop')}</span><select value={crop} onChange={(event) => setCrop(event.target.value)}>
              <option value="tomato">{t('capture.crops.tomato')}</option><option value="maize">{t('capture.crops.maize')}</option><option value="rice">{t('capture.crops.rice')}</option><option value="cotton">{t('capture.crops.cotton')}</option><option value="other">{t('capture.crops.other')}</option>
            </select></label>
            <input ref={fileInputRef} className="visually-hidden" type="file" accept="image/jpeg,image/png,image/webp" capture="environment" onChange={(event) => void handleFile(event.target.files?.[0])} />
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
            {result.retakeRequired ? <div className="retake-card" role="status"><h1 id="result-title">{t('result.retakeTitle')}</h1><p>{t('result.retakeDescription')}</p><button className="primary-button" onClick={resetCapture}>{t('result.retake')}</button></div> : <>
              <h1 id="result-title">{t('result.title')}</h1>
              {result.disease && <div className="diagnosis-card"><p className="eyebrow">{t('result.disease')}</p><h2>{result.disease}</h2></div>}
              {typeof result.confidence === 'number' && <p className="confidence"><strong>{t('result.confidence')}: {(result.confidence * 100).toFixed(1)}%</strong><span>{t('result.confidenceNote')}</span></p>}
              {result.severity && <p><strong>{t('result.severity')}:</strong> {result.severity}</p>}
              {result.heatmapUrl && <figure><img src={result.heatmapUrl} alt={t('result.heatmapAlt')} /><figcaption>{t('result.heatmapFallback')}</figcaption></figure>}
              {result.advice && <div className="advice-card"><h2>{t('result.advice')}</h2><p>{result.advice}</p></div>}
              <p className="advisory">{t('result.advisory')}</p>
              <div className="result-actions"><button className="primary-button" onClick={resetCapture}>{t('result.scanAnother')}</button><button className="secondary-button" onClick={() => setView('history')}>{t('dashboard.history')}</button></div>
            </>}
          </section>
        )}

        {view === 'history' && (
          <section><h1>{t('history.title')}</h1>{history.length === 0 ? <div className="empty-card"><p>{t('history.empty')}</p><button className="primary-button" onClick={resetCapture}>{t('history.start')}</button></div> : <div className="history-list">{history.map((entry) => <article className="history-card" key={entry.id}><div><small>{new Date(entry.createdAt).toLocaleString()}</small><h2>{entry.disease || t('history.uncertain')}</h2><p>{t('history.crop')}: {entry.crop}</p></div>{typeof entry.confidence === 'number' && <strong>{Math.round(entry.confidence * 100)}%</strong>}</article>)}</div>}</section>
        )}

        {view === 'notifications' && (
          <section><h1>{t('notifications.title')}</h1><button className="secondary-button" onClick={() => { setNotificationsRead(true); localStorage.setItem('krishinetra-notifications-read', 'true') }}>{t('notifications.markRead')}</button><div className="notification-list">
            <article className="notification-card"><span aria-hidden="true">i</span><div><h2>{t('notifications.advisoryTitle')}</h2><p>{t('notifications.advisoryBody')}</p><small>{t('notifications.demo')}</small></div></article>
            <article className="notification-card"><span aria-hidden="true">!</span><div><h2>{t('notifications.weatherTitle')}</h2><p>{t('notifications.weatherBody')}</p><small>{t('notifications.demo')}</small></div></article>
          </div></section>
        )}

        {view === 'profile' && (
          <section><h1>{t('profile.title')}</h1><form className="profile-card" onSubmit={(event) => { event.preventDefault(); persistProfile(profile); setView('home') }}>
            <label><span>{t('profile.name')}</span><input value={profile.name} onChange={(event) => setProfile({ ...profile, name: event.target.value })} required /></label>
            <label><span>{t('profile.village')}</span><select value={profile.village} onChange={(event) => setProfile({ ...profile, village: event.target.value })}>{VILLAGES.map((village) => <option key={village.id}>{t(village.nameKey)}</option>)}</select></label>
            <label><span>{t('profile.crop')}</span><select value={profile.crop} onChange={(event) => { setProfile({ ...profile, crop: event.target.value }); setCrop(event.target.value) }}><option value="tomato">{t('capture.crops.tomato')}</option><option value="maize">{t('capture.crops.maize')}</option><option value="rice">{t('capture.crops.rice')}</option><option value="cotton">{t('capture.crops.cotton')}</option><option value="other">{t('capture.crops.other')}</option></select></label>
            <div className="device-card"><h2>{t('profile.deviceTitle')}</h2><p>{profile.deviceRegistered ? t('profile.deviceRegistered') : t('profile.deviceNotRegistered')}</p><button type="button" className="secondary-button" onClick={() => persistProfile({ ...profile, deviceRegistered: true })}>{t('profile.registerDevice')}</button></div>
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
