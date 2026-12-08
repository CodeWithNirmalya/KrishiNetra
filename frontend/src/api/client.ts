import {
  AlertItem,
  Cluster,
  ClusterRunResult,
  DeviceRegistration,
  DiagnosisHistory,
  DiagnosisResult,
  RiskResponse,
  VerifyResult,
} from './types';
import { mockStore } from './mockData';

const configuredApiBase = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.trim();
const API_BASE = (configuredApiBase || '/api/v1').replace(/\/$/, '');

async function request<T>(path: string, options: RequestInit = {}, token?: string | null): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) detail = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail);
    } catch {
      // ignore JSON parse error
    }
    const err = new Error(detail) as Error & { status?: number };
    err.status = res.status;
    throw err;
  }

  return res.json() as Promise<T>;
}

export async function loginOfficer(username: string, password: string): Promise<string> {
  const data = await request<{ access_token: string; token_type: string }>('/officer/login', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  });
  return data.access_token;
}

export async function fetchClusters(
  isDemo: boolean,
  token: string | null,
  status?: string
): Promise<Cluster[]> {
  if (isDemo) {
    return mockStore.listClusters(status);
  }
  const query = status && status !== 'all' ? `?status=${encodeURIComponent(status)}` : '';
  const data = await request<{ clusters: Cluster[] }>(`/clusters${query}`, {}, token);
  return data.clusters;
}

export async function runClustering(isDemo: boolean, token: string | null): Promise<ClusterRunResult> {
  if (isDemo) {
    return mockStore.runClustering();
  }
  return request<ClusterRunResult>('/clusters/run', { method: 'POST' }, token);
}

export async function verifyCluster(
  isDemo: boolean,
  token: string | null,
  clusterId: number,
  decision: 'confirm' | 'dismiss',
  officerId?: string
): Promise<VerifyResult> {
  if (isDemo) {
    return mockStore.verifyCluster(clusterId, decision, officerId || 'demo-officer');
  }
  return request<VerifyResult>(
    `/clusters/${clusterId}/verify`,
    {
      method: 'POST',
      body: JSON.stringify({ decision, officer_id: officerId }),
    },
    token
  );
}

export async function fetchAlerts(isDemo: boolean, cell: string): Promise<AlertItem[]> {
  if (isDemo) {
    return mockStore.getAlerts(cell);
  }
  const data = await request<{ alerts: AlertItem[] }>(`/alerts?cell=${encodeURIComponent(cell)}`);
  return data.alerts;
}

export async function fetchRisk(isDemo: boolean, crop: string, cell: string): Promise<RiskResponse> {
  if (isDemo) {
    return mockStore.getRisk(crop, cell);
  }
  return request<RiskResponse>(
    `/risk?crop=${encodeURIComponent(crop)}&cell=${encodeURIComponent(cell)}`
  );
}

export async function registerDevice(village?: string, lat?: number, lon?: number): Promise<DeviceRegistration> {
  return request<DeviceRegistration>('/devices', {
    method: 'POST',
    body: JSON.stringify({
      village: village || undefined,
      lat,
      lon,
    }),
  });
}

export async function diagnoseImage(params: {
  image: File;
  crop: string;
  consent: boolean;
  deviceId?: string;
  lat?: number;
  lon?: number;
}): Promise<DiagnosisResult> {
  const form = new FormData();
  form.append('image', params.image);
  form.append('crop', params.crop);
  form.append('consent', String(params.consent));
  if (params.deviceId) form.append('device_id', params.deviceId);
  if (params.lat !== undefined) form.append('lat', String(params.lat));
  if (params.lon !== undefined) form.append('lon', String(params.lon));

  const res = await fetch(`${API_BASE}/diagnose`, {
    method: 'POST',
    body: form,
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) detail = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail);
    } catch {
      // ignore JSON parse errors
    }
    const err = new Error(detail) as Error & { status?: number };
    err.status = res.status;
    throw err;
  }
  return res.json();
}

export async function fetchDiagnosisHistory(deviceId: string): Promise<DiagnosisHistory[]> {
  return request<DiagnosisHistory[]>(`/devices/${encodeURIComponent(deviceId)}/diagnoses?limit=20`);
}
