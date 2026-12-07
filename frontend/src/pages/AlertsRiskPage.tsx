import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import {
  AlertTriangle,
  BellRing,
  CloudRain,
  FlaskConical,
  MapPin,
  ShieldAlert,
  ShieldCheck,
  Sprout,
  ThermometerSun,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { fetchAlerts, fetchRisk } from '../api/client';
import { VILLAGE_PRESETS } from '../api/mockData';
import { AlertItem, RiskResponse } from '../api/types';
import { formatDiseaseName, formatRelativeTime } from '../utils/format';

const CROPS = ['Tomato', 'Potato', 'Paddy'];

export const AlertsRiskPage: React.FC = () => {
  const { isDemo, selectedVillage, setSelectedVillage } = useAuth();
  const [crop, setCrop] = useState('Tomato');
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [risk, setRisk] = useState<RiskResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const riskSupported = crop !== 'Paddy';

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    Promise.all([
      fetchAlerts(isDemo, selectedVillage.cell),
      riskSupported ? fetchRisk(isDemo, crop, selectedVillage.cell) : Promise.resolve(null),
    ])
      .then(([alertsData, riskData]) => {
        if (!active) return;
        setAlerts(alertsData);
        setRisk(riskData);
      })
      .catch((err) => {
        if (!active) return;
        setAlerts([]);
        setRisk(null);
        const msg = err instanceof Error ? err.message : 'Unable to load alerts and risk.';
        setError(
          msg.includes('Failed to fetch') || msg.includes('500') || msg.includes('502')
            ? 'Cannot reach the backend server. Start the backend on port 8000 or switch to Demo mode.'
            : msg
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [isDemo, crop, selectedVillage.cell]);

  const riskBadgeStyle =
    risk?.level === 'High'
      ? 'border-rose-400/40 bg-rose-500/15 text-rose-300'
      : risk?.level === 'Medium'
      ? 'border-amber-400/40 bg-amber-500/15 text-amber-300'
      : 'border-emerald-400/40 bg-emerald-500/15 text-emerald-300';

  const riskBarColor =
    risk?.level === 'High'
      ? 'bg-rose-500'
      : risk?.level === 'Medium'
      ? 'bg-amber-400'
      : 'bg-emerald-400';

  return (
    <div className="space-y-6">
      {/* Village & Crop Selector Bar */}
      <section className="glass-panel flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4">
        <div>
          <p className="text-xs font-medium text-emerald-300">
            Farmer view preview
          </p>
          <h1 className="mt-0.5 font-display text-xl font-bold text-emerald-50">
            Verified Village Alerts &amp; Weather Risk
          </h1>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2 rounded-xl border border-[#1E3A2F] bg-[#04120D]/90 px-3 py-2">
            <MapPin className="h-4 w-4 text-emerald-400" />
            <select
              value={selectedVillage.id}
              onChange={(e) => {
                const found = VILLAGE_PRESETS.find((v) => v.id === e.target.value);
                if (found) setSelectedVillage(found);
              }}
              className="bg-transparent text-xs font-medium text-emerald-50 focus:outline-none cursor-pointer"
            >
              {VILLAGE_PRESETS.map((v) => (
                <option key={v.id} value={v.id} className="bg-[#071A13]">
                  {v.name} ({v.cell})
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-1 rounded-xl border border-[#1E3A2F] bg-[#04120D]/80 p-1">
            {CROPS.map((c) => (
              <button
                key={c}
                onClick={() => setCrop(c)}
                className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                  crop === c
                    ? 'bg-emerald-500 text-[#04120D] font-semibold'
                    : 'text-emerald-100/70 hover:text-emerald-100'
                }`}
              >
                {c}
              </button>
            ))}
          </div>
        </div>
      </section>

      {error ? (
        <div className="glass-panel rounded-2xl border border-rose-400/40 bg-rose-950/40 p-6 flex items-start gap-3">
          <AlertTriangle className="h-5 w-5 text-rose-400 shrink-0 mt-0.5" />
          <div>
            <h2 className="font-display text-base font-semibold text-rose-100">
              Backend connection error
            </h2>
            <p className="mt-1 text-sm text-rose-200/85">{error}</p>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          {/* Weather-Linked Preventive Risk Card */}
          <motion.section
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            className="glass-panel rounded-2xl p-6 space-y-5 lg:col-span-5"
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2 text-xs font-medium text-emerald-300">
                  <CloudRain className="h-3.5 w-3.5" />
                  <span>Weather &amp; nearby outbreak risk</span>
                </div>
                <h2 className="mt-1 font-display text-xl font-bold text-emerald-50">
                  {crop} Preventive Risk
                </h2>
              </div>
              {riskSupported && risk && (
                <span
                  className={`rounded-full border px-3 py-1 text-xs font-semibold ${riskBadgeStyle}`}
                >
                  {risk.level} Risk
                </span>
              )}
            </div>

            {!riskSupported ? (
              <div className="rounded-xl border border-[#1E3A2F] bg-[#04120D]/70 p-5 text-center space-y-1.5">
                <p className="font-display text-sm font-semibold text-emerald-100">
                  Risk data unavailable
                </p>
                <p className="text-xs text-emerald-200/65">
                  Weather-based risk calculation for Paddy is not supported by the backend yet.
                </p>
              </div>
            ) : loading || !risk ? (
              <p className="text-sm text-emerald-200/60">Checking forecast and nearby outbreaks...</p>
            ) : (
              <>
                <div>
                  <div className="mb-1.5 flex items-center justify-between text-xs">
                    <span className="text-emerald-200/75">Combined risk index</span>
                    <span className="font-mono font-semibold text-emerald-50">
                      {Math.round(risk.score * 100)} / 100
                    </span>
                  </div>
                  <div className="h-2.5 w-full overflow-hidden rounded-full bg-[#04120D]">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${Math.round(risk.score * 100)}%` }}
                      transition={{ duration: 0.6 }}
                      className={`h-full rounded-full ${riskBarColor}`}
                    />
                  </div>
                </div>

                <div className="space-y-2">
                  <p className="flex items-center gap-1.5 text-xs font-medium text-emerald-300">
                    <ThermometerSun className="h-3.5 w-3.5" />
                    <span>Why this risk level</span>
                  </p>
                  <ul className="space-y-2">
                    {risk.reasons.map((r, i) => (
                      <li
                        key={i}
                        className="rounded-xl border border-[#1E3A2F] bg-[#04120D]/75 px-3.5 py-2.5 text-xs leading-relaxed text-emerald-100/85"
                      >
                        {r}
                      </li>
                    ))}
                  </ul>
                </div>
              </>
            )}
          </motion.section>

          {/* Active Verified Farmer Alerts Feed */}
          <motion.section
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.08 }}
            className="glass-panel rounded-2xl p-6 space-y-4 lg:col-span-7"
          >
            <div className="flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2 text-xs font-medium text-emerald-300">
                  <BellRing className="h-3.5 w-3.5" />
                  <span>5 km radius verified feed · Cell {selectedVillage.cell}</span>
                </div>
                <h2 className="mt-1 font-display text-xl font-bold text-emerald-50">
                  Active Officer-Confirmed Alerts
                </h2>
              </div>
              <span className="rounded-full border border-[#1E3A2F] bg-[#04120D]/80 px-3 py-1 text-xs text-emerald-200">
                {alerts.length} Active
              </span>
            </div>

            {loading ? (
              <p className="text-sm text-emerald-200/60">Loading alerts...</p>
            ) : alerts.length === 0 ? (
              <div className="rounded-2xl border border-[#1E3A2F] bg-[#04120D]/70 p-8 text-center">
                <ShieldCheck className="mx-auto h-9 w-9 text-emerald-400/70" />
                <p className="mt-2 font-display text-base font-semibold text-emerald-50">
                  No verified outbreaks within 5 km of {selectedVillage.name}
                </p>
                <p className="mt-1 text-xs text-emerald-200/65">{selectedVillage.note}</p>
              </div>
            ) : (
              <div className="space-y-3">
                {alerts.map((alert) => {
                  const { full } = formatDiseaseName(alert.disease);
                  return (
                    <div
                      key={alert.cluster_id}
                      className="rounded-2xl border border-rose-400/25 bg-rose-950/20 p-4 space-y-2"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <ShieldAlert className="h-4 w-4 text-rose-400" />
                          <span className="font-display text-base font-semibold text-emerald-50">
                            {full}
                          </span>
                          {alert.simulated && (
                            <span className="inline-flex items-center gap-1 rounded-full border border-amber-400/40 bg-amber-500/15 px-2 py-0.5 text-[11px] font-medium text-amber-300">
                              <FlaskConical className="h-2.5 w-2.5" />
                              Simulated
                            </span>
                          )}
                        </div>
                        <span className="font-mono text-xs text-rose-300">
                          {alert.distance_km} km away
                        </span>
                      </div>
                      <p className="text-xs leading-relaxed text-emerald-100/85">{alert.message}</p>
                      <div className="flex items-center justify-between text-xs text-emerald-200/60">
                        <span className="flex items-center gap-1">
                          <Sprout className="h-3 w-3 text-emerald-400" />
                          {alert.n_farmers} farmers affected
                        </span>
                        <span>Confirmed {formatRelativeTime(alert.confirmed_at)}</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </motion.section>
        </div>
      )}
    </div>
  );
};
