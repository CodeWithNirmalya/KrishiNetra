import { AlertItem, Cluster, ClusterRunResult, RiskResponse, VerifyResult, VillagePreset } from './types';
import { formatDiseaseName, haversineKm } from '../utils/format';

export const VILLAGE_PRESETS: VillagePreset[] = [
  {
    id: 'farmer-a',
    name: 'Tiruvallur East (Farmer A)',
    district: 'Tiruvallur · ~1 km cell',
    cell: '1308_8027',
    lat: 13.0827,
    lon: 80.2707,
    note: 'Primary demo cluster epicentre (within 5 km radius)',
  },
  {
    id: 'farmer-b',
    name: 'Poonamallee North (Farmer B)',
    district: 'Tiruvallur · ~2 km east',
    cell: '1308_8029',
    lat: 13.0827,
    lon: 80.2892,
    note: '2 km from Farmer A — receives confirmed alert',
  },
  {
    id: 'kanchipuram',
    name: 'Kanchipuram Paddy Belt',
    district: 'Kanchipuram · South-West',
    cell: '1283_7970',
    lat: 12.8342,
    lon: 79.7036,
    note: 'Rice Blast & Bacterial Blight monitoring zone',
  },
  {
    id: 'farmer-c',
    name: 'Gummidipoondi Far (Farmer C)',
    district: 'Tiruvallur · 25 km north',
    cell: '1330_8027',
    lat: 13.3077,
    lon: 80.2707,
    note: 'Outside 5 km alert radius — receives no alert',
  },
];

const now = Date.now();
const hoursAgo = (h: number) => new Date(now - h * 3600 * 1000).toISOString();

const INITIAL_DEMO_CLUSTERS: Cluster[] = [
  {
    id: 101,
    disease: 'Tomato___Late_blight',
    crop: 'Tomato',
    lat: 13.0827,
    lon: 80.2785,
    radius_km: 1.8,
    n_cases: 4,
    n_farmers: 3,
    avg_severity: 0.68,
    detection_ids: [412, 415, 419, 422],
    status: 'pending',
    created_at: hoursAgo(2),
    last_case_at: hoursAgo(0.5),
    simulated: true,
    reviewed_by: null,
    reviewed_at: null,
  },
  {
    id: 102,
    disease: 'Rice___Leaf_Blast',
    crop: 'Rice',
    lat: 12.8365,
    lon: 79.7062,
    radius_km: 2.4,
    n_cases: 6,
    n_farmers: 4,
    avg_severity: 0.54,
    detection_ids: [398, 401, 404, 407, 409, 411],
    status: 'pending',
    created_at: hoursAgo(5),
    last_case_at: hoursAgo(1.5),
    simulated: true,
    reviewed_by: null,
    reviewed_at: null,
  },
  {
    id: 103,
    disease: 'Tomato___Early_blight',
    crop: 'Tomato',
    lat: 13.0912,
    lon: 80.2645,
    radius_km: 1.3,
    n_cases: 5,
    n_farmers: 3,
    avg_severity: 0.42,
    detection_ids: [370, 372, 375, 377, 379],
    status: 'confirmed',
    created_at: hoursAgo(18),
    last_case_at: hoursAgo(12),
    simulated: true,
    reviewed_by: 'demo-officer',
    reviewed_at: hoursAgo(11),
  },
  {
    id: 104,
    disease: 'Potato___Early_blight',
    crop: 'Potato',
    lat: 13.112,
    lon: 80.241,
    radius_km: 0.9,
    n_cases: 3,
    n_farmers: 2,
    avg_severity: 0.24,
    detection_ids: [351, 353, 355],
    status: 'dismissed',
    created_at: hoursAgo(30),
    last_case_at: hoursAgo(28),
    simulated: true,
    reviewed_by: 'demo-officer',
    reviewed_at: hoursAgo(26),
  },
];

class MockOutbreakStore {
  private clusters: Cluster[] = structuredClone(INITIAL_DEMO_CLUSTERS);
  private notifiedCount = 18;
  private nextId = 105;

  listClusters(status?: string): Cluster[] {
    const list = status && status !== 'all'
      ? this.clusters.filter((c) => c.status === status)
      : this.clusters;
    return [...list].sort(
      (a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
    );
  }

  getTotalNotified(): number {
    return this.notifiedCount;
  }

  runClustering(): ClusterRunResult {
    const hasFresh = this.clusters.some((c) => c.id >= 105 && c.status === 'pending');
    if (hasFresh) {
      // Update an existing pending cluster to simulate live telemetry refresh
      const target = this.clusters.find((c) => c.status === 'pending');
      if (target) {
        target.n_cases += 1;
        target.last_case_at = new Date().toISOString();
        return { created: [], updated: [target.id] };
      }
      return { created: [], updated: [] };
    }

    const createdCluster: Cluster = {
      id: this.nextId++,
      disease: 'Maize___Northern_Leaf_Blight',
      crop: 'Maize',
      lat: 13.0742,
      lon: 80.2835,
      radius_km: 1.5,
      n_cases: 3,
      n_farmers: 3,
      avg_severity: 0.61,
      detection_ids: [430, 431, 432],
      status: 'pending',
      created_at: new Date().toISOString(),
      last_case_at: new Date().toISOString(),
      simulated: true,
      reviewed_by: null,
      reviewed_at: null,
    };
    this.clusters.unshift(createdCluster);
    return { created: [createdCluster.id], updated: [] };
  }

  verifyCluster(clusterId: number, decision: 'confirm' | 'dismiss', officerId = 'demo-officer'): VerifyResult {
    const idx = this.clusters.findIndex((c) => c.id === clusterId);
    if (idx === -1) throw new Error('Cluster not found');
    const current = this.clusters[idx];
    if (current.status !== 'pending') {
      throw new Error(`Cluster already ${current.status}`);
    }
    const updated: Cluster = {
      ...current,
      status: decision === 'confirm' ? 'confirmed' : 'dismissed',
      reviewed_by: officerId,
      reviewed_at: new Date().toISOString(),
    };
    this.clusters[idx] = updated;
    const notified = decision === 'confirm' ? Math.max(2, current.n_farmers * 4) : 0;
    this.notifiedCount += notified;
    return { cluster: updated, notified };
  }

  getAlerts(cell: string): AlertItem[] {
    const [latIdx, lonIdx] = cell.split('_').map(Number);
    const cellLat = ((latIdx || 1308) + 0.5) * 0.01;
    const cellLon = ((lonIdx || 8027) + 0.5) * 0.01;

    return this.clusters
      .filter((c) => c.status === 'confirmed')
      .map((c) => ({
        c,
        dist: haversineKm(c.lat, c.lon, cellLat, cellLon),
      }))
      .filter(({ dist }) => dist <= 5.0)
      .map(({ c, dist }) => {
        const { full } = formatDiseaseName(c.disease);
        return {
          cluster_id: c.id,
          disease: c.disease,
          crop: c.crop,
          distance_km: Number(dist.toFixed(1)),
          n_farmers: c.n_farmers,
          lat: c.lat,
          lon: c.lon,
          simulated: c.simulated,
          message: `[SIMULATED] ${full} confirmed by an extension officer: ${c.n_farmers} farmers within ${Math.max(
            c.radius_km,
            1
          ).toFixed(0)} km. Check your crop and open the app for advice.`,
          confirmed_at: c.reviewed_at,
        };
      })
      .sort((a, b) => a.distance_km - b.distance_km);
  }

  getRisk(crop: string, cell: string): RiskResponse {
    const alerts = this.getAlerts(cell).filter(
      (a) => a.crop.toLowerCase() === crop.toLowerCase()
    );
    const baseWeather = crop.toLowerCase() === 'tomato' ? 0.52 : crop.toLowerCase() === 'rice' ? 0.44 : 0.25;
    const boost = alerts.length > 0 ? 0.3 : 0;
    const score = Math.min(1, Number((baseWeather + boost).toFixed(3)));
    const level: 'Low' | 'Medium' | 'High' =
      score >= 0.55 ? 'High' : score >= 0.3 || alerts.length > 0 ? 'Medium' : 'Low';

    const reasons = [
      crop.toLowerCase() === 'tomato'
        ? 'Late blight: High nocturnal humidity (88%) & mild temperatures (19–24°C) over next 48h'
        : crop.toLowerCase() === 'rice'
        ? 'Leaf blast: Dew persistence > 9 hours & overcast afternoon showers forecast'
        : 'Early blight: Moderate daytime warmth with intermittent light rain',
      'Simulated Open-Meteo 72h agronomy forecast window',
    ];
    if (alerts.length > 0) {
      reasons.push(`${alerts.length} officer-confirmed outbreak(s) within 5 km`);
    }

    return {
      crop,
      cell,
      level,
      score,
      top_disease: crop.toLowerCase() === 'tomato' ? 'Late_blight' : 'Leaf_Blast',
      reasons,
      nearby_confirmed: alerts.map((a) => ({
        cluster_id: a.cluster_id,
        disease: a.disease,
        distance_km: a.distance_km,
        n_farmers: a.n_farmers,
        simulated: a.simulated,
      })),
    };
  }

  resetDemo() {
    this.clusters = structuredClone(INITIAL_DEMO_CLUSTERS);
    this.notifiedCount = 18;
    this.nextId = 105;
  }
}

export const mockStore = new MockOutbreakStore();
