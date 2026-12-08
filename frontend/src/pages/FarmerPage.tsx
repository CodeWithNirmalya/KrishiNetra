import React, { useEffect, useRef, useState } from 'react';
import {
  AlertCircle,
  Camera,
  CheckCircle2,
  CloudSun,
  History,
  LocateFixed,
  MapPin,
  ShieldCheck,
  Sprout,
  Upload,
} from 'lucide-react';
import {
  diagnoseImage,
  fetchAlerts,
  fetchDiagnosisHistory,
  fetchRisk,
  registerDevice,
} from '../api/client';
import { AlertItem, DiagnosisHistory, DiagnosisResult, RiskResponse } from '../api/types';

const DEVICE_KEY = 'krishinetra_farmer_device';
const CROPS = ['Tomato', 'Potato', 'Paddy', 'Apple', 'Corn_(maize)', 'Grape'];

export const FarmerPage: React.FC = () => {
  const fileRef = useRef<HTMLInputElement>(null);
  const [deviceId, setDeviceId] = useState<string | null>(() => localStorage.getItem(DEVICE_KEY));
  const [deviceCell, setDeviceCell] = useState<string | null>(null);
  const [crop, setCrop] = useState('Tomato');
  const [image, setImage] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [locationConsent, setLocationConsent] = useState(false);
  const [coordinates, setCoordinates] = useState<{ lat: number; lon: number } | null>(null);
  const [result, setResult] = useState<DiagnosisResult | null>(null);
  const [history, setHistory] = useState<DiagnosisHistory[]>([]);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [risk, setRisk] = useState<RiskResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [locationMessage, setLocationMessage] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    const prepareDevice = async () => {
      if (deviceId) {
        try {
          const rows = await fetchDiagnosisHistory(deviceId);
          if (active) setHistory(rows);
        } catch {
          // A device can exist locally but be absent after a database reset.
          if (active) {
            localStorage.removeItem(DEVICE_KEY);
            setDeviceId(null);
          }
        }
      }
    };
    prepareDevice();
    return () => { active = false; };
  }, [deviceId]);

  useEffect(() => {
    if (!deviceCell) return;
    let active = true;
    Promise.all([fetchAlerts(false, deviceCell), fetchRisk(false, crop, deviceCell)])
      .then(([alertRows, riskData]) => {
        if (!active) return;
        setAlerts(alertRows);
        setRisk(riskData);
      })
      .catch(() => {
        if (active) setAlerts([]);
      });
    return () => { active = false; };
  }, [deviceCell, crop]);

  const requestLocation = () => {
    setLocationMessage(null);
    if (!navigator.geolocation) {
      setLocationMessage('Location is not supported by this browser.');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      async (position) => {
        const lat = position.coords.latitude;
        const lon = position.coords.longitude;
        setCoordinates({ lat, lon });
        setLocationConsent(true);
        try {
          const device = await registerDevice(undefined, lat, lon);
          localStorage.setItem(DEVICE_KEY, device.device_id);
          setDeviceId(device.device_id);
          setDeviceCell(device.cell);
          setLocationMessage('Approximate grid location consent granted.');
        } catch (err) {
          setLocationMessage(err instanceof Error ? err.message : 'Could not register location.');
        }
      },
      () => setLocationMessage('Location access was denied. Diagnosis can still work without it.')
    );
  };

  const chooseImage = (file: File | undefined) => {
    if (!file) return;
    if (!file.type.startsWith('image/')) {
      setError('Please choose an image file.');
      return;
    }
    setImage(file);
    setResult(null);
    setError(null);
    setPreview((previous) => {
      if (previous) URL.revokeObjectURL(previous);
      return URL.createObjectURL(file);
    });
  };

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!image) {
      setError('Select or capture a clear photo of one leaf.');
      return;
    }
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      let activeDeviceId = deviceId;
      if (!activeDeviceId) {
        const consentedLocation = locationConsent ? coordinates : null;
        const device = await registerDevice(
          undefined,
          consentedLocation?.lat,
          consentedLocation?.lon
        );
        activeDeviceId = device.device_id;
        localStorage.setItem(DEVICE_KEY, device.device_id);
        setDeviceId(device.device_id);
        setDeviceCell(device.cell);
      }
      const diagnosis = await diagnoseImage({
        image,
        crop,
        consent: locationConsent && coordinates !== null,
        deviceId: activeDeviceId || undefined,
        lat: locationConsent ? coordinates?.lat : undefined,
        lon: locationConsent ? coordinates?.lon : undefined,
      });
      setResult(diagnosis);
      if (activeDeviceId) {
        setHistory(await fetchDiagnosisHistory(activeDeviceId));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to diagnose this image.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#04120D] px-4 py-5 text-emerald-50 sm:px-6">
      <header className="mx-auto flex max-w-5xl items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-emerald-400/30 bg-emerald-500/15">
            <Sprout className="h-6 w-6 text-emerald-400" />
          </div>
          <div>
            <h1 className="font-display text-xl font-bold">KrishiNetra</h1>
            <p className="text-xs text-emerald-200/70">Farmer crop diagnosis</p>
          </div>
        </div>
        <a href="/officer" className="rounded-lg border border-emerald-300/20 px-3 py-2 text-xs text-emerald-200 hover:border-emerald-400/50">
          Officer login
        </a>
      </header>

      <main className="mx-auto mt-6 grid max-w-5xl gap-5 lg:grid-cols-[1.15fr_.85fr]">
        <section className="rounded-2xl border border-[#1E3A2F] bg-[#071611]/95 p-5 sm:p-6">
          <div className="flex items-center gap-2 text-sm font-semibold text-emerald-300">
            <Camera className="h-4 w-4" /> Diagnose a crop leaf
          </div>
          <p className="mt-2 text-sm text-emerald-100/70">Capture one leaf in close-up, with good light and a plain background.</p>

          <form onSubmit={submit} className="mt-5 space-y-4">
            <label className="block">
              <span className="mb-1.5 block text-xs font-medium text-emerald-200/85">Crop</span>
              <select value={crop} onChange={(e) => setCrop(e.target.value)} className="w-full rounded-lg border border-emerald-300/20 bg-[#04120D] px-3 py-3 text-sm">
                {CROPS.map((item) => <option key={item} value={item}>{item.replace('_', ' ')}</option>)}
              </select>
            </label>

            <input ref={fileRef} type="file" accept="image/*" capture="environment" onChange={(e) => chooseImage(e.target.files?.[0])} className="hidden" />
            {preview ? (
              <img src={preview} alt="Selected crop leaf" className="h-64 w-full rounded-xl object-cover" />
            ) : (
              <button type="button" onClick={() => fileRef.current?.click()} className="flex h-64 w-full flex-col items-center justify-center rounded-xl border border-dashed border-emerald-400/40 bg-emerald-500/5 text-emerald-200/75">
                <Upload className="h-8 w-8" />
                <span className="mt-2 text-sm">Capture or upload photo</span>
              </button>
            )}
            {preview && (
              <button type="button" onClick={() => fileRef.current?.click()} className="text-xs text-emerald-300 underline">
                Choose another photo
              </button>
            )}

            <div className="rounded-xl border border-emerald-300/15 bg-[#04120D]/80 p-3">
              <label className="flex items-start gap-3 text-sm">
                <input type="checkbox" checked={locationConsent} onChange={(e) => {
                  setLocationConsent(e.target.checked);
                  if (!e.target.checked) setCoordinates(null);
                }} className="mt-1 accent-emerald-500" />
                <span>
                  <span className="block font-medium">Share approximate location for outbreak protection</span>
                  <span className="mt-1 block text-xs text-emerald-200/60">Only a ~1 km grid cell is stored. Exact GPS is never saved.</span>
                </span>
              </label>
              {locationConsent && (
                <button type="button" onClick={requestLocation} className="mt-3 flex items-center gap-2 rounded-lg border border-emerald-400/25 px-3 py-2 text-xs text-emerald-200">
                  <LocateFixed className="h-3.5 w-3.5" /> Use current location
                </button>
              )}
              {locationMessage && <p className="mt-2 text-xs text-emerald-200/70">{locationMessage}</p>}
            </div>

            {error && (
              <div className="flex items-start gap-2 rounded-lg border border-rose-400/30 bg-rose-950/40 p-3 text-sm text-rose-200">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" /> {error}
              </div>
            )}
            <button type="submit" disabled={loading} className="w-full rounded-lg bg-emerald-500 px-4 py-3 text-sm font-semibold text-[#04120D] disabled:opacity-60">
              {loading ? 'Analysing photo...' : 'Diagnose leaf'}
            </button>
          </form>
        </section>

        <aside className="space-y-5">
          {result && (
            <section className="rounded-2xl border border-[#1E3A2F] bg-[#071611]/95 p-5">
              <div className="flex items-center gap-2 text-sm font-semibold text-emerald-300">
                {result.retake ? <AlertCircle className="h-4 w-4 text-amber-400" /> : <CheckCircle2 className="h-4 w-4" />}
                Diagnosis result
              </div>
              {result.retake ? (
                <p className="mt-3 text-sm text-amber-200">{result.message}</p>
              ) : (
                <>
                  <h2 className="mt-3 font-display text-2xl font-bold">{result.disease_name || result.disease}</h2>
                  <p className="mt-1 text-sm text-emerald-200/75">Confidence: {Math.round(result.confidence * 100)}%</p>
                  {result.severity_pct != null && <p className="text-xs text-emerald-200/60">Estimated severity: {Math.round(result.severity_pct)}%</p>}
                  <ul className="mt-4 space-y-2">
                    {result.advice.map((advice, index) => (
                      <li key={index} className="rounded-lg border border-emerald-300/10 bg-[#04120D]/70 px-3 py-2 text-sm text-emerald-100/85">{advice}</li>
                    ))}
                  </ul>
                  <p className="mt-3 text-xs text-emerald-200/55">{result.disclaimer}</p>
                  <p className="mt-1 text-[11px] text-emerald-200/45">Model: {result.model} · {result.stored ? 'Added to outbreak monitoring' : 'No consented location stored'}</p>
                </>
              )}
            </section>
          )}

          {risk && (
            <section className="rounded-2xl border border-[#1E3A2F] bg-[#071611]/95 p-5">
              <div className="flex items-center gap-2 text-sm font-semibold text-emerald-300"><CloudSun className="h-4 w-4" /> Local risk</div>
              <p className="mt-2 text-lg font-bold">{risk.level} · {Math.round(risk.score * 100)} / 100</p>
              {risk.reasons.map((reason, index) => <p key={index} className="mt-1 text-xs text-emerald-100/70">{reason}</p>)}
            </section>
          )}

          {alerts.length > 0 && (
            <section className="rounded-2xl border border-rose-400/30 bg-rose-950/20 p-5">
              <div className="flex items-center gap-2 text-sm font-semibold text-rose-300"><MapPin className="h-4 w-4" /> Verified local alerts</div>
              {alerts.map((alert) => (
                <div key={alert.cluster_id} className="mt-3 border-t border-rose-300/10 pt-3">
                  <p className="text-sm font-semibold text-emerald-50">{alert.disease.replace('___', ' - ').replace(/_/g, ' ')}</p>
                  <p className="mt-1 text-xs text-emerald-100/75">{alert.message}</p>
                  <p className="mt-1 text-xs text-rose-300">{alert.distance_km} km away</p>
                </div>
              ))}
            </section>
          )}

          <section className="rounded-2xl border border-[#1E3A2F] bg-[#071611]/95 p-5">
            <div className="flex items-center gap-2 text-sm font-semibold text-emerald-300"><History className="h-4 w-4" /> Recent diagnoses</div>
            {history.length === 0 ? (
              <p className="mt-3 text-xs text-emerald-200/55">No stored diagnosis history yet.</p>
            ) : (
              <div className="mt-3 space-y-2">
                {history.map((item) => (
                  <div key={item.id} className="rounded-lg border border-emerald-300/10 bg-[#04120D]/70 px-3 py-2">
                    <p className="text-sm font-medium">{item.disease.replace('___', ' - ').replace(/_/g, ' ')}</p>
                    <p className="text-xs text-emerald-200/60">{item.crop} · {Math.round(item.confidence * 100)}% · {new Date(item.created_at).toLocaleDateString()}</p>
                  </div>
                ))}
              </div>
            )}
          </section>

          <p className="flex items-center gap-2 text-xs text-emerald-200/50"><ShieldCheck className="h-3.5 w-3.5" /> Privacy: random device ID, coarse location, no account required.</p>
        </aside>
      </main>
    </div>
  );
};
