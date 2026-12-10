import { API_BASE } from './base';
import type { DiagnosisResult } from './types';

export interface DiagnosisRequest {
  image: File;
  crop: string;
  consent: boolean;
  deviceId?: string;
  token?: string;
  lat?: number;
  lon?: number;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}

function isNullableString(value: unknown): value is string | null {
  return value === null || typeof value === 'string';
}

function isNullableNumber(value: unknown): value is number | null {
  return value === null || (typeof value === 'number' && Number.isFinite(value));
}

export function parseDiagnosisResponse(payload: unknown): DiagnosisResult {
  if (!isRecord(payload)) {
    throw new Error('The diagnosis service returned an invalid response.');
  }

  if (
    typeof payload.retake !== 'boolean' ||
    typeof payload.crop !== 'string' ||
    typeof payload.confidence !== 'number' ||
    !Number.isFinite(payload.confidence) ||
    !Array.isArray(payload.advice) ||
    !payload.advice.every((item): item is string => typeof item === 'string') ||
    typeof payload.disclaimer !== 'string' ||
    typeof payload.model !== 'string' ||
    typeof payload.stored !== 'boolean' ||
    !isNullableString(payload.message) ||
    !isNullableString(payload.disease) ||
    !isNullableString(payload.disease_name) ||
    !isNullableNumber(payload.severity_pct) ||
    !isNullableString(payload.heatmap_b64)
  ) {
    throw new Error('The diagnosis service returned an invalid response.');
  }

  return {
    retake: payload.retake,
    message: payload.message,
    crop: payload.crop,
    disease: payload.disease,
    disease_name: payload.disease_name,
    confidence: payload.confidence,
    severity_pct: payload.severity_pct,
    heatmap_b64: payload.heatmap_b64,
    advice: payload.advice,
    disclaimer: payload.disclaimer,
    model: payload.model,
    stored: payload.stored,
  };
}

export async function diagnoseLeaf(request: DiagnosisRequest): Promise<DiagnosisResult> {
  const formData = new FormData();
  formData.append('image', request.image, request.image.name || 'leaf.jpg');
  formData.append('crop', request.crop);
  formData.append('consent', String(request.consent));
  if (request.consent) {
    if (
      typeof request.lat !== 'number' ||
      typeof request.lon !== 'number' ||
      !Number.isFinite(request.lat) ||
      !Number.isFinite(request.lon) ||
      request.lat < -90 ||
      request.lat > 90 ||
      request.lon < -180 ||
      request.lon > 180
    ) {
      throw new Error('Location sharing requires a valid current location.');
    }
    formData.append('lat', String(request.lat));
    formData.append('lon', String(request.lon));
    if (request.deviceId) formData.append('device_id', request.deviceId);
  }

  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), 30000)
  try {
    const response = await fetch(`${API_BASE}/diagnose`, {
      method: 'POST',
      body: formData,
      headers: request.token ? { Authorization: `Bearer ${request.token}` } : undefined,
      signal: controller.signal,
    })
    const payload = await response.json().catch(() => null)
    if (!response.ok) {
      const message = payload && typeof payload === 'object'
        ? (payload as Record<string, unknown>).detail
        : null
      throw new Error(typeof message === 'string' ? message : 'The diagnosis service rejected the photo.')
    }
    return parseDiagnosisResponse(payload)
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') {
      throw new Error('The diagnosis request timed out. Check your connection and retry.')
    }
    if (error instanceof TypeError) throw new Error('Could not connect to the diagnosis service. Check your connection and retry.')
    throw error
  } finally {
    clearTimeout(timeout)
  }
}
