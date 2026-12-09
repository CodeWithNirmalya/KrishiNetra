import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Eye,
  EyeOff,
  FlaskConical,
  Info,
  KeyRound,
  Lock,
  Moon,
  ShieldCheck,
  Sprout,
  Sun,
  UserCheck,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { AnimatedBackground } from '../components/layout/AnimatedBackground';

const WORKFLOW_STEPS = [
  { step: '01', label: 'Credentials', desc: 'Officer ID & password' },
  { step: '02', label: 'Officer login check', desc: 'Verifies your credentials' },
  { step: '03', label: 'Review clusters', desc: 'Inspect grouped outbreaks' },
  { step: '04', label: 'Authorise farmer alerts', desc: 'Confirm & notify nearby farmers' },
];

export const OfficerLoginPage: React.FC = () => {
  const { loginLive, enterDemoMode, backdropMode, toggleBackdropMode } = useAuth();
  const [username, setUsername] = useState('officer');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!username.trim() || !password) {
      setError('Please enter both officer username and password.');
      return;
    }
    setLoading(true);
    try {
      await loginLive(username, password);
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Unable to authenticate with backend.';
      setError(
        msg.includes('Failed to fetch') || msg.includes('500') || msg.includes('502')
          ? 'FastAPI backend is not reachable right now. Start the backend or use Demo Officer below.'
          : msg
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="relative min-h-screen flex flex-col justify-between px-4 py-6 sm:px-6">
      <AnimatedBackground isDemo={false} backdropMode={backdropMode} />

      {/* Minimal Top Branding */}
      <header className="relative z-10 mx-auto flex w-full max-w-6xl items-center justify-between">
        <Link to="/" className="flex items-center gap-2.5 transition hover:opacity-90">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-emerald-400/30 bg-emerald-500/15 shadow-emerald-glow">
            <Sprout className="h-5 w-5 text-emerald-400" />
          </div>
          <div>
            <span className="font-display text-base font-bold text-emerald-50">KrishiNetra</span>
          </div>
        </Link>
        <div className="flex items-center gap-2">
          <Link
            to="/farmer"
            className="rounded-full border border-emerald-300/20 bg-[#071A13]/80 px-3 py-1 font-mono text-[11px] text-emerald-200/80 transition hover:border-emerald-400/50"
          >
            Farmer App
          </Link>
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
            <span>{backdropMode === 'field' ? 'Golden-Hour Field' : 'Night Radar'}</span>
          </button>
          <div className="hidden sm:flex items-center gap-2 rounded-full border border-emerald-300/15 bg-[#071A13]/80 px-3 py-1 font-mono text-[11px] text-emerald-200/75">
            <Lock className="h-3 w-3 text-emerald-400" />
            <span>Protected Outbreak Verification Gateway</span>
          </div>
        </div>
      </header>

      {/* Centered Solid Officer Sign-In Card */}
      <main className="relative z-10 mx-auto my-8 w-full max-w-md">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35, ease: 'easeOut' }}
          className="glass-panel relative overflow-hidden rounded-2xl p-7 sm:p-8"
        >
          {/* Subtle top accent line */}
          <div className="absolute inset-x-0 top-0 h-1 bg-gradient-to-r from-emerald-500/20 via-emerald-400 to-emerald-500/20" />

          {/* Portal Badge */}
          <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-emerald-400/35 bg-emerald-500/15 px-3 py-1 text-xs font-medium text-emerald-300">
            <span className="h-2 w-2 rounded-full bg-emerald-400" />
            <span>Extension Officer Portal</span>
          </div>

          <h1 className="font-display text-2xl font-bold tracking-tight text-emerald-50 sm:text-3xl">
            Officer Sign-In Required
          </h1>
          <p className="mt-2 text-sm leading-relaxed text-emerald-100/75">
            Sign in with extension officer credentials to review incoming outbreak clusters, verify outbreaks and authorise farmer alerts.
          </p>

          {error && (
            <motion.div
              initial={{ opacity: 0, y: -6 }}
              animate={{ opacity: 1, y: 0 }}
              className="mt-4 flex items-start gap-2.5 rounded-xl border border-rose-400/35 bg-rose-950/50 p-3 text-xs text-rose-200"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
              <span>{error}</span>
            </motion.div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-emerald-200/85">
                Officer username
              </label>
              <div className="relative">
                <UserCheck className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-emerald-400/70" />
                <input
                  type="text"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="officer"
                  autoComplete="username"
                  className="w-full rounded-lg border border-emerald-300/20 bg-[#04120D]/90 py-2.5 pl-10 pr-4 text-sm text-emerald-50 placeholder-emerald-200/35 transition focus:border-emerald-400 focus:outline-none focus:ring-2 focus:ring-emerald-400/20"
                />
              </div>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-emerald-200/85">
                Password
              </label>
              <div className="relative">
                <KeyRound className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-emerald-400/70" />
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter officer password"
                  autoComplete="current-password"
                  className="w-full rounded-lg border border-emerald-300/20 bg-[#04120D]/90 py-2.5 pl-10 pr-10 text-sm text-emerald-50 placeholder-emerald-200/35 transition focus:border-emerald-400 focus:outline-none focus:ring-2 focus:ring-emerald-400/20"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((prev) => !prev)}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-emerald-300/60 transition hover:text-emerald-300"
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="group flex w-full items-center justify-center gap-2 rounded-lg bg-emerald-500 px-4 py-2.5 text-sm font-semibold text-[#04120D] shadow-emerald-glow transition hover:bg-emerald-400 disabled:cursor-not-allowed disabled:opacity-60"
            >
              <ShieldCheck className="h-4 w-4" />
              <span>{loading ? 'Checking credentials...' : 'Sign In'}</span>
              <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
            </button>
          </form>

          {/* Divider */}
          <div className="my-5 flex items-center gap-3">
            <div className="h-px flex-1 bg-emerald-300/15" />
            <span className="font-mono text-[10px] uppercase tracking-widest text-emerald-200/50">or</span>
            <div className="h-px flex-1 bg-emerald-300/15" />
          </div>

          {/* Demo Officer Route */}
          <button
            type="button"
            onClick={enterDemoMode}
            className="flex w-full items-center justify-center gap-2 rounded-lg border border-amber-400/35 bg-amber-500/10 px-4 py-2.5 text-sm font-medium text-amber-200 transition hover:border-amber-400/60 hover:bg-amber-500/20"
          >
            <FlaskConical className="h-4 w-4 text-amber-400" />
            <span>Continue with Demo Officer</span>
          </button>

          {/* Required note directly under Demo button */}
          <p className="mt-2.5 flex items-center justify-center gap-1.5 text-xs text-amber-200/75">
            <Info className="h-3.5 w-3.5 text-amber-400 shrink-0" />
            <span>Demo mode uses simulated data</span>
          </p>
        </motion.div>
      </main>

      {/* 4-Step Verification Workflow Strip */}
      <footer className="relative z-10 mx-auto w-full max-w-5xl pb-2">
        <div className="glass-panel rounded-2xl px-4 py-3.5 sm:px-6">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-4 sm:gap-4">
            {WORKFLOW_STEPS.map((item, idx) => (
              <div key={item.step} className="flex items-center gap-3">
                <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-emerald-400/40 bg-emerald-500/15 font-mono text-[11px] font-semibold text-emerald-300">
                  {item.step}
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-1.5">
                    <span className="truncate text-xs font-semibold text-emerald-50">{item.label}</span>
                    {idx === 3 && <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400 shrink-0" />}
                  </div>
                  <p className="truncate font-mono text-[10px] text-emerald-200/60">{item.desc}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </footer>
    </div>
  );
};
