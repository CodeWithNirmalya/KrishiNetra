export interface DiagnosisResponse {
  disease?: string
  confidence?: number
  severity?: string
  heatmapUrl?: string
  advice?: string
  retakeRequired: boolean
}

export interface DiagnosisRequest {
  image: Blob
  crop: string
  consent: boolean
  gridCell?: string
}

const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, '') ?? ''

function readNumber(value: unknown): number | undefined {
  if (typeof value === 'number' && Number.isFinite(value)) return value
  if (typeof value === 'string' && value.trim()) {
    const parsed = Number(value)
    if (Number.isFinite(parsed)) return parsed
  }
  return undefined
}

function parseResponse(payload: unknown): DiagnosisResponse {
  if (!payload || typeof payload !== 'object') {
    throw new Error('The diagnosis service returned an invalid response.')
  }
  const data = payload as Record<string, unknown>
  const disease = data.disease ?? data.disease_class
  const confidenceValue = data.calibrated_confidence ?? data.confidence
  const heatmap = data.gradcam_heatmap ?? data.heatmap_url
  const advice = data.curated_advice ?? data.advice
  const confidence = readNumber(confidenceValue)
  const normalizedConfidence = confidence !== undefined && confidence > 1 ? confidence / 100 : confidence
  const retakeRequired = data.retake_required === true || data.low_confidence === true

  return {
    disease: typeof disease === 'string' ? disease : undefined,
    confidence: normalizedConfidence,
    severity: typeof data.severity === 'string' ? data.severity : undefined,
    heatmapUrl: typeof heatmap === 'string' ? heatmap : undefined,
    advice: typeof advice === 'string' ? advice : undefined,
    retakeRequired,
  }
}

export async function diagnoseLeaf(request: DiagnosisRequest): Promise<DiagnosisResponse> {
  const formData = new FormData()
  formData.append('image', request.image, 'leaf.jpg')
  formData.append('crop', request.crop)
  formData.append('consent', String(request.consent))
  if (request.consent && request.gridCell) formData.append('grid_cell', request.gridCell)

  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), 30000)
  try {
    const response = await fetch(`${apiBaseUrl}/api/v1/diagnose`, {
      method: 'POST',
      body: formData,
      signal: controller.signal,
    })
    const payload = await response.json().catch(() => null)
    if (!response.ok) {
      const message = payload && typeof payload === 'object'
        ? (payload as Record<string, unknown>).detail
        : null
      throw new Error(typeof message === 'string' ? message : 'The diagnosis service rejected the photo.')
    }
    return parseResponse(payload)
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
