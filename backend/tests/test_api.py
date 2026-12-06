
import io
import os

os.environ["DATABASE_URL"] = "sqlite:///./test.db"

from PIL import Image
from fastapi.testclient import TestClient
from app.main import app
from app import ml_adapter


def img():
    b = io.BytesIO()
    Image.new("RGB", (64, 64), (40, 140, 40)).save(b, "PNG")
    return b.getvalue()


def test_flow(monkeypatch):
    # Mock a confident prediction for testing the API flow.
    monkeypatch.setattr(
        ml_adapter, "predict",
        lambda raw, crop: ("Tomato___Late_blight", 0.87, None, None)
    )

    with TestClient(app) as c:
        assert c.get("/health").json()["status"] == "ok"

        d = c.post(
            "/api/v1/devices",
            json={"village": "A", "lat": 22.57, "lon": 88.36}
        ).json()

        r = c.post(
            "/api/v1/diagnose",
            files={"image": ("l.png", img(), "image/png")},
            data={
                "crop": "Tomato",
                "consent": "true",
                "device_id": d["device_id"],
                "lat": "22.5712",
                "lon": "88.3611"
            }
        ).json()

        assert r["retake"] is False and r["advice"]
        assert r["stored"] is True

        assert c.post(
            "/api/v1/push/subscribe",
            json={
                "endpoint": "https://x/1",
                "p256dh": "k",
                "auth": "a",
                "lat": 22.57,
                "lon": 88.36
            }
        ).json()["subscribed"]

        assert c.post(
            "/api/v1/officer/login",
            json={"username": "x", "password": "y"}
        ).status_code == 401

        assert "access_token" in c.post(
            "/api/v1/officer/login",
            json={"username": "officer", "password": "officer123"}
        ).json()

        assert c.post(
            "/api/v1/diagnose",
            files={"image": ("l.txt", b"x", "text/plain")},
            data={"crop": "Tomato"}
        ).status_code == 415

        assert c.delete(
            f"/api/v1/devices/{d['device_id']}/data"
        ).json()["deleted"]


def test_retake_when_low_confidence(monkeypatch):
    # Simulate a prediction below W1's 0.75 threshold.
    monkeypatch.setattr(
        ml_adapter, "predict",
        lambda raw, crop: ("Tomato___Late_blight", 0.50, None, None)
    )

    with TestClient(app) as c:
        r = c.post(
            "/api/v1/diagnose",
            files={"image": ("l.png", img(), "image/png")},
            data={"crop": "Tomato"}
        ).json()

        assert r["retake"] is True
        assert r["disease"] is None


def test_no_exact_gps_stored(monkeypatch):
    from app.db import SessionLocal
    from app import models

    monkeypatch.setattr(
        ml_adapter, "predict",
        lambda raw, crop: ("Tomato___Late_blight", 0.87, None, None)
    )

    with TestClient(app) as c:
        c.post(
            "/api/v1/diagnose",
            files={"image": ("l.png", img(), "image/png")},
            data={
                "crop": "Tomato",
                "consent": "true",
                "lat": "22.57123",
                "lon": "88.36987"
            }
        )

    db = SessionLocal()
    try:
        for d in db.query(models.Detection).all():
            assert d.cell_lat != 22.57123
            assert d.cell_lon != 88.36987
    finally:
        db.close()


def test_officer_guard():
    from app.auth import require_officer, make_token
    import pytest
    from fastapi import HTTPException

    assert require_officer(
        "Bearer " + make_token("officer")
    ) == "officer"

    with pytest.raises(HTTPException):
        require_officer("Bearer bad")
