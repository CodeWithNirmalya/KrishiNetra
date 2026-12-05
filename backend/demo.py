"""Live demo: talks to the running API on :8000 and prints every step."""
import io, httpx
from PIL import Image
B = "http://127.0.0.1:8000"
def leaf():
    b = io.BytesIO(); Image.new("RGB", (128, 128), (40, 140, 40)).save(b, "PNG"); return b.getvalue()
def step(t): print("\n=== " + t + " ===")
c = httpx.Client(timeout=30)
step("1. Health"); print(c.get(B + "/health").json())
step("2. Register device (village near Kolkata)")
d = c.post(B + "/api/v1/devices", json={"village": "Demo Village A", "lat": 22.5726, "lon": 88.3639}).json(); print(d)
step("3. Diagnose a leaf photo (consent given)")
r = c.post(B + "/api/v1/diagnose", files={"image": ("leaf.png", leaf(), "image/png")},
           data={"crop": "Tomato", "consent": "true", "device_id": d["device_id"], "lat": "22.5726", "lon": "88.3639"}).json()
r.pop("heatmap_b64", None); print(r)
step("4. Push subscription"); print(c.post(B + "/api/v1/push/subscribe", json={"device_id": d["device_id"], "endpoint": "https://example.com/push/1", "p256dh": "key", "auth": "auth", "lat": 22.5726, "lon": 88.3639}).json())
step("5. Officer login (wrong, then right)")
print(c.post(B + "/api/v1/officer/login", json={"username": "officer", "password": "wrong"}).status_code, "<- expected 401")
print("token received:", "access_token" in c.post(B + "/api/v1/officer/login", json={"username": "officer", "password": "officer123"}).json())
step("6. Non-image upload is rejected"); print(c.post(B + "/api/v1/diagnose", files={"image": ("a.txt", b"hi", "text/plain")}, data={"crop": "Tomato"}).status_code, "<- expected 415")
step("7. Delete my data"); print(c.delete(B + "/api/v1/devices/" + d["device_id"] + "/data").json())
print("\nDONE. Open http://127.0.0.1:8000/docs to try it in the browser.")
