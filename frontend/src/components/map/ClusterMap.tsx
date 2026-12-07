import React, { useEffect } from 'react';
import { Circle, CircleMarker, MapContainer, Popup, TileLayer, useMap } from 'react-leaflet';
import { Cluster } from '../../api/types';
import { formatDiseaseName, formatRelativeTime } from '../../utils/format';

interface MapFlyToProps {
  center: [number, number];
  zoom: number;
}

const MapFlyTo: React.FC<MapFlyToProps> = ({ center, zoom }) => {
  const map = useMap();
  useEffect(() => {
    map.flyTo(center, zoom, { duration: 0.75 });
  }, [center[0], center[1], zoom, map]);
  return null;
};

interface ClusterMapProps {
  clusters: Cluster[];
  selectedCluster: Cluster | null;
  onSelectCluster?: (cluster: Cluster) => void;
  villageCenter?: [number, number];
  heightClass?: string;
  zoom?: number;
}

const STATUS_COLORS: Record<Cluster['status'], string> = {
  pending: '#F59E0B',
  confirmed: '#EF4444',
  dismissed: '#64748B',
};

export const ClusterMap: React.FC<ClusterMapProps> = ({
  clusters,
  selectedCluster,
  onSelectCluster,
  villageCenter,
  heightClass = 'h-64',
  zoom = 12,
}) => {
  const center: [number, number] = selectedCluster
    ? [selectedCluster.lat, selectedCluster.lon]
    : villageCenter || [13.1439, 79.9089];

  return (
    <div className={`relative w-full overflow-hidden rounded-xl border border-[#1E3A2F] ${heightClass}`}>
      <MapContainer
        center={center}
        zoom={zoom}
        scrollWheelZoom={false}
        className="h-full w-full z-0"
      >
        <TileLayer
          attribution="&copy; OpenStreetMap contributors"
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <MapFlyTo center={center} zoom={zoom} />

        {/* Selected village reference pin if provided */}
        {villageCenter && (
          <CircleMarker
            center={villageCenter}
            radius={6}
            pathOptions={{
              color: '#34D399',
              fillColor: '#10B981',
              fillOpacity: 0.9,
              weight: 2,
            }}
          >
            <Popup>
              <div className="text-xs">
                <p className="font-semibold text-emerald-300">Selected Village Cell</p>
                <p className="font-mono text-[11px] text-emerald-100/80">
                  {villageCenter[0].toFixed(4)}, {villageCenter[1].toFixed(4)}
                </p>
              </div>
            </Popup>
          </CircleMarker>
        )}

        {clusters.map((cluster) => {
          const isSelected = selectedCluster?.id === cluster.id;
          const color = STATUS_COLORS[cluster.status];
          const { full } = formatDiseaseName(cluster.disease);

          return (
            <React.Fragment key={cluster.id}>
              {/* 5 km Farmer Alert Radius */}
              {(isSelected || cluster.status === 'confirmed') && (
                <Circle
                  center={[cluster.lat, cluster.lon]}
                  radius={5000}
                  pathOptions={{
                    color,
                    weight: isSelected ? 2 : 1,
                    dashArray: cluster.status === 'pending' ? '6 6' : undefined,
                    fillColor: color,
                    fillOpacity: isSelected ? 0.14 : 0.06,
                  }}
                />
              )}

              {/* Cluster Epicentre Marker */}
              <CircleMarker
                center={[cluster.lat, cluster.lon]}
                radius={isSelected ? 11 : 8}
                eventHandlers={{
                  click: () => onSelectCluster?.(cluster),
                }}
                pathOptions={{
                  color: isSelected ? '#F0FDF4' : color,
                  weight: isSelected ? 2.5 : 1.5,
                  fillColor: color,
                  fillOpacity: 0.85,
                }}
              >
                <Popup>
                  <div className="min-w-[190px] space-y-1.5 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[11px] font-medium text-emerald-300">
                        Cluster #{cluster.id}
                      </span>
                      {cluster.simulated && (
                        <span className="rounded bg-amber-500/20 px-1.5 py-0.5 text-[10px] font-medium text-amber-300">
                          Simulated
                        </span>
                      )}
                    </div>
                    <p className="font-semibold text-emerald-50">{full}</p>
                    <p className="text-emerald-100/75">
                      {cluster.n_farmers} farmers · {cluster.n_cases} cases ·{' '}
                      {cluster.avg_severity != null && cluster.avg_severity > 0
                        ? `${Math.round(cluster.avg_severity * 100)}% severity`
                        : 'Severity: Not measured'}
                    </p>
                    <p className="text-[11px] text-emerald-200/60">
                      Status: {cluster.status} · {formatRelativeTime(cluster.last_case_at)}
                    </p>
                  </div>
                </Popup>
              </CircleMarker>
            </React.Fragment>
          );
        })}
      </MapContainer>

      {/* Map Legend Overlay */}
      <div className="pointer-events-none absolute bottom-2.5 left-2.5 z-[400] flex flex-wrap items-center gap-2 rounded-lg border border-emerald-300/20 bg-[#04120D]/85 px-2.5 py-1.5 backdrop-blur-md text-[10px] font-mono">
        <span className="flex items-center gap-1 text-amber-300">
          <span className="h-2 w-2 rounded-full bg-amber-400" /> Pending
        </span>
        <span className="flex items-center gap-1 text-rose-300">
          <span className="h-2 w-2 rounded-full bg-rose-500" /> Confirmed
        </span>
        <span className="flex items-center gap-1 text-slate-300">
          <span className="h-2 w-2 rounded-full bg-slate-500" /> Dismissed
        </span>
        <span className="text-emerald-200/60">· 5 km alert ring</span>
      </div>
    </div>
  );
};
