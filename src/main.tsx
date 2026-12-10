import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import './index.css'
import App from './App.tsx'
import LandingPage from './pages/LandingPage'
import './i18n'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <Routes>
        <Route
          path="/"
          element={
            <LandingPage
              onLogin={(role) => window.location.assign(role === 'officer' ? '/officer/' : '/farmer')}
              farmerLabel="Login with Farmer"
              onFarmerDashboard={() => window.location.assign('/farmer')}
            />
          }
        />
        <Route path="/farmer/*" element={<App />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  </StrictMode>,
)
