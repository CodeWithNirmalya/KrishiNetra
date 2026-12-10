import os

os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["APP_ENV"] = "development"

from fastapi.testclient import TestClient
from app import accounts
from app.db import Base, engine
from app.main import app

client = TestClient(app)


def fake_google(sub, email, name):
    return lambda credential: {"sub": sub, "email": email, "name": name, "picture": None}


def sign_in(monkeypatch, sub, email, name):
    Base.metadata.create_all(engine)
    monkeypatch.setattr(accounts, "verify_google", fake_google(sub, email, name))
    r = client.post("/api/v1/auth/google", json={"credential": "x"})
    assert r.status_code == 200, r.text
    return r.json()


def test_each_google_account_gets_its_own_user_and_device(monkeypatch):
    a = sign_in(monkeypatch, "sub-a", "a@example.com", "Asha")
    b = sign_in(monkeypatch, "sub-b", "b@example.com", "Bala")
    assert a["user"]["id"] != b["user"]["id"]
    assert a["user"]["device_id"] != b["user"]["device_id"]
    again = sign_in(monkeypatch, "sub-a", "a@example.com", "Asha")
    assert again["user"]["id"] == a["user"]["id"]


def test_me_needs_a_farmer_token(monkeypatch):
    a = sign_in(monkeypatch, "sub-c", "c@example.com", "Chitra")
    assert client.get("/api/v1/me").status_code == 401
    assert client.get("/api/v1/me", headers={"Authorization": "Bearer nope"}).status_code == 401
    ok = client.get("/api/v1/me", headers={"Authorization": f"Bearer {a['access_token']}"})
    assert ok.status_code == 200 and ok.json()["email"] == "c@example.com"


def test_farmer_token_cannot_open_officer_routes(monkeypatch):
    a = sign_in(monkeypatch, "sub-d", "d@example.com", "Dev")
    r = client.get("/api/v1/clusters", headers={"Authorization": f"Bearer {a['access_token']}"})
    assert r.status_code == 401


def test_google_not_configured_is_a_clear_error(monkeypatch):
    monkeypatch.delenv("GOOGLE_CLIENT_ID", raising=False)
    r = client.post("/api/v1/auth/google", json={"credential": "x"})
    assert r.status_code == 503


def test_token_for_another_app_is_rejected(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "mine.apps.googleusercontent.com")

    class Reply:
        status_code = 200
        def json(self):
            return {"aud": "someone-else", "iss": "accounts.google.com", "email_verified": "true", "sub": "s"}

    monkeypatch.setattr(accounts.requests, "get", lambda *a, **k: Reply())
    r = client.post("/api/v1/auth/google", json={"credential": "x"})
    assert r.status_code == 401


def clean_accounts():
    """test.db survives between runs, so start from no accounts and no clusters."""
    from app import models
    from app.db import SessionLocal
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        db.query(models.User).delete()
        db.query(models.Cluster).delete()
        db.commit()


def test_register_login_and_wrong_password():
    clean_accounts()
    email = "new.farmer@example.com"
    client.post("/api/v1/auth/register", json={"name": "Nila", "email": email, "password": "longenough"})
    ok = client.post("/api/v1/auth/login", json={"email": email.upper(), "password": "longenough"})
    assert ok.status_code == 200 and ok.json()["user"]["name"] == "Nila"
    assert client.post("/api/v1/auth/login", json={"email": email, "password": "wrong-pass"}).status_code == 401
    assert client.post("/api/v1/auth/register", json={"name": "N", "email": email, "password": "longenough"}).status_code == 409
    assert client.post("/api/v1/auth/register", json={"name": "N", "email": "bad", "password": "longenough"}).status_code == 422
    assert client.post("/api/v1/auth/register", json={"name": "N", "email": "x@y.co", "password": "short"}).status_code == 422


def test_confirmed_cluster_reaches_a_nearby_farmer_only():
    from datetime import datetime, timezone
    from app import models
    from app.db import SessionLocal
    from app.privacy import snap

    clean_accounts()
    near = client.post("/api/v1/auth/register", json={"name": "Near", "email": "near@example.com", "password": "longenough"}).json()
    far = client.post("/api/v1/auth/register", json={"name": "Far", "email": "far@example.com", "password": "longenough"}).json()
    h = lambda s: {"Authorization": f"Bearer {s['access_token']}"}
    lat, lon = 17.385, 78.486
    assert client.put("/api/v1/me/location", json={"lat": lat, "lon": lon}, headers=h(near)).status_code == 200
    assert client.put("/api/v1/me/location", json={"lat": 28.6, "lon": 77.2}, headers=h(far)).status_code == 200
    assert client.get("/api/v1/me/alerts", headers=h(near)).json()["alerts"] == []
    _, clat, clon = snap(lat, lon)
    with SessionLocal() as db:
        db.add(models.Cluster(disease="Tomato___Late_blight", cell_lat=clat, cell_lon=clon, n_cases=3, status="confirmed",
                              crop="tomato", radius_km=1.0, n_farmers=3, avg_severity=None, detection_ids="[]",
                              last_case_at=datetime.now(timezone.utc), decided_at=datetime.now(timezone.utc), decided_by="officer"))
        db.commit()
    got = client.get("/api/v1/me/alerts", headers=h(near)).json()["alerts"]
    assert len(got) == 1 and got[0]["disease"].lower().startswith("tomato")
    assert client.get("/api/v1/me/alerts", headers=h(far)).json()["alerts"] == []


def _leaf_png() -> bytes:
    import io
    from PIL import Image
    buffer = io.BytesIO()
    Image.new("RGB", (64, 64), (40, 140, 40)).save(buffer, "PNG")
    return buffer.getvalue()


def test_diagnose_uses_the_farm_area_saved_on_the_account(monkeypatch):
    from app import main, models
    from app.db import SessionLocal

    clean_accounts()
    monkeypatch.setattr(main.ml_adapter, "predict", lambda raw, crop: ("Tomato___Late_blight", 0.95, 30.0, None))
    farmer = client.post("/api/v1/auth/register", json={"name": "Asha", "email": "asha@example.com", "password": "longenough"}).json()
    headers = {"Authorization": f"Bearer {farmer['access_token']}"}

    def scan():
        return client.post("/api/v1/diagnose", data={"crop": "tomato", "consent": "true"},
                           files={"image": ("leaf.png", _leaf_png(), "image/png")}, headers=headers).json()

    assert scan()["stored"] is False  # no farm location yet, so nothing is shared
    client.put("/api/v1/me/location", json={"lat": 13.1439, "lon": 79.9089}, headers=headers)  # demo village Farmer A
    assert scan()["stored"] is True
    with SessionLocal() as db:
        latest = db.query(models.Detection).order_by(models.Detection.id.desc()).first()
        assert latest.cell == "1314_7990" and latest.simulated is False
    assert len(client.get("/api/v1/me/diagnoses", headers=headers).json()) == 1


def test_deleted_account_is_signed_out():
    from app import models
    from app.db import SessionLocal

    clean_accounts()
    farmer = client.post("/api/v1/auth/register", json={"name": "Gone", "email": "gone@example.com", "password": "longenough"}).json()
    with SessionLocal() as db:
        db.query(models.User).delete()
        db.commit()
    r = client.get("/api/v1/me/alerts", headers={"Authorization": f"Bearer {farmer['access_token']}"})
    assert r.status_code == 401
