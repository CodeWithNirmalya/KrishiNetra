import os, json, uuid
from api_w3 import create_w3_router
from datetime import datetime
from fastapi import FastAPI, Depends, UploadFile, File, Form, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from . import ml_adapter, models
from .db import Base, engine, ensure_w3_schema, get_db
from .privacy import centre, snap
from .auth import AuthenticationConfigurationError, make_token, check_login, farmer_id_from_header
from .accounts import router as accounts_router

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
    heatmap_b64: str | None = Field(None, description="Grad-CAM map: grey 224x224 PNG, base64. 255 = areas that decided the answer, 0 = no effect. Stretch it over the photo. Null for retakes or if unavailable.")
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

@app.get("/health")
def health(): return {"status": "ok", "model": ml_adapter.model_version(), "time": datetime.utcnow().isoformat()}

@app.post("/api/v1/devices", response_model=DeviceOut, tags=["devices"])
def register_device(b: DeviceIn, db: Session = Depends(get_db)):
    cell = snap(b.lat, b.lon)[0] if b.lat is not None and b.lon is not None else None
    d = models.Device(id=str(uuid.uuid4()), village=b.village, cell=cell)
    db.add(d); db.commit()
    return DeviceOut(device_id=d.id, cell=cell)

@app.get("/api/v1/devices/{device_id}/diagnoses", tags=["devices"])
def get_device_diagnoses(
    device_id: str,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    if not 1 <= limit <= 100:
        raise HTTPException(422, "Limit must be between 1 and 100")

    if not db.get(models.Device, device_id):
        raise HTTPException(404, "Device not found")

    detections = (
        db.query(models.Detection)
        .filter_by(device_id=device_id, consent=True)
        .order_by(models.Detection.created_at.desc())
        .limit(limit)
        .all()
    )

    return [
        {
            "id": d.id,
            "crop": d.crop,
            "disease": d.disease,
            "confidence": d.confidence,
            "severity": d.severity,
            "consent": d.consent,
            "simulated": d.simulated,
            "created_at": d.created_at.isoformat(),
        }
        for d in detections
    ]

def _recluster(db: Session):
    """Group new cases into clusters right away so officers see an outbreak as soon as it forms."""
    try:
        from outbreak.service import OutbreakService
        from outbreak.sqlalchemy_repo import SQLAlchemyRepository
        OutbreakService(SQLAlchemyRepository(db)).run_clustering()
    except Exception:
        db.rollback()

@app.post("/api/v1/diagnose", response_model=DiagnoseOut, tags=["diagnose"])
async def diagnose(image: UploadFile = File(...), crop: str = Form(...), consent: bool = Form(False),
                   device_id: str | None = Form(None), lat: float | None = Form(None), lon: float | None = Form(None),
                   authorization: str = Header(default=""), db: Session = Depends(get_db)):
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
    uid = farmer_id_from_header(authorization)
    account = db.get(models.User, uid) if uid else None
    if account and account.device_id: device_id = account.device_id  # a signed-in farmer's detections belong to their account
    device = db.get(models.Device, device_id) if device_id else None
    if device is None: device_id = None
    cell = None
    if lat is not None and lon is not None:
        cell, clat, clon = snap(lat, lon)
    elif account and device and device.cell:  # no GPS sent: use the farm area saved on the account
        cell = device.cell
        clat, clon = centre(cell)
    if consent and cell:  # only consented, located detections feed the outbreak engine
        if "healthy" not in label.lower():
            os.makedirs(UPLOADS, exist_ok=True)
            photo = os.path.join(UPLOADS, f"{uuid.uuid4().hex}.jpg")
            open(photo, "wb").write(raw)
            db.add(models.Detection(device_id=device_id, crop=crop, disease=label, confidence=conf, severity=sev, cell=cell,
                                    cell_lat=clat, cell_lon=clon, consent=True, photo_path=photo))
            db.commit(); stored = True
            _recluster(db)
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

@app.post("/api/v1/officer/login", response_model=TokenOut, tags=["officer"])
def officer_login(b: LoginIn):
    try:
        if not check_login(b.username, b.password):
            raise HTTPException(401, "Wrong username or password")
        return TokenOut(access_token=make_token(b.username))
    except AuthenticationConfigurationError:
        raise HTTPException(503, "Officer authentication is not configured")

app.include_router(create_w3_router(), prefix="/api/v1")
app.include_router(accounts_router, prefix="/api/v1")