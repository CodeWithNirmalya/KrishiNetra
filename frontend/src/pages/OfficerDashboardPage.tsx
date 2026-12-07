import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import {
  Activity,
  AlertTriangle,
  BellRing,
  CheckCircle2,
  Clock,
  FlaskConical,
  Radar,
  RefreshCw,
  Search,
  ShieldAlert,
  ShieldCheck,
  Users,
  XCircle,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { fetchClusters, runClustering, verifyCluster } from '../api/client';
import { Cluster, ClusterStatus } from '../api/types';
import { formatDiseaseName, formatRelativeTime } from '../utils/format';
import { ClusterMap } from '../components/map/ClusterMap';
import { AnimatedCounter } from '../components/ui/AnimatedCounter';

type FilterTab = 'pending' | 'confirmed' | 'dismissed' | 'all';

export const OfficerDashboardPage: React.FC = () => {
  const { isDemo, token, officerName, logout } = useAuth();
  const [clusters, setClusters] = useState<Cluster[]>([]);
  const [filter, setFilter] = useState<FilterTab>('pending');
  const [search, setSearch] = useState('');
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [runningCluster, setRunningCluster] = useState(false);
  const [verifyingId, setVerifyingId] = useState<number | null>(null);
  const [notificationsSentThisSession, setNotificationsSentThisSession] = useState(0);
  const [toast, setToast] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  const showToast = (type: 'success' | 'error', message: string) => {
    setToast({ type, message });
    setTimeout(() => setToast(null), 4500);
  };

  const loadClusters = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchClusters(isDemo, token);
      setClusters(data);
      setSelectedId((prev) => {
        if (prev && data.some((c) => c.id === prev)) return prev;
        const firstPending = data.find((c) => c.status === 'pending');
        return firstPending?.id ?? data[0]?.id ?? null;
      });
    } catch (err) {
      const status = (err as Error & { status?: number })?.status;
      if (status === 401) {
        showToast('error', 'Session expired. Please sign in again.');
        logout();
      } else {
        const msg = err instanceof Error ? err.message : 'Failed to load clusters';
        const friendly =
          msg.includes('Failed to fetch') || msg.includes('500') || msg.includes('502')
            ? 'Cannot reach the backend server. Start the backend on port 8000 or switch to Demo mode.'
            : msg;
        setError(friendly);
        setClusters([]);
      }
    } finally {
      setLoading(false);
    }
  }, [isDemo, token, logout]);

  useEffect(() => {
    loadClusters();
  }, [loadClusters]);

  const handleRunClustering = async () => {
    setRunningCluster(true);
    try {
      const res = await runClustering(isDemo, token);
      await loadClusters();
      showToast(
        'success',
        `Outbreak grouping complete: ${res.created.length} new group(s), ${res.updated.length} updated.`
      );
    } catch (err) {
      showToast('error', err instanceof Error ? err.message : 'Clustering run failed');
    } finally {
      setRunningCluster(false);
    }
  };

  const handleVerify = async (clusterId: number, decision: 'confirm' | 'dismiss') => {
    setVerifyingId(clusterId);
    try {
      const res = await verifyCluster(isDemo, token, clusterId, decision, officerName || undefined);
      if (!isDemo && decision === 'confirm' && res.notified > 0) {
        setNotificationsSentThisSession((prev) => prev + res.notified);
      }
      await loadClusters();
      if (decision === 'confirm') {
        showToast('success', isDemo
          ? `Demo: Outbreak #${clusterId} confirmed. No real notifications were sent.`
          : `Outbreak #${clusterId} confirmed. ${res.notified} farmer subscription(s) notified inside 5 km.`
        );
      } else {
        showToast('success', `Cluster #${clusterId} dismissed as a false alarm.`);
      }
    } catch (err) {
      showToast('error', err instanceof Error ? err.message : 'Verification failed');
    } finally {
      setVerifyingId(null);
    }
  };

  const counts = useMemo(() => {
    const pending = clusters.filter((c) => c.status === 'pending').length;
    const confirmed = clusters.filter((c) => c.status === 'confirmed').length;
    const dismissed = clusters.filter((c) => c.status === 'dismissed').length;
    const decided = confirmed + dismissed;
    const falseAlarmRate = decided > 0 ? Math.round((dismissed / decided) * 100) : 0;
    return { pending, confirmed, dismissed, falseAlarmRate };
  }, [clusters]);

  const filteredClusters = useMemo(() => {
    return clusters.filter((c) => {
      const matchesTab = filter === 'all' || c.status === filter;
      const q = search.trim().toLowerCase();
      const matchesQuery =
        !q || c.disease.toLowerCase().includes(q) || c.crop.toLowerCase().includes(q) || String(c.id).includes(q);
      return matchesTab && matchesQuery;
    });
  }, [clusters, filter, search]);

  const selectedCluster = useMemo(
    () => clusters.find((c) => c.id === selectedId) || filteredClusters[0] || null,
    [clusters, selectedId, filteredClusters]
  );

  const kpiCards = [
    {
      label: 'Pending Review',
      value: counts.pending,
      sub: 'Awaiting officer verification',
      icon: Clock,
      accent: 'text-amber-300 border-amber-400/25 bg-amber-500/10',
    },
    {
      label: 'Confirmed Outbreaks',
      value: counts.confirmed,
      sub: 'Active 5 km farmer alerts',
      icon: ShieldAlert,
      accent: 'text-rose-300 border-rose-400/25 bg-rose-500/10',
    },
    {
      label: 'Dismissed · False-Alarm',
      value: `${counts.dismissed} (${counts.falseAlarmRate}%)`,
      sub: 'Dismissed as false alarms',
      icon: XCircle,
      accent: 'text-slate-300 border-slate-400/25 bg-slate-500/10',
    },
    {
      label: 'Notifications Sent This Dashboard Session',
      value: notificationsSentThisSession,
      sub: isDemo
        ? 'Demo mode: no real notifications are sent'
        : 'Successful push sends from confirmations during this visit',
      icon: BellRing,
      accent: 'text-emerald-300 border-emerald-400/30 bg-emerald-500/10',
    },
  ];

  return (
    <div className="space-y-6">
      {/* Toast Notification */}
      <AnimatePresence>
        {toast && (
          <motion.div
            initial={{ opacity: 0, y: -16 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -16 }}
            className={`fixed right-5 top-28 z-[60] flex items-center gap-2.5 rounded-xl border px-4 py-3 text-xs font-medium shadow-2xl ${
              toast.type === 'success'
                ? 'border-emerald-400/40 bg-[#071A13]/95 text-emerald-100'
                : 'border-rose-400/40 bg-rose-950/95 text-rose-100'
            }`}
          >
            {toast.type === 'success' ? (
              <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />
            ) : (
              <AlertTriangle className="h-4 w-4 text-rose-400 shrink-0" />
            )}
            <span>{toast.message}</span>
          </motion.div>
        )}
      </AnimatePresence>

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
            onClick={loadClusters}
            className="flex items-center gap-2 rounded-lg border border-rose-400/40 bg-rose-500/15 px-4 py-2 text-xs font-medium text-rose-100 transition hover:bg-rose-500/25"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            <span>Retry</span>
          </button>
        </div>
      ) : (
        <>
      {/* Top KPI Strip */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {kpiCards.map((kpi, idx) => {
          const Icon = kpi.icon;
          return (
            <motion.div
              key={kpi.label}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: idx * 0.06, duration: 0.3 }}
              className="glass-panel glass-panel-hover rounded-2xl p-5"
            >
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-xs font-medium text-emerald-200/75">
                    {kpi.label}
                  </p>
                  <p className="mt-2 font-display text-2xl font-bold text-emerald-50">
                    {typeof kpi.value === 'number' ? <AnimatedCounter value={kpi.value} /> : kpi.value}
                  </p>
                </div>
                <div className={`rounded-xl border p-2.5 ${kpi.accent}`}>
                  <Icon className="h-5 w-5" />
                </div>
              </div>
              <p className="mt-2 text-xs text-emerald-100/60">{kpi.sub}</p>
            </motion.div>
          );
        })}
      </section>

      {/* Toolbar: Filter Tabs + Search + Run Clustering */}
      <section className="glass-panel flex flex-wrap items-center justify-between gap-3 rounded-2xl p-3.5">
        <div className="flex flex-wrap items-center gap-1.5">
          {(['pending', 'confirmed', 'dismissed', 'all'] as FilterTab[]).map((tab) => {
            const active = filter === tab;
            return (
              <button
                key={tab}
                onClick={() => setFilter(tab)}
                className={`relative rounded-lg px-3.5 py-1.5 text-xs font-medium capitalize transition-colors ${
                  active
                    ? 'text-[#04120D] font-semibold'
                    : 'text-emerald-100/70 hover:text-emerald-100'
                }`}
              >
                {active && (
                  <motion.span
                    layoutId="filter-pill"
                    transition={{ type: 'spring', stiffness: 360, damping: 30 }}
                    className="absolute inset-0 rounded-lg bg-emerald-500 shadow-emerald-glow"
                  />
                )}
                <span className="relative z-10">
                  {tab} (
                  {tab === 'all'
                    ? clusters.length
                    : clusters.filter((c) => c.status === tab).length}
                  )
                </span>
              </button>
            );
          })}
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-emerald-300/60" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter disease or crop..."
              className="rounded-lg border border-emerald-300/20 bg-[#04120D]/90 py-1.5 pl-8 pr-3 text-xs text-emerald-50 placeholder-emerald-200/40 focus:border-emerald-400 focus:outline-none"
            />
          </div>

          <button
            onClick={handleRunClustering}
            disabled={runningCluster}
            className="flex items-center gap-2 rounded-lg border border-emerald-400/40 bg-emerald-500/15 px-3.5 py-1.5 text-xs font-semibold text-emerald-200 transition hover:bg-emerald-500/25 disabled:opacity-50"
          >
            <Radar className={`h-3.5 w-3.5 ${runningCluster ? 'animate-spin' : ''}`} />
            <span>{runningCluster ? 'Grouping reports...' : 'Group nearby reports'}</span>
          </button>

          <button
            onClick={loadClusters}
            title="Refresh queue"
            className="rounded-lg border border-emerald-300/15 bg-[#04120D]/80 p-1.5 text-emerald-200/75 transition hover:border-emerald-400/40 hover:text-emerald-100"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </section>

      {/* Reactive Split-Screen Workspace: Left Queue + Right Sticky Inspector */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Left: Scrollable Cluster Queue */}
        <div className="space-y-3 lg:col-span-5">
          {loading ? (
            <div className="glass-panel rounded-2xl p-8 text-center text-sm text-emerald-200/60">
              Loading outbreak clusters...
            </div>
          ) : filteredClusters.length === 0 ? (
            <div className="glass-panel rounded-2xl p-8 text-center">
              <ShieldCheck className="mx-auto h-8 w-8 text-emerald-400/60" />
              <p className="mt-2 font-display text-base font-semibold text-emerald-50">
                No {filter !== 'all' ? filter : ''} clusters found
              </p>
              <p className="mt-1 text-xs text-emerald-200/60">
                Try grouping nearby reports or switching filter tabs.
              </p>
            </div>
          ) : (
            filteredClusters.map((cluster, idx) => {
              const { crop, disease } = formatDiseaseName(cluster.disease);
              const isSelected = selectedCluster?.id === cluster.id;
              const hasSeverity = cluster.avg_severity != null && cluster.avg_severity > 0;
              const severityPct = hasSeverity ? Math.round(cluster.avg_severity * 100) : 0;
              const severityColor =
                severityPct >= 60 ? 'bg-rose-500' : severityPct >= 40 ? 'bg-amber-400' : 'bg-emerald-400';

              return (
                <motion.button
                  key={cluster.id}
                  type="button"
                  onClick={() => setSelectedId(cluster.id)}
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: idx * 0.04 }}
                  className={`w-full text-left glass-panel rounded-2xl p-4 transition-all ${
                    isSelected
                      ? 'border-emerald-400/70 bg-emerald-950/40 shadow-emerald-glow'
                      : 'hover:border-emerald-300/35'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="font-mono text-[11px] font-semibold text-emerald-300">
                          #{cluster.id}
                        </span>
                        <span className="rounded-full border border-emerald-300/20 bg-[#04120D]/80 px-2 py-0.5 text-[10px] font-medium text-emerald-200">
                          {crop}
                        </span>
                        {cluster.simulated && (
                          <span className="inline-flex items-center gap-1 rounded-full border border-amber-400/35 bg-amber-500/15 px-2 py-0.5 text-[11px] font-medium text-amber-300">
                            <FlaskConical className="h-2.5 w-2.5" />
                            Simulated
                          </span>
                        )}
                      </div>
                      <h3 className="mt-1.5 font-display text-base font-semibold text-emerald-50">
                        {disease}
                      </h3>
                    </div>

                    <StatusPill status={cluster.status} />
                  </div>

                  {/* Severity Bar */}
                  <div className="mt-3">
                    <div className="mb-1 flex items-center justify-between text-[11px]">
                      <span className="text-emerald-200/70">Avg. infected severity</span>
                      <span className="font-mono font-semibold text-emerald-100">
                        {hasSeverity ? `${severityPct}%` : 'Not measured'}
                      </span>
                    </div>
                    {hasSeverity && (
                      <div className="h-1.5 w-full overflow-hidden rounded-full bg-[#04120D]">
                        <div
                          className={`h-full rounded-full transition-all duration-500 ${severityColor}`}
                          style={{ width: `${severityPct}%` }}
                        />
                      </div>
                    )}
                  </div>

                  <div className="mt-3 flex items-center justify-between text-xs text-emerald-200/70">
                    <span className="flex items-center gap-1.5">
                      <Users className="h-3.5 w-3.5 text-emerald-400" />
                      {cluster.n_farmers} farmers · {cluster.n_cases} cases
                    </span>
                    <span className="font-mono text-[11px]">{formatRelativeTime(cluster.last_case_at)}</span>
                  </div>
                </motion.button>
              );
            })
          )}
        </div>

        {/* Right: Sticky Reactive Inspector Panel */}
        <div className="lg:col-span-7">
          <div className="lg:sticky lg:top-24">
            <AnimatePresence mode="wait">
              {selectedCluster ? (
                <motion.div
                  key={selectedCluster.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -10 }}
                  transition={{ duration: 0.25 }}
                  className="glass-panel rounded-2xl p-6 space-y-5"
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-medium text-emerald-300">
                          Outbreak #{selectedCluster.id}
                        </span>
                        {selectedCluster.simulated && (
                          <span className="rounded-full border border-amber-400/40 bg-amber-500/15 px-2.5 py-0.5 text-[11px] font-medium text-amber-300">
                            Simulated data
                          </span>
                        )}
                      </div>
                      <h2 className="mt-1 font-display text-2xl font-bold text-emerald-50">
                        {formatDiseaseName(selectedCluster.disease).full}
                      </h2>
                    </div>
                    <StatusPill status={selectedCluster.status} />
                  </div>

                  {/* Embedded Interactive Leaflet Preview */}
                  <ClusterMap
                    clusters={clusters}
                    selectedCluster={selectedCluster}
                    onSelectCluster={(c) => setSelectedId(c.id)}
                    heightClass="h-64"
                    zoom={12}
                  />

                  {/* Telemetry Metadata Grid */}
                  <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                    <MetricBox label="Distinct Farmers" value={String(selectedCluster.n_farmers)} />
                    <MetricBox label="Total Detections" value={String(selectedCluster.n_cases)} />
                    <MetricBox
                      label="Cluster Radius"
                      value={`${selectedCluster.radius_km.toFixed(1)} km`}
                    />
                    <MetricBox
                      label="Avg severity"
                      value={
                        selectedCluster.avg_severity != null && selectedCluster.avg_severity > 0
                          ? `${Math.round(selectedCluster.avg_severity * 100)}%`
                          : 'Not measured'
                      }
                    />
                  </div>

                  <div className="rounded-xl border border-[#1E3A2F] bg-[#04120D]/70 p-3.5 text-xs text-emerald-100/80 space-y-1">
                    <div className="flex items-center gap-2 text-xs font-medium text-emerald-300">
                      <Activity className="h-3.5 w-3.5" />
                      <span>Outbreak details</span>
                    </div>
                    <p>
                      Grid Epicentre:{' '}
                      <span className="font-mono text-emerald-200">
                        {selectedCluster.lat.toFixed(4)}, {selectedCluster.lon.toFixed(4)}
                      </span>{' '}
                      · Detection IDs:{' '}
                      <span className="font-mono text-emerald-200">
                        [{selectedCluster.detection_ids.join(', ')}]
                      </span>
                    </p>
                    {selectedCluster.reviewed_by && (
                      <p className="text-emerald-200/70">
                        Reviewed by <span className="font-semibold">{selectedCluster.reviewed_by}</span>{' '}
                        ({formatRelativeTime(selectedCluster.reviewed_at)})
                      </p>
                    )}
                  </div>

                  {/* Officer Decision Controls */}
                  {selectedCluster.status === 'pending' ? (
                    <div className="flex flex-col gap-3 pt-1 sm:flex-row">
                      <button
                        type="button"
                        disabled={verifyingId === selectedCluster.id}
                        onClick={() => handleVerify(selectedCluster.id, 'confirm')}
                        className="flex flex-1 items-center justify-center gap-2 rounded-xl bg-emerald-500 px-4 py-3 text-sm font-semibold text-[#04120D] shadow-emerald-glow transition hover:bg-emerald-400 disabled:opacity-50"
                      >
                        <CheckCircle2 className="h-4 w-4" />
                        <span>
                          {verifyingId === selectedCluster.id
                            ? 'Authorising...'
                            : 'Confirm & Authorise Alert'}
                        </span>
                      </button>

                      <button
                        type="button"
                        disabled={verifyingId === selectedCluster.id}
                        onClick={() => handleVerify(selectedCluster.id, 'dismiss')}
                        className="flex items-center justify-center gap-2 rounded-xl border border-rose-400/35 bg-rose-500/10 px-4 py-3 text-sm font-medium text-rose-200 transition hover:bg-rose-500/20 disabled:opacity-50"
                      >
                        <XCircle className="h-4 w-4" />
                        <span>Dismiss Cluster</span>
                      </button>
                    </div>
                  ) : (
                    <div className="rounded-xl border border-emerald-300/15 bg-emerald-950/30 p-3 text-center font-mono text-xs text-emerald-200/75">
                      Decision recorded ({selectedCluster.status.toUpperCase()}). Alerts are locked once verified.
                    </div>
                  )}
                </motion.div>
              ) : (
                <div className="glass-panel rounded-2xl p-12 text-center text-sm text-emerald-200/60">
                  Select an outbreak cluster from the queue to inspect its map footprint and verify it.
                </div>
              )}
            </AnimatePresence>
          </div>
        </div>
      </section>
        </>
      )}
    </div>
  );
};

const StatusPill: React.FC<{ status: ClusterStatus }> = ({ status }) => {
  const styles: Record<ClusterStatus, string> = {
    pending: 'border-amber-400/40 bg-amber-500/15 text-amber-300',
    confirmed: 'border-rose-400/40 bg-rose-500/15 text-rose-300',
    dismissed: 'border-slate-400/40 bg-slate-500/15 text-slate-300',
  };
  return (
    <span
      className={`rounded-full border px-2.5 py-0.5 text-[11px] font-medium capitalize ${styles[status]}`}
    >
      {status}
    </span>
  );
};

const MetricBox: React.FC<{ label: string; value: string }> = ({ label, value }) => (
  <div className="rounded-xl border border-[#1E3A2F] bg-[#04120D]/80 p-3">
    <p className="text-[11px] text-emerald-200/70">{label}</p>
    <p className="mt-1 font-display text-lg font-bold text-emerald-50">{value}</p>
  </div>
);
