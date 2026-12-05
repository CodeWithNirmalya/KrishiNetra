"""Simulated detections for demo and tuning. Everything created here has simulated=True
and is labelled [SIMULATED] wherever it is shown (README requirement)."""
import math
import random
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from .grid import latlon_to_cell
from .models import Detection


def _offset(lat, lon, north_km, east_km):
    return lat + north_km / 111.0, lon + east_km / (111.0 * math.cos(math.radians(lat)))


def simulate_outbreak(lat, lon, disease, crop, n_farmers, spread_km=2.0, now: Optional[datetime] = None,
                      seed=1, prefix="sim") -> List[Detection]:
    rng, now = random.Random(seed), now or datetime.now(timezone.utc)
    out = []
    for i in range(n_farmers):
        r, th = rng.uniform(0, spread_km), rng.uniform(0, 2 * math.pi)
        la, lo = _offset(lat, lon, r * math.sin(th), r * math.cos(th))
        out.append(Detection(id=0, device_id=f"{prefix}-{seed}-{i}", crop=crop, disease=disease,
                             severity=round(rng.uniform(0.2, 0.7), 2), confidence=round(rng.uniform(0.8, 0.97), 2),
                             cell=latlon_to_cell(la, lo), created_at=now - timedelta(hours=rng.uniform(0, 48)),
                             consent=True, simulated=True))
    return out


def demo_scenario(lat=13.0827, lon=80.2707, disease="Tomato___Late_blight", crop="Tomato",
                  now: Optional[datetime] = None) -> List[Detection]:
    """README demo: Farmer A and B ~2 km apart, Farmer C >= 20 km away (outside the 5 km radius)."""
    now = now or datetime.now(timezone.utc)
    spots = {"A": (0, 0), "B": (0, 2.0), "C": (25.0, 0)}       # (north_km, east_km)
    out = []
    for name, (n, e) in spots.items():
        la, lo = _offset(lat, lon, n, e)
        out.append(Detection(id=0, device_id=f"sim-farmer-{name}", crop=crop, disease=disease, severity=0.45,
                             confidence=0.9, cell=latlon_to_cell(la, lo), created_at=now - timedelta(hours=3),
                             consent=True, simulated=True))
    return out
