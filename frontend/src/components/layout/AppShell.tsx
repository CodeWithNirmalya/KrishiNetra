import React from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { motion, useScroll } from 'framer-motion';
import {
  BellRing,
  FlaskConical,
  LogOut,
  Map as MapIcon,
  MapPin,
  Moon,
  ShieldCheck,
  Sprout,
  Sun,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { VILLAGE_PRESETS } from '../../api/mockData';
import { AnimatedBackground } from './AnimatedBackground';

export const AppShell: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const {
    mode,
    officerName,
    selectedVillage,
    setSelectedVillage,
    logout,
    isDemo,
    backdropMode,
    toggleBackdropMode,
  } = useAuth();
  const location = useLocation();
  const { scrollYProgress } = useScroll();

  const navItems = [
    { to: '/dashboard', label: 'Officer Dashboard', icon: ShieldCheck },
    { to: '/map', label: 'Outbreak Map', icon: MapIcon },
    { to: '/alerts-risk', label: 'Alerts & Risk', icon: BellRing },
  ];

  return (
    <div className="relative min-h-screen flex flex-col">
      <AnimatedBackground isDemo={isDemo} backdropMode={backdropMode} />

      {/* Persistent Demo Banner to visibly separate Demo Mode from Live Mode */}
      {isDemo && (
        <div className="sticky top-0 z-50 border-b border-amber-500/30 bg-amber-950/90 px-4 py-2 backdrop-blur-md">
          <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2 text-xs">
            <div className="flex items-center gap-2 text-amber-200">
              <FlaskConical className="h-4 w-4 text-amber-400 shrink-0" />
              <span className="font-mono font-semibold uppercase tracking-wider text-amber-300">
                DEMO MODE · SIMULATED DATA
              </span>
              <span className="hidden sm:inline text-amber-200/80">
                Exploring with simulated outbreak clusters &amp; alerts. No live farmer push notifications are sent.
              </span>
            </div>
            <button
              onClick={logout}
              className="rounded-full border border-amber-400/40 bg-amber-500/15 px-3 py-1 font-mono text-[11px] font-medium text-amber-200 transition hover:bg-amber-500/25"
            >
              Sign In Live →
            </button>
          </div>
        </div>
      )}

      {/* Top Glassmorphic Command Navbar */}
      <header className="sticky top-0 z-40 border-b border-emerald-300/15 bg-[#071A13]/80 backdrop-blur-xl">
        {/* Scroll-linked Telemetry Progress Line */}
        <motion.div
          style={{ scaleX: scrollYProgress }}
          className={`h-[2px] origin-left ${
            isDemo
              ? 'bg-gradient-to-r from-amber-400 via-amber-300 to-emerald-400'
              : 'bg-gradient-to-r from-emerald-500 via-emerald-300 to-teal-400'
          }`}
        />
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3 sm:px-6">
          {/* Brand */}
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-emerald-400/30 bg-emerald-500/15 shadow-emerald-glow">
              <Sprout className="h-5 w-5 text-emerald-400" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-display text-lg font-bold tracking-tight text-emerald-50">
                  KrishiNetra
                </span>
              </div>
              <p className="text-[11px] text-emerald-200/60">Outbreak Verification &amp; Alert Command</p>
            </div>
          </div>

          {/* Navigation Tabs with Sliding layoutId Pill */}
          <nav className="flex items-center gap-1 rounded-xl border border-emerald-300/10 bg-[#04120D]/80 p-1">
            {navItems.map(({ to, label, icon: Icon }) => {
              const active = location.pathname === to;
              return (
                <NavLink
                  key={to}
                  to={to}
                  className={`relative flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium transition-colors ${
                    active
                      ? 'text-[#04120D] font-semibold'
                      : 'text-emerald-100/75 hover:text-emerald-100'
                  }`}
                >
                  {active && (
                    <motion.span
                      layoutId="nav-pill"
                      transition={{ type: 'spring', stiffness: 360, damping: 30 }}
                      className="absolute inset-0 rounded-lg bg-emerald-500 shadow-emerald-glow"
                    />
                  )}
                  <Icon className="relative z-10 h-3.5 w-3.5" />
                  <span className="relative z-10">{label}</span>
                </NavLink>
              );
            })}
          </nav>

          {/* Right Controls: Village Cell Picker + Mode Badge + Sign Out */}
          <div className="flex items-center gap-3">
            <div className="hidden md:flex items-center gap-2 rounded-lg border border-emerald-300/15 bg-[#04120D]/90 px-2.5 py-1.5">
              <MapPin className="h-3.5 w-3.5 text-emerald-400" />
              <select
                aria-label="Select Village Grid Cell"
                value={selectedVillage.id}
                onChange={(e) => {
                  const found = VILLAGE_PRESETS.find((v) => v.id === e.target.value);
                  if (found) setSelectedVillage(found);
                }}
                className="bg-transparent text-xs font-medium text-emerald-100 focus:outline-none cursor-pointer"
              >
                {VILLAGE_PRESETS.map((v) => (
                  <option key={v.id} value={v.id} className="bg-[#071A13] text-emerald-100">
                    {v.name} ({v.cell})
                  </option>
                ))}
              </select>
            </div>

            {mode === 'live' ? (
              <div className="flex items-center gap-2 rounded-full border border-emerald-400/40 bg-emerald-500/15 px-3 py-1 font-mono text-[11px] font-semibold uppercase tracking-wider text-emerald-300 shadow-emerald-glow">
                <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
                <span>LIVE · {officerName || 'Officer'}</span>
              </div>
            ) : (
              <div className="flex items-center gap-2 rounded-full border border-amber-400/40 bg-amber-500/15 px-3 py-1 font-mono text-[11px] font-semibold uppercase tracking-wider text-amber-300">
                <span className="h-2 w-2 rounded-full bg-amber-400" />
                <span>DEMO OFFICER</span>
              </div>
            )}

            <button
              onClick={toggleBackdropMode}
              title={backdropMode === 'field' ? 'Switch to Night Radar Backdrop' : 'Switch to Golden-Hour Field Backdrop'}
              className="flex items-center gap-1.5 rounded-lg border border-emerald-300/15 bg-[#04120D]/80 px-2.5 py-1.5 text-xs text-emerald-200/80 transition hover:border-emerald-400/40 hover:text-emerald-100"
            >
              {backdropMode === 'field' ? (
                <Sun className="h-3.5 w-3.5 text-amber-300" />
              ) : (
                <Moon className="h-3.5 w-3.5 text-emerald-300" />
              )}
              <span className="hidden xl:inline">{backdropMode === 'field' ? 'Field' : 'Radar'}</span>
            </button>

            <button
              onClick={logout}
              title="Sign Out"
              className="flex items-center gap-1.5 rounded-lg border border-emerald-300/15 bg-[#04120D]/80 px-2.5 py-1.5 text-xs text-emerald-200/80 transition hover:border-rose-400/40 hover:bg-rose-500/10 hover:text-rose-200"
            >
              <LogOut className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Exit</span>
            </button>
          </div>
        </div>
      </header>

      <main className="relative z-10 mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6">{children}</main>
    </div>
  );
};
