"""Farmer accounts: Google sign-in, one app user per Google account, and the signed-in farmer's own data."""
import asyncio
import hashlib
import hmac
import json
import os
import re
import secrets
import uuid
from datetime import datetime, timezone

import requests
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from . import models
from .auth import AuthenticationConfigurationError, farmer_id_from_header, make_farmer_token, require_farmer, require_officer
from .db import SessionLocal, get_db
from .privacy import snap

router = APIRouter(tags=["accounts"])
TOKENINFO = "https://oauth2.googleapis.com/tokeninfo"
ISSUERS = {"accounts.google.com", "https://accounts.google.com"}


class GoogleIn(BaseModel):
    credential: str


class UserOut(BaseModel):
    id: str
    name: str
    email: str
    picture: str | None = None
    device_id: str | None = None


class SessionOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


def verify_google(credential: str) -> dict:
    """Ask Google to check the ID token, then make sure it was issued for this app. Returns the claims."""
    client_id = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    if not client_id:
        raise HTTPException(503, "Google sign-in is not configured on the server (set GOOGLE_CLIENT_ID)")
    try:
        reply = requests.get(TOKENINFO, params={"id_token": credential}, timeout=8)
    except requests.RequestException:
        raise HTTPException(502, "Could not reach Google to check the sign-in. Try again.")
    if reply.status_code != 200:
        raise HTTPException(401, "Google sign-in could not be verified")
    claims = reply.json()
    if claims.get("aud") != client_id or claims.get("iss") not in ISSUERS:
        raise HTTPException(401, "This sign-in was not issued for KrishiNetra")
    if str(claims.get("email_verified")).lower() != "true" or not claims.get("sub"):
        raise HTTPException(401, "Google account email is not verified")
    return claims


def _out(user: models.User) -> UserOut:
    return UserOut(id=user.id, name=user.name, email=user.email, picture=user.picture, device_id=user.device_id)


@router.post("/auth/google", response_model=SessionOut)
def sign_in_with_google(body: GoogleIn, db: Session = Depends(get_db)):
    claims = verify_google(body.credential)
    user = db.query(models.User).filter_by(google_sub=claims["sub"]).first()
    if not user and claims.get("email"):  # same person who registered with email and password: link the accounts
        user = db.query(models.User).filter(models.User.email == claims["email"].lower()).first()
        if user:
            user.google_sub = claims["sub"]
    now = datetime.now(timezone.utc)
    if not user:
        device = models.Device(id=str(uuid.uuid4()))
        db.add(device)
        user = models.User(
            id=str(uuid.uuid4()), google_sub=claims["sub"], device_id=device.id,
            email=claims.get("email", "").lower(), name=claims.get("name") or claims.get("email", "Farmer"),
            picture=claims.get("picture"),
        )
        db.add(user)
    else:
        user.name = claims.get("name") or user.name
        user.picture = claims.get("picture") or user.picture
        user.last_login_at = now
    db.commit()
    try:
        token = make_farmer_token(user.id)
    except AuthenticationConfigurationError:
        raise HTTPException(503, "Authentication is not configured on the server")
    return SessionOut(access_token=token, user=_out(user))


@router.get("/me", response_model=UserOut)
def me(user_id: str = Depends(require_farmer), db: Session = Depends(get_db)):
    user = db.get(models.User, user_id)
    if not user:
        raise HTTPException(401, "Please sign in")
    return _out(user)


@router.get("/me/diagnoses")
def my_diagnoses(limit: int = 30, user_id: str = Depends(require_farmer), db: Session = Depends(get_db)):
    user = db.get(models.User, user_id)
    if not user:
        raise HTTPException(401, "Please sign in")
    rows = (
        db.query(models.Detection).filter_by(device_id=user.device_id, consent=True)
        .order_by(models.Detection.created_at.desc()).limit(max(1, min(limit, 100))).all()
    )
    return [
        {"id": d.id, "crop": d.crop, "disease": d.disease, "confidence": d.confidence, "severity": d.severity,
         "consent": d.consent, "simulated": d.simulated, "created_at": d.created_at.isoformat()}
        for d in rows
    ]


# ---------- email and password ----------
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegisterIn(BaseModel):
    name: str
    email: str
    password: str


class LoginIn(BaseModel):
    email: str
    password: str


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"scrypt${salt.hex()}${digest.hex()}"


def check_password(password: str, stored: str | None) -> bool:
    if not stored:
        return False
    try:
        _, salt, digest = stored.split("$")
        again = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1)
    except ValueError:
        return False
    return hmac.compare_digest(again.hex(), digest)


def _session(user: models.User) -> SessionOut:
    try:
        return SessionOut(access_token=make_farmer_token(user.id), user=_out(user))
    except AuthenticationConfigurationError:
        raise HTTPException(503, "Authentication is not configured on the server")


@router.post("/auth/register", response_model=SessionOut)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email, name = body.email.strip().lower(), body.name.strip()
    if not name or len(name) > 120:
        raise HTTPException(422, "Enter your name")
    if not EMAIL.match(email) or len(email) > 200:
        raise HTTPException(422, "Enter a valid email address")
    if len(body.password) < 8:
        raise HTTPException(422, "Password must be at least 8 characters")
    if db.query(models.User).filter(models.User.email == email).first():
        raise HTTPException(409, "An account with this email already exists. Sign in instead.")
    device = models.Device(id=str(uuid.uuid4()))
    db.add(device)
    user = models.User(id=str(uuid.uuid4()), email=email, name=name, password_hash=hash_password(body.password), device_id=device.id)
    db.add(user)
    db.commit()
    return _session(user)


@router.post("/auth/login", response_model=SessionOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == body.email.strip().lower()).first()
    if not user or not check_password(body.password, user.password_hash):
        if user and not user.password_hash:
            raise HTTPException(401, "This account uses Google. Choose Continue with Google.")
        raise HTTPException(401, "Wrong email or password")
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    return _session(user)


# ---------- location and live alerts for the signed-in farmer ----------
class LocationIn(BaseModel):
    lat: float
    lon: float


def _farmer_cell(db: Session, user_id: str) -> str | None:
    user = db.get(models.User, user_id)
    device = db.get(models.Device, user.device_id) if user and user.device_id else None
    return device.cell if device else None


@router.put("/me/location")
def set_my_location(body: LocationIn, user_id: str = Depends(require_farmer), db: Session = Depends(get_db)):
    if not (-90 <= body.lat <= 90 and -180 <= body.lon <= 180):
        raise HTTPException(422, "Invalid location")
    user = db.get(models.User, user_id)
    device = db.get(models.Device, user.device_id) if user and user.device_id else None
    if not device:
        raise HTTPException(404, "Account has no device")
    device.cell = snap(body.lat, body.lon)[0]
    db.commit()
    return {"cell": device.cell}


def _alerts_for(db: Session, cell: str | None) -> list[dict]:
    if not cell:
        return []
    from outbreak.service import OutbreakService
    from outbreak.sqlalchemy_repo import SQLAlchemyRepository
    return OutbreakService(SQLAlchemyRepository(db)).alerts_for_cell(cell)


def _plain(alerts: list[dict]) -> list[dict]:
    return json.loads(json.dumps(alerts, default=str))


@router.get("/me/alerts")
def my_alerts(user_id: str = Depends(require_farmer), db: Session = Depends(get_db)):
    if not db.get(models.User, user_id):
        raise HTTPException(401, "Please sign in")
    cell = _farmer_cell(db, user_id)
    return {"cell": cell, "alerts": _plain(_alerts_for(db, cell))}


def _sse(event: str, data) -> str:
    return f"event: {event}\ndata: {json.dumps(data, default=str)}\n\n"


@router.get("/me/alerts/stream")
async def my_alerts_stream(request: Request, token: str):
    """Server-sent events: pushes an `alert` the moment an officer confirms an outbreak near this farmer."""
    user_id = farmer_id_from_header(f"Bearer {token}")
    if not user_id:
        raise HTTPException(401, "Please sign in")

    def snapshot() -> list[dict]:
        with SessionLocal() as db:
            return _plain(_alerts_for(db, _farmer_cell(db, user_id)))

    async def events():
        known = {a["cluster_id"] for a in await asyncio.to_thread(snapshot)}
        yield "retry: 3000\n\n"
        idle = 0
        while not await request.is_disconnected():
            await asyncio.sleep(1.5)
            current = await asyncio.to_thread(snapshot)
            for alert in current:
                if alert["cluster_id"] not in known:
                    known.add(alert["cluster_id"])
                    yield _sse("alert", alert)
            idle += 1
            if idle >= 10:
                idle = 0
                yield ": keepalive\n\n"

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.get("/clusters/stream")
async def clusters_stream(request: Request, token: str):
    """Server-sent events for officers: a `clusters` event whenever a cluster is created, grows or is decided."""
    try:
        require_officer(f"Bearer {token}")
    except HTTPException:
        raise HTTPException(401, "Officer login required")

    def signature() -> str:
        with SessionLocal() as db:
            rows = db.query(models.Cluster.id, models.Cluster.status, models.Cluster.n_cases).order_by(models.Cluster.id).all()
            return json.dumps([list(r) for r in rows])

    async def events():
        last = await asyncio.to_thread(signature)
        yield "retry: 3000\n\n"
        idle = 0
        while not await request.is_disconnected():
            await asyncio.sleep(1.5)
            now = await asyncio.to_thread(signature)
            if now != last:
                last = now
                yield _sse("clusters", {"changed": True})
            idle += 1
            if idle >= 10:
                idle = 0
                yield ": keepalive\n\n"

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
