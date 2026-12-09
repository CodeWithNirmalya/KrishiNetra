import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Camera,
  CheckCircle2,
  MapPin,
  Moon,
  ShieldCheck,
  Sprout,
  Sun,
} from 'lucide-react';
import { AnimatedBackground } from '../components/layout/AnimatedBackground';
import { useAuth } from '../context/AuthContext';

export const LandingPage: React.FC = () => {
  const { isAuthenticated, backdropMode, toggleBackdropMode } = useAuth();
  const [backendOnline, setBackendOnline] = useState<boolean | null>(null);

  useEffect(() => {
    let active = true;
    fetch('/health')
      .then((res) => {
        if (active) setBackendOnline(res.ok);
      })
      .catch(() => {
        if (active) setBackendOnline(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const officerTarget = isAuthenticated ? '/dashboard' : '/officer';

  return (
    <div className="relative min-h-screen flex flex-col justify-between px-4 py-6 sm:px-6">
      <AnimatedBackground isDemo={false} backdropMode={backdropMode} />

      {/* Top Header */}
      <header className="relative z-10 mx-auto flex w-full max-w-5xl items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-emerald-400/30 bg-emerald-500/15 shadow-emerald-glow">
            <Sprout className="h-5 w-5 text-emerald-400" />
          </div>
          <span className="font-display text-lg font-bold tracking-tight text-emerald-50">
            KrishiNetra
          </span>
        </div>

        <div className="flex items-center gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-300/15 bg-[#071A13]/80 px-3 py-1 font-mono text-[11px] text-emerald-200/80">
            <span
              className={`h-2 w-2 rounded-full ${
                backendOnline === true
                  ? 'bg-emerald-400'
                  : backendOnline === false
                    ? 'bg-amber-400'
                    : 'bg-emerald-200/40'
              }`}
            />
            {backendOnline === true
              ? 'API Online'
              : backendOnline === false
                ? 'Demo Ready'
                : 'Checking API...'}
          </span>

          <button
            type="button"
            onClick={toggleBackdropMode}
            className="flex items-center gap-1.5 rounded-full border border-emerald-300/20 bg-[#071A13]/80 px-3 py-1 font-mono text-[11px] text-emerald-200/80 transition hover:border-emerald-400/50"
          >
            {backdropMode === 'field' ? (
              <Sun className="h-3.5 w-3.5 text-amber-300" />
            ) : (
              <Moon className="h-3.5 w-3.5 text-emerald-300" />
            )}
            <span className="hidden sm:inline">
              {backdropMode === 'field' ? 'Golden-Hour Field' : 'Night Radar'}
            </span>
          </button>
        </div>
      </header>

      {/* Main Content */}
      <main className="relative z-10 mx-auto my-10 w-full max-w-5xl space-y-10">
        {/* Hero */}
        <section className="text-center space-y-4 max-w-2xl mx-auto">
          <div className="inline-flex items-center gap-2 rounded-full border border-emerald-400/25 bg-emerald-500/10 px-3.5 py-1 text-xs font-medium text-emerald-300">
            AI Crop Disease &amp; Early Outbreak Warning
          </div>

          <h1 className="font-display text-3xl sm:text-5xl font-extrabold tracking-tight text-emerald-50 leading-tight">
            From a leaf diagnosis to an early community warning.
          </h1>

          <p className="text-sm sm:text-base text-emerald-100/75 leading-relaxed">
            Upload a leaf photo for instant AI diagnosis, share privacy-safe ~1 km village
            alerts, and help extension officers verify outbreaks before they spread.
          </p>
        </section>

        {/* Two Portal Cards */}
        <section className="grid gap-5 md:grid-cols-2">
          {/* Farmer PWA Card */}
          <Link
            to="/farmer"
            className="glass-panel glass-panel-hover group flex flex-col justify-between rounded-2xl p-6 sm:p-7"
          >
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-emerald-400/30 bg-emerald-500/15">
                  <Camera className="h-5 w-5 text-emerald-300" />
                </div>
                <span className="rounded-full border border-emerald-400/25 bg-emerald-500/10 px-2.5 py-0.5 font-mono text-[11px] text-emerald-300">
                  Farmer PWA
                </span>
              </div>

              <div>
                <h2 className="font-display text-xl font-bold text-emerald-50">
                  Farmer Diagnosis App
                </h2>
                <p className="mt-1.5 text-sm text-emerald-100/70">
                  Snap or upload a leaf photo to check crop health, view treatment steps,
                  and receive nearby outbreak alerts.
                </p>
              </div>

              <ul className="space-y-1.5 text-xs text-emerald-200/80">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400 shrink-0" />
                  Supports Tomato, Potato &amp; Paddy
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400 shrink-0" />
                  Calibrated confidence with retake guidance
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400 shrink-0" />
                  Offline-ready PWA with ~1 km privacy grid
                </li>
              </ul>
            </div>

            <div className="mt-6 flex items-center justify-between border-t border-emerald-300/10 pt-4 text-sm font-semibold text-emerald-300">
              <span>Open Farmer App</span>
              <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
            </div>
          </Link>

          {/* Officer Portal Card */}
          <Link
            to={officerTarget}
            className="glass-panel glass-panel-hover group flex flex-col justify-between rounded-2xl p-6 sm:p-7"
          >
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-teal-400/30 bg-teal-500/15">
                  <ShieldCheck className="h-5 w-5 text-teal-300" />
                </div>
                <span className="rounded-full border border-teal-400/25 bg-teal-500/10 px-2.5 py-0.5 font-mono text-[11px] text-teal-300">
                  Officer Portal
                </span>
              </div>

              <div>
                <h2 className="font-display text-xl font-bold text-emerald-50">
                  Officer Command Center
                </h2>
                <p className="mt-1.5 text-sm text-emerald-100/70">
                  Inspect spatial outbreak clusters, monitor weather-driven disease risk,
                  and authorise verified village alerts.
                </p>
              </div>

              <ul className="space-y-1.5 text-xs text-emerald-200/80">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-3.5 w-3.5 text-teal-400 shrink-0" />
                  DBSCAN cluster review &amp; verification queue
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-3.5 w-3.5 text-teal-400 shrink-0" />
                  Interactive outbreak map &amp; Open-Meteo risk
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-3.5 w-3.5 text-teal-400 shrink-0" />
                  Includes Demo Officer mode for instant preview
                </li>
              </ul>
            </div>

            <div className="mt-6 flex items-center justify-between border-t border-emerald-300/10 pt-4 text-sm font-semibold text-teal-300">
              <span>{isAuthenticated ? 'Go to Dashboard' : 'Officer Sign In'}</span>
              <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
            </div>
          </Link>
        </section>

        {/* Simple Info Strip */}
        <section className="glass-panel rounded-2xl px-5 py-4 flex flex-wrap items-center justify-center gap-x-8 gap-y-2 text-xs text-emerald-200/75">
          <span className="flex items-center gap-1.5">
            <Sprout className="h-3.5 w-3.5 text-emerald-400" />
            MobileNetV3 ONNX Detection
          </span>
          <span className="flex items-center gap-1.5">
            <MapPin className="h-3.5 w-3.5 text-emerald-400" />
            ~1 km Grid Privacy
          </span>
          <span className="flex items-center gap-1.5">
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" />
            Human-Verified Alerts
          </span>
        </section>
      </main>

      {/* Footer */}
      <footer className="relative z-10 mx-auto w-full max-w-5xl text-center text-xs text-emerald-200/50">
        KrishiNetra · Crop Disease Detection &amp; Community Early Warning
      </footer>
    </div>
  );
};

export default LandingPage;
