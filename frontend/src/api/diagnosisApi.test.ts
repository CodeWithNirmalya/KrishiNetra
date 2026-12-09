import { afterEach, describe, expect, it, vi } from 'vitest';
import { diagnoseLeaf } from './diagnosisApi';

const diagnosis = {
  retake: false,
  message: null,
  crop: 'Tomato',
  disease: 'Tomato___Late_blight',
  disease_name: 'Tomato Late Blight',
  confidence: 0.87,
  severity_pct: null,
  heatmap_b64: null,
  advice: ['Remove affected leaves.', 'Ask an agriculture officer for serious cases.'],
  disclaimer: 'Advice, not a guarantee.',
  model: 'w1-onnx',
  stored: false,
};

afterEach(() => vi.restoreAllMocks());

describe('diagnoseLeaf', () => {
  it('sends the W2 multipart fields and parses the W2 diagnosis response', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify(diagnosis), { status: 200 }),
    );
    const image = new File(['image'], 'leaf.jpg', { type: 'image/jpeg' });

    const result = await diagnoseLeaf({ image, crop: 'Tomato', consent: false });

    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('/api/v1/diagnose');
    expect(init?.method).toBe('POST');
    const form = init?.body as FormData;
    const uploaded = form.get('image') as File;
    expect(uploaded.name).toBe(image.name);
    expect(uploaded.type).toBe(image.type);
    expect(form.get('crop')).toBe('Tomato');
    expect(form.get('consent')).toBe('false');
    expect(form.has('grid_cell')).toBe(false);
    expect(form.has('lat')).toBe(false);
    expect(result.advice).toEqual(diagnosis.advice);
    expect(result.heatmap_b64).toBeNull();
    expect(result.disease_name).toBe('Tomato Late Blight');
  });

  it('sends coordinates and device id only with explicit location consent', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ ...diagnosis, stored: true }), { status: 200 }),
    );
    const image = new File(['image'], 'leaf.jpg', { type: 'image/jpeg' });

    await diagnoseLeaf({
      image,
      crop: 'Tomato',
      consent: true,
      deviceId: 'device-id',
      lat: 22.57,
      lon: 88.36,
    });

    const form = fetchMock.mock.calls[0][1]?.body as FormData;
    expect(form.get('consent')).toBe('true');
    expect(form.get('device_id')).toBe('device-id');
    expect(form.get('lat')).toBe('22.57');
    expect(form.get('lon')).toBe('88.36');
  });

  it('uses the W2 retake field and server message for uncertain diagnoses', async () => {
    const retake = {
      ...diagnosis,
      retake: true,
      message: 'Please retake the photo.',
      disease: null,
      disease_name: null,
    };
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify(retake), { status: 200 }),
    );
    const image = new File(['image'], 'leaf.jpg', { type: 'image/jpeg' });

    await expect(diagnoseLeaf({ image, crop: 'Tomato', consent: false }))
      .resolves.toMatchObject({ retake: true, message: retake.message, disease: null });
  });

  it('preserves W2 numeric severity and base64 heatmap fields', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({
        ...diagnosis,
        severity_pct: 37.5,
        heatmap_b64: 'cG5n',
      }), { status: 200 }),
    );
    const image = new File(['image'], 'leaf.jpg', { type: 'image/jpeg' });

    const result = await diagnoseLeaf({ image, crop: 'Tomato', consent: false });

    expect(result.severity_pct).toBe(37.5);
    expect(result.heatmap_b64).toBe('cG5n');
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it('rejects location consent when coordinates are missing', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch');
    const image = new File(['image'], 'leaf.jpg', { type: 'image/jpeg' });

    await expect(diagnoseLeaf({ image, crop: 'Tomato', consent: true }))
      .rejects.toThrow('valid current location');
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
