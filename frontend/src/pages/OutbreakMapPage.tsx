import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { motion } from 'framer-motion';
import { AlertTriangle, Compass, FlaskConical, Layers, MapPin, RefreshCw, Users } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { fetchClusters } from '../api/client';
import { Cluster, ClusterStatus } from '../api/types';
import { formatDiseaseName, formatRelativeTime } from '../utils/format';
import { ClusterMap } from '../components/map/ClusterMap';

export const OutbreakMapPage: React.FC = () => {
  const { isDemo, token, selectedVillage } = useAuth();
  const [clusters, setClusters] = useState<Cluster[]>([]);
  const [statusFilter, setStatusFilter] = useState<ClusterStatus | 'all'>('all');
  const [selected, setSelected] = useState<Cluster | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadMapClusters = useCallback(() => {
    setLoading(true);
    setError(null);
    fetchClusters(isDemo, token)
      .then((data) => {
        setClusters(data);
        setSelected((prev) => prev || data[0] || null);
      })
      .catch((err) => {
        setClusters([]);
        setSelected(null);
        const msg = err instanceof Error ? err.message : 'Unable to load outbreak map.';
        setError(
          msg.includes('Failed to fetch') || msg.includes('500') || msg.includes('502')
            ? 'Cannot reach the backend server. Start the backend on port 8000 or switch to Demo mode.'
            : msg
        );
      })
      .finally(() => setLoading(false));
  }, [isDemo, token]);

  useEffect(() => {
    loadMapClusters();
  }, [loadMapClusters]);

  const visibleClusters = useMemo(
    () => (statusFilter === 'all' ? clusters : clusters.filter((c) => c.status === statusFilter)),
    [clusters, statusFilter]
  );

  return (
    <div className="space-y-5">
      {/* Header & Layer Controls */}
      <div className="glass-panel flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4">
        <div>
          <div className="flex items-center gap-2 text-xs font-medium text-emerald-300">
            <Compass className="h-3.5 w-3.5" />
            <span>Regional outbreak map · 5 km alert radius</span>
          </div>
          <h1 className="mt-1 font-display text-xl font-bold text-emerald-50">
            Regional Crop Disease Map
          </h1>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Layers className="h-4 w-4 text-emerald-300/70 mr-1" />
          {(['all', 'pending', 'confirmed', 'dismissed'] as const).map((st) => (
            <button
              key={st}
              onClick={() => setStatusFilter(st)}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium capitalize transition ${
                statusFilter === st
                  ? 'bg-emerald-500 text-[#04120D] font-semibold'
                  : 'border border-[#1E3A2F] bg-[#04120D]/70 text-emerald-200/75 hover:border-emerald-400/40'
              }`}
            >
              {st}
            </button>
          ))}
        </div>
      </div>

      {error ? (
        <div className="glass-panel rounded-2xl border border-rose-400/40 bg-rose-950/40 p-6 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-start gap-3">
            <AlertTriangle className="h-5 w-5 text-rose-400 shrink-0 mt-0.5" />
            <div>
              <h2 className="font-display text-base font-semibold text-rose-100">
                Backend connection error
              </h2>
              <p className="mt-1 text-sm text-rose-200/85">{error}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={loadMapClusters}
            className="flex items-center gap-2 rounded-lg border border-rose-400/40 bg-rose-500/15 px-4 py-2 text-xs font-medium text-rose-100 transition hover:bg-rose-500/25"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            <span>Retry</span>
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          <div className="lg:col-span-8">
            {loading ? (
              <div className="glass-panel flex h-[520px] items-center justify-center rounded-2xl text-sm text-emerald-200/60">
                Loading outbreak map...
              </div>
            ) : (
              <ClusterMap
                clusters={visibleClusters}
                selectedCluster={selected}
                onSelectCluster={setSelected}
                villageCenter={[selectedVillage.lat, selectedVillage.lon]}
                heightClass="h-[520px]"
                zoom={11}
              />
            )}
          </div>

          <div className="space-y-4 lg:col-span-4">
            <div className="glass-panel rounded-2xl p-5">
              <div className="flex items-center gap-2 text-xs font-medium text-emerald-300">
                <MapPin className="h-3.5 w-3.5" />
                <span>Active village reference</span>
              </div>
              <h2 className="mt-1.5 font-display text-lg font-bold text-emerald-50">
                {selectedVillage.name}
              </h2>
              <p className="text-xs text-emerald-200/70">{selectedVillage.district}</p>
              <p className="mt-2 font-mono text-[11px] text-emerald-300/80">
                Cell: {selectedVillage.cell} · {selectedVillage.note}
              </p>
            </div>

            {selected && (
              <motion.div
                key={selected.id}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                className="glass-panel rounded-2xl p-5 space-y-3"
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs text-emerald-300">Cluster #{selected.id}</span>
                  {selected.simulated && (
                    <span className="inline-flex items-center gap-1 rounded-full border border-amber-400/40 bg-amber-500/15 px-2 py-0.5 text-[11px] font-medium text-amber-300">
                      <FlaskConical className="h-2.5 w-2.5" />
                      Simulated
                    </span>
                  )}
                </div>
                <h3 className="font-display text-lg font-bold text-emerald-50">
                  {formatDiseaseName(selected.disease).full}
                </h3>
                <div className="grid grid-cols-2 gap-2.5 text-xs">
                  <div className="rounded-lg border border-[#1E3A2F] bg-[#04120D]/80 p-2.5">
                    <span className="text-emerald-200/60">Farmers</span>
                    <p className="mt-0.5 flex items-center gap-1 font-semibold text-emerald-50">
                      <Users className="h-3.5 w-3.5 text-emerald-400" />
                      {selected.n_farmers} ({selected.n_cases} cases)
                    </p>
                  </div>
                  <div className="rounded-lg border border-[#1E3A2F] bg-[#04120D]/80 p-2.5">
                    <span className="text-emerald-200/60">Severity</span>
                    <p className="mt-0.5 font-mono font-semibold text-emerald-50">
                      {selected.avg_severity != null && selected.avg_severity > 0
                        ? `${Math.round(selected.avg_severity * 100)}%`
                        : 'Not measured'}
                    </p>
                  </div>
                </div>
                <p className="text-xs text-emerald-200/65">
                  Status: {selected.status} · Updated {formatRelativeTime(selected.last_case_at)}
                </p>
              </motion.div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
