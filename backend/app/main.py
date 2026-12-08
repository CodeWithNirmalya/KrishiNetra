import os, json, uuid
from api_w3 import create_w3_router
from datetime import datetime
from fastapi import FastAPI, Depends, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from . import ml_adapter, models
from .db import Base, engine, ensure_w3_schema, get_db
from .privacy import snap
from .auth import AuthenticationConfigurationError, make_token, check_login
from outbreak.sqlalchemy_repo import SQLAlchemyRepository
from outbreak.service import OutbreakService

ADVICE = json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "advice.json")))
UPLOADS = os.getenv("UPLOAD_DIR", "uploads")
MAX_BYTES = 8 * 1024 * 1024
DISCLAIMER = "Advice, not a guarantee. Please confirm serious cases with your local agriculture officer."

app = FastAPI(title="KrishiNetra API", version="1.0.0", description="W2 - API and Data Platform")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "*").split(","), allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
def _init():
    Base.metadata.create_all(engine)
    ensure_w3_schema()

class DiagnoseOut(BaseModel):
    retake: bool
    message: str | None = None
    crop: str
    disease: str | None = None
    disease_name: str | None = None
    confidence: float
    severity_pct: float | None = None
    heatmap_b64: str | None = Field(None, description="PNG, base64; null until W1 supplies Grad-CAM")
    advice: list[str] = []
    disclaimer: str = DISCLAIMER
    model: str
    stored: bool = False

class DeviceIn(BaseModel):
    village: str | None = Field(None, max_length=80)
    lat: float | None = Field(None, ge=-90, le=90)
    lon: float | None = Field(None, ge=-180, le=180)
class DeviceOut(BaseModel):
    device_id: str; cell: str | None = None
class PushIn(BaseModel):
    device_id: str | None = None
    endpoint: str; p256dh: str; auth: str
    lat: float | None = Field(None, ge=-90, le=90)
    lon: float | None = Field(None, ge=-180, le=180)
class LoginIn(BaseModel):
    username: str; password: str
class TokenOut(BaseModel):
    access_token: str; token_type: str = "bearer"

class DiagnosisHistoryOut(BaseModel):
    id: int
    crop: str
    disease: str
    confidence: float
    severity: float | None = None
    consent: bool
    simulated: bool
    created_at: datetime

@app.get("/health")
def health(): return {"status": "ok", "model": ml_adapter.model_version(), "time": datetime.utcnow().isoformat()}

@app.post("/api/v1/devices", response_model=DeviceOut, tags=["devices"])
def register_device(b: DeviceIn, db: Session = Depends(get_db)):
    cell = snap(b.lat, b.lon)[0] if b.lat is not None and b.lon is not None else None
    d = models.Device(id=str(uuid.uuid4()), village=b.village, cell=cell)
    db.add(d); db.commit()
    return DeviceOut(device_id=d.id, cell=cell)

@app.post("/api/v1/diagnose", response_model=DiagnoseOut, tags=["diagnose"])
async def diagnose(image: UploadFile = File(...), crop: str = Form(...), consent: bool = Form(False),
                   device_id: str | None = Form(None), lat: float | None = Form(None), lon: float | None = Form(None),
                   simulated: bool = Form(False), db: Session = Depends(get_db)):
    raw = await image.read()
    if len(raw) > MAX_BYTES: raise HTTPException(413, "Image too large (max 8 MB)")
    if not (image.content_type or "").startswith("image/"): raise HTTPException(415, "Upload an image file")
    try: label, conf, sev, heat = ml_adapter.predict(raw, crop)
    except Exception: raise HTTPException(422, "Could not read the image. Please retake the photo.")
    ver, thr = ml_adapter.model_version(), ml_adapter.confidence_threshold()
    if conf < thr:
        return DiagnoseOut(retake=True, crop=crop, confidence=conf, model=ver,
                           message="Not sure about this photo. Please retake: one leaf, close up, good light, plain background.")
    info = ADVICE.get(label, ADVICE["default"])
    stored = False
    if consent and lat is not None and lon is not None:  # only consented, located detections feed outbreak engine
        cell, clat, clon = snap(lat, lon)
        if device_id and not db.get(models.Device, device_id): device_id = None
        if "healthy" not in label.lower():
            os.makedirs(UPLOADS, exist_ok=True)
            photo = os.path.join(UPLOADS, f"{uuid.uuid4().hex}.jpg")
            open(photo, "wb").write(raw)
            db.add(models.Detection(device_id=device_id, crop=crop, disease=label, confidence=conf, severity=sev, cell=cell,
                                    cell_lat=clat, cell_lon=clon, consent=True, photo_path=photo, simulated=simulated))
            db.commit(); stored = True
            OutbreakService(SQLAlchemyRepository(db)).run_clustering()
    return DiagnoseOut(retake=False, crop=crop, disease=label, disease_name=info["name"], confidence=conf, severity_pct=sev,
                       heatmap_b64=heat, advice=info["advice"], model=ver, stored=stored)

@app.post("/api/v1/push/subscribe", tags=["push"])
def push_subscribe(b: PushIn, db: Session = Depends(get_db)):
    cell = clat = clon = None
    if b.lat is not None and b.lon is not None: cell, clat, clon = snap(b.lat, b.lon)
    s = db.query(models.PushSub).filter_by(endpoint=b.endpoint).first() or models.PushSub(endpoint=b.endpoint, p256dh="", auth="")
    s.device_id, s.p256dh, s.auth, s.cell, s.cell_lat, s.cell_lon = b.device_id, b.p256dh, b.auth, cell, clat, clon
    db.add(s); db.commit()
    return {"subscribed": True, "cell": cell}

@app.delete("/api/v1/devices/{device_id}/data", tags=["devices"])
def delete_my_data(device_id: str, db: Session = Depends(get_db)):
    """Privacy: user can delete photos + detections + subscriptions tied to their device."""
    for d in db.query(models.Detection).filter_by(device_id=device_id):
        if d.photo_path and os.path.exists(d.photo_path): os.remove(d.photo_path)
        db.delete(d)
    db.query(models.PushSub).filter_by(device_id=device_id).delete()
    dev = db.get(models.Device, device_id)
    if dev: db.delete(dev)
    db.commit(); return {"deleted": True}

@app.get("/api/v1/devices/{device_id}/diagnoses", response_model=list[DiagnosisHistoryOut], tags=["devices"])
def device_diagnoses(device_id: str, limit: int = 20, db: Session = Depends(get_db)):
    if limit < 1 or limit > 100:
        raise HTTPException(422, "limit must be between 1 and 100")
    if not db.get(models.Device, device_id):
        raise HTTPException(404, "device not found")
    rows = (db.query(models.Detection)
            .filter_by(device_id=device_id)
            .order_by(models.Detection.created_at.desc())
            .limit(limit)
            .all())
    return [
        DiagnosisHistoryOut(
            id=row.id,
            crop=row.crop,
            disease=row.disease,
            confidence=row.confidence,
            severity=row.severity,
            consent=row.consent,
            simulated=row.simulated,
            created_at=row.created_at,
        )
        for row in rows
    ]

@app.post("/api/v1/officer/login", response_model=TokenOut, tags=["officer"])
def officer_login(b: LoginIn):
    try:
        if not check_login(b.username, b.password):
            raise HTTPException(401, "Wrong username or password")
        return TokenOut(access_token=make_token(b.username))
    except AuthenticationConfigurationError:
        raise HTTPException(503, "Officer authentication is not configured")

app.include_router(create_w3_router(), prefix="/api/v1")