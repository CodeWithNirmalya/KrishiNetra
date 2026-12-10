import { useEffect, useState } from 'react'

type AuthRole = 'farmer' | 'officer'

interface LandingPageProps {
  onLogin: (role: AuthRole) => void
  farmerLabel: string
  onFarmerDashboard: () => void
}

const features = [
  { icon: '⌖', title: 'Crop Disease Detection', text: 'Technology-assisted identification of possible crop conditions from submitted images.' },
  { icon: '▧', title: 'Image-Based Diagnosis', text: 'Upload a clear leaf photo and send it through the existing diagnosis service.' },
  { icon: '↯', title: 'Early Warning Support', text: 'Improve early awareness with timely, clearly labelled agricultural alerts.' },
  { icon: '◉', title: 'Farmer-Friendly Interface', text: 'Simple controls designed for practical use on phones and field devices.' },
  { icon: '▦', title: 'Agricultural Monitoring', text: 'Support future officer workflows with organized, role-separated information.' },
  { icon: '◫', title: 'Progressive Web App', text: 'Use an installable, responsive interface with offline interface support.' },
]

export default function LandingPage({ onLogin, farmerLabel, onFarmerDashboard }: LandingPageProps) {
  const [menuOpen, setMenuOpen] = useState(false)

  useEffect(() => {
    const elements = document.querySelectorAll('.reveal')
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) entry.target.classList.add('visible')
      })
    }, { threshold: 0.12 })
    elements.forEach((element) => observer.observe(element))
    return () => observer.disconnect()
  }, [])

  const navigateTo = (id: string) => {
    setMenuOpen(false)
    document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  const handleFarmerLogin = () => {
    if (farmerLabel === 'Open Farmer Dashboard') onFarmerDashboard()
    else onLogin('farmer')
  }

  return (
    <div className="landing-page">
      <header className="landing-nav">
        <button className="landing-brand" onClick={() => navigateTo('home')} aria-label="KrishiNetra home">
          <span className="brand-mark">K</span><span>KrishiNetra</span>
        </button>
        <button className="menu-toggle" aria-expanded={menuOpen} aria-label="Toggle navigation" onClick={() => setMenuOpen((open) => !open)}>
          <span /><span /><span />
        </button>
        <nav className={menuOpen ? 'landing-links open' : 'landing-links'} aria-label="Main navigation">
          <button onClick={() => navigateTo('home')}>Home</button>
          <button onClick={() => navigateTo('about')}>About</button>
          <button onClick={() => navigateTo('features')}>Features</button>
          <button onClick={() => navigateTo('how-it-works')}>How It Works</button>
          <button onClick={() => navigateTo('contact')}>Contact</button>
          <button className="nav-login" onClick={() => navigateTo('portals')}>Login</button>
        </nav>
      </header>

      <main className="landing-main">
        <section className="landing-hero" id="home">
          <div className="hero-farm-overlay" />
          <div className="hero-content reveal">
            <span className="hero-kicker">Smart agriculture platform</span>
            <h1>Smarter Farming.<br /><em>Healthier Crops.</em></h1>
            <p>Empowering farmers with intelligent crop disease detection and early agricultural warnings through technology.</p>
            <div className="hero-actions">
              <button className="landing-primary" onClick={handleFarmerLogin}>{farmerLabel} <span>→</span></button>
              <button className="landing-secondary officer" onClick={() => onLogin('officer')}>Login with Officer</button>
              <button className="landing-text" onClick={() => navigateTo('features')}>Explore Features ↓</button>
            </div>
          </div>
          <div className="hero-badge"><span>AI</span><div><strong>Crop intelligence</strong><small>Technology-assisted diagnosis</small></div></div>
        </section>

        <section className="portal-section reveal" id="portals">
          <div className="section-heading centered">
            <span className="section-kicker">Choose your portal</span>
            <h2>Built for every agricultural role</h2>
            <p>Access the experience designed for farmers or authorized agricultural officers.</p>
          </div>
          <div className="portal-grid">
            <article className="portal-card farmer-card">
              <div className="portal-icon">♧</div>
              <span className="portal-label">For farmers</span>
              <h3>Farmer Portal</h3>
              <p>Identify crop diseases, upload crop images, and access useful agricultural information.</p>
              <button onClick={handleFarmerLogin}>{farmerLabel} <span>→</span></button>
            </article>
            <article className="portal-card officer-card">
              <div className="portal-icon">◆</div>
              <span className="portal-label">For officers</span>
              <h3>Officer Portal</h3>
              <p>Access authorized agricultural monitoring tools and review available crop diagnosis information.</p>
              <button onClick={() => onLogin('officer')}>Login with Officer <span>→</span></button>
            </article>
          </div>
        </section>

        <section className="about-section reveal" id="about">
          <div className="about-copy">
            <span className="section-kicker">About KrishiNetra</span>
            <h2>Technology for Better Agriculture</h2>
            <p>Early crop disease identification helps farmers make informed decisions sooner. KrishiNetra combines accessible digital tools with agricultural information to improve awareness and support practical action.</p>
            <p>Agricultural officers can use organized digital information to support monitoring and community guidance, while farmers receive a simple, mobile-friendly way to submit crop images.</p>
            <button className="landing-primary" onClick={() => navigateTo('how-it-works')}>See how it works <span>→</span></button>
          </div>
          <div className="about-panel">
            <div className="about-stat"><strong>01</strong><div><b>Early awareness</b><span>Support timely field attention</span></div></div>
            <div className="about-stat"><strong>02</strong><div><b>Shared information</b><span>Improve agricultural decisions</span></div></div>
            <div className="about-stat"><strong>03</strong><div><b>Role-based access</b><span>Separate farmer and officer tools</span></div></div>
          </div>
        </section>

        <section className="features-section reveal" id="features">
          <div className="section-heading">
            <span className="section-kicker">Platform features</span>
            <h2>Practical technology for the field</h2>
          </div>
          <div className="feature-grid">
            {features.map((feature) => (
              <article className="feature-card" key={feature.title}>
                <div className="feature-icon">{feature.icon}</div>
                <h3>{feature.title}</h3>
                <p>{feature.text}</p>
              </article>
            ))}
          </div>
        </section>

        <section className="workflow-section reveal" id="how-it-works">
          <div className="section-heading centered">
            <span className="section-kicker">How it works</span>
            <h2>Three simple steps</h2>
          </div>
          <div className="workflow">
            <article><span className="step-number">01</span><div className="step-icon">▧</div><h3>Capture Crop Image</h3><p>Capture or upload a clear image of the affected crop leaf.</p></article>
            <div className="workflow-line" aria-hidden="true"><span /></div>
            <article><span className="step-number">02</span><div className="step-icon">↑</div><h3>Submit for Diagnosis</h3><p>The application sends the image to the configured diagnosis service.</p></article>
            <div className="workflow-line" aria-hidden="true"><span /></div>
            <article><span className="step-number">03</span><div className="step-icon">✓</div><h3>View Diagnosis Result</h3><p>Review the response and confirm uncertain cases with an agriculture officer.</p></article>
          </div>
        </section>

        <section className="why-section reveal">
          <div className="why-card">
            <span className="section-kicker">Why choose KrishiNetra</span>
            <h2>Designed around real farming needs</h2>
            <div className="why-grid">
              <div><b>✓</b><span>Simple and accessible interface</span></div>
              <div><b>✓</b><span>Technology-assisted crop diagnosis</span></div>
              <div><b>✓</b><span>Support for early awareness</span></div>
              <div><b>✓</b><span>Farmer-oriented design</span></div>
              <div><b>✓</b><span>Digital agricultural information</span></div>
            </div>
          </div>
        </section>
      </main>

      <footer className="landing-footer" id="contact">
        <div className="footer-brand">
          <button className="landing-brand" onClick={() => navigateTo('home')}><span className="brand-mark">K</span><span>KrishiNetra</span></button>
          <p>Technology-assisted crop disease detection and agricultural awareness.</p>
        </div>
        <div><h3>Explore</h3><button onClick={() => navigateTo('about')}>About</button><button onClick={() => navigateTo('features')}>Features</button><button onClick={() => navigateTo('how-it-works')}>How It Works</button></div>
        <div><h3>Portals</h3><button onClick={handleFarmerLogin}>Farmer Portal</button><button onClick={() => onLogin('officer')}>Officer Portal</button></div>
        <div className="footer-bottom"><span>© 2026 KrishiNetra. Smart agriculture platform.</span><span>Advisory tool — confirm serious cases with a local agriculture officer.</span></div>
      </footer>
    </div>
  )
}
