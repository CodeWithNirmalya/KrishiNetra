export function formatDiseaseName(raw: string): { crop: string; disease: string; full: string } {
  const [cropPart, diseasePart] = raw.split('___');
  const crop = (cropPart || '').replace(/_/g, ' ').trim();
  const disease = (diseasePart || raw).replace(/_/g, ' ').trim();
  return {
    crop: crop || 'Crop',
    disease,
    full: diseasePart ? `${crop} — ${disease}` : disease,
  };
}

export function formatRelativeTime(iso?: string | null): string {
  if (!iso) return 'Just now';
  const date = new Date(iso);
  const diffMs = Date.now() - date.getTime();
  const mins = Math.floor(diffMs / 60000);
  if (mins < 1) return 'Just now';
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  const days = Math.floor(hrs / 24);
  return `${days}d ago`;
}

export function latLonToCell(lat: number, lon: number): string {
  const i = Math.floor(lat / 0.01);
  const j = Math.floor(lon / 0.01);
  return `${i}_${j}`;
}

export function haversineKm(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const R = 6371.0088;
  const toRad = (deg: number) => (deg * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLon = toRad(lon2 - lon1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(a));
}
