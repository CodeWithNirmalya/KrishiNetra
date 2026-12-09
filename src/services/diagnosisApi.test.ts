import { afterEach, describe, expect, it, vi } from 'vitest'
import { diagnoseLeaf } from './diagnosisApi'

afterEach(() => vi.restoreAllMocks())

describe('diagnoseLeaf', () => {
  it('omits grid cell when consent is off', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({
      disease_class: 'Tomato leaf spot',
      calibrated_confidence: 0.82,
    }), { status: 200, headers: { 'Content-Type': 'application/json' } }))

    await diagnoseLeaf({ image: new Blob(['image']), crop: 'tomato', consent: false })
    const init = fetchMock.mock.calls[0][1] as RequestInit
    const form = init.body as FormData
    expect(form.get('consent')).toBe('false')
    expect(form.has('grid_cell')).toBe(false)
  })

  it('includes coarse grid cell only when consent is on', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({
      disease: 'Leaf spot',
      confidence: 0.3,
      low_confidence: true,
    }), { status: 200 }))

    await diagnoseLeaf({
      image: new Blob(['image']),
      crop: 'tomato',
      consent: true,
      gridCell: 'demo-grid-12.34-78.56',
    })
    const init = fetchMock.mock.calls[0][1] as RequestInit
    const form = init.body as FormData
    expect(form.get('grid_cell')).toBe('demo-grid-12.34-78.56')
  })

  it('handles low confidence and network failures', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({
      confidence: 0.3,
      retake_required: true,
    }), { status: 200 }))
    const result = await diagnoseLeaf({ image: new Blob(['image']), crop: 'tomato', consent: false })
    expect(result.retakeRequired).toBe(true)

    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('offline'))
    await expect(diagnoseLeaf({ image: new Blob(['image']), crop: 'tomato', consent: false }))
      .rejects.toThrow('Could not connect')
  })
})
