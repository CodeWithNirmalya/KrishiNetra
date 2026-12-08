export type ClusterStatus = 'pending' | 'confirmed' | 'dismissed';

export interface Cluster {
  id: number;
  disease: string;
  crop: string;
  lat: number;
  lon: number;
  radius_km: number;
  n_cases: number;
  n_farmers: number;
  avg_severity: number;
  detection_ids: number[];
  status: ClusterStatus;
  created_at: string;
  last_case_at: string;
  simulated: boolean;
  reviewed_by?: string | null;
  reviewed_at?: string | null;
}

export interface AlertItem {
  cluster_id: number;
  disease: string;
  crop: string;
  distance_km: number;
  n_farmers: number;
  lat: number;
  lon: number;
  simulated: boolean;
  message: string;
  confirmed_at?: string | null;
}

export interface RiskNearbyCluster {
  cluster_id: number;
  disease: string;
  distance_km: number;
  n_farmers: number;
  simulated: boolean;
}

export interface RiskResponse {
  crop: string;
  cell: string;
  level: 'Low' | 'Medium' | 'High';
  score: number;
  top_disease: string | null;
  reasons: string[];
  nearby_confirmed: RiskNearbyCluster[];
}

export interface ClusterRunResult {
  created: number[];
  updated: number[];
}

export interface VerifyResult {
  cluster: Cluster;
  notified: number;
}

export interface VillagePreset {
  id: string;
  name: string;
  district: string;
  cell: string;
  lat: number;
  lon: number;
  note: string;
}

export type AuthMode = 'unauthenticated' | 'live' | 'demo';

export interface DeviceRegistration {
  device_id: string;
  cell: string | null;
}

export interface DiagnosisResult {
  retake: boolean;
  message?: string | null;
  crop: string;
  disease?: string | null;
  disease_name?: string | null;
  confidence: number;
  severity_pct?: number | null;
  heatmap_b64?: string | null;
  advice: string[];
  disclaimer: string;
  model: string;
  stored: boolean;
}

export interface DiagnosisHistory {
  id: number;
  crop: string;
  disease: string;
  confidence: number;
  severity: number | null;
  consent: boolean;
  simulated: boolean;
  created_at: string;
}
