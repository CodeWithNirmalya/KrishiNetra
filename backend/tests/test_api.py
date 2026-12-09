
import io
import jwt
import os
from types import SimpleNamespace

os.environ["DATABASE_URL"] = "sqlite:///./test.db"

from PIL import Image
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from app.main import app
from app import ml_adapter
from api_w3 import get_services


def img():
    b = io.BytesIO()
    Image.new("RGB", (64, 64), (40, 140, 40)).save(b, "PNG")
    return b.getvalue()


def configure_production_auth(monkeypatch, username="configured-officer"):
    secret = "test-signing-key-" + ("x" * 32)
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("JWT_SECRET", secret)
    monkeypatch.setenv("OFFICER_USER", username)
    monkeypatch.setenv("OFFICER_PASS", "test-password")
    return secret, username


def assert_token_rejected(token):
    from app.auth import require_officer

    with pytest.raises(HTTPException) as exc_info:
        require_officer("Bearer " + token)
    assert exc_info.value.status_code == 401


def test_flow(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.delenv("JWT_SECRET", raising=False)
    monkeypatch.delenv("OFFICER_USER", raising=False)
    monkeypatch.delenv("OFFICER_PASS", raising=False)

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


def test_officer_guard(monkeypatch):
    from app.auth import require_officer, make_token
    import pytest
    from fastapi import HTTPException

    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.delenv("JWT_SECRET", raising=False)
    monkeypatch.delenv("OFFICER_USER", raising=False)
    monkeypatch.delenv("OFFICER_PASS", raising=False)
    assert require_officer(
        "Bearer " + make_token("officer")
    ) == "officer"

    with pytest.raises(HTTPException):
        require_officer("Bearer bad")


def test_missing_production_auth_configuration_fails_safely(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("JWT_SECRET", raising=False)
    monkeypatch.delenv("OFFICER_USER", raising=False)
    monkeypatch.delenv("OFFICER_PASS", raising=False)

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/officer/login",
            json={"username": "officer", "password": "not-a-real-password"},
        )
        protected_response = client.get("/api/v1/clusters")

    assert response.status_code == 503
    assert response.json()["detail"] == "Officer authentication is not configured"
    assert protected_response.status_code == 503


def test_verification_uses_authenticated_officer_not_body_value(monkeypatch):
    from app.auth import make_token

    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.delenv("JWT_SECRET", raising=False)
    monkeypatch.setenv("OFFICER_USER", "authenticated-officer")
    monkeypatch.delenv("OFFICER_PASS", raising=False)

    calls = []

    class FakeOutbreak:
        def verify(self, cluster_id, decision, officer_id):
            calls.append((cluster_id, decision, officer_id))
            return {
                "cluster": SimpleNamespace(id=cluster_id, reviewed_by=officer_id),
                "notified": 0,
            }

    monkeypatch.setitem(
        app.dependency_overrides,
        get_services,
        lambda: (FakeOutbreak(), None),
    )
    token = make_token("authenticated-officer")

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/clusters/7/verify",
            headers={"Authorization": f"Bearer {token}"},
            json={"decision": "confirm", "officer_id": "untrusted-body-value"},
        )

    assert response.status_code == 200
    assert calls == [(7, "confirm", "authenticated-officer")]
    assert response.json()["cluster"]["reviewed_by"] == "authenticated-officer"


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("JWT_SECRET", " " * 32),
        ("OFFICER_USER", " \t "),
        ("OFFICER_PASS", "\n "),
    ],
)
def test_whitespace_only_production_auth_configuration_is_rejected(
    monkeypatch, name, value
):
    from app.auth import AuthenticationConfigurationError, _auth_settings

    configure_production_auth(monkeypatch)
    monkeypatch.setenv(name, value)

    with pytest.raises(AuthenticationConfigurationError):
        _auth_settings()


def test_token_without_expiry_is_rejected(monkeypatch):
    secret, username = configure_production_auth(monkeypatch)
    token = jwt.encode(
        {"sub": username, "role": "officer"},
        secret,
        algorithm="HS256",
    )

    assert_token_rejected(token)


def test_expired_token_is_rejected(monkeypatch):
    secret, username = configure_production_auth(monkeypatch)
    token = jwt.encode(
        {"sub": username, "role": "officer", "exp": 0},
        secret,
        algorithm="HS256",
    )

    assert_token_rejected(token)


def test_token_with_invalid_signature_is_rejected(monkeypatch):
    _, username = configure_production_auth(monkeypatch)
    token = jwt.encode(
        {"sub": username, "role": "officer", "exp": 4102444800},
        "different-test-signing-key-" + ("y" * 32),
        algorithm="HS256",
    )

    assert_token_rejected(token)


def test_token_with_different_officer_subject_is_rejected(monkeypatch):
    secret, _ = configure_production_auth(monkeypatch)
    token = jwt.encode(
        {"sub": "different-officer", "role": "officer", "exp": 4102444800},
        secret,
        algorithm="HS256",
    )

    assert_token_rejected(token)


def test_valid_configured_officer_token_is_accepted(monkeypatch):
    from app.auth import require_officer

    secret, username = configure_production_auth(monkeypatch)
    token = jwt.encode(
        {"sub": username, "role": "officer", "exp": 4102444800},
        secret,
        algorithm="HS256",
    )

    assert require_officer("Bearer " + token) == username


def test_token_with_incorrect_role_is_rejected_by_protected_endpoint(monkeypatch):
    secret, username = configure_production_auth(monkeypatch)
    token = jwt.encode(
        {"sub": username, "role": "farmer", "exp": 4102444800},
        secret,
        algorithm="HS256",
    )

    with TestClient(app) as client:
        response = client.get(
            "/api/v1/clusters",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert response.status_code == 401

def test_device_diagnosis_history():
    with TestClient(app) as c:
        # Register a device
        device = c.post(
            "/api/v1/devices",
            json={"village": "Test Village"}
        )
        assert device.status_code == 200

        device_id = device.json()["device_id"]

        # Empty history should return an empty list
        response = c.get(
            f"/api/v1/devices/{device_id}/diagnoses"
        )
        assert response.status_code == 200
        assert response.json() == []

        # Unknown device should return 404
        response = c.get(
            "/api/v1/devices/unknown-device/diagnoses"
        )
        assert response.status_code == 404

        # Invalid limit should return 422
        response = c.get(
            f"/api/v1/devices/{device_id}/diagnoses?limit=101"
        )
        assert response.status_code == 422
