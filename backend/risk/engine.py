"""GET /risk: crop + cell -> Low / Medium / High from forecast + nearby verified clusters."""
from datetime import timedelta
from typing import Callable, Optional

from outbreak import config
from outbreak.grid import cell_to_latlon, haversine_km
from outbreak.models import CONFIRMED, aware
from outbreak.repository import Repository
from risk.rules import CROP_DISEASES, crop_of_disease, normalize_crop, weather_risk

LOW, MEDIUM, HIGH = "Low", "Medium", "High"


def level_for(score: float) -> str:
    return HIGH if score >= 0.55 else MEDIUM if score >= 0.30 else LOW


class RiskService:
    def __init__(self, repo: Repository, weather_fetcher: Callable, now_fn: Callable,
                 radius_km: Optional[float] = None, window_days: Optional[int] = None):
        self.repo, self.fetch, self.now = repo, weather_fetcher, now_fn
        self.radius_km = config.ALERT_RADIUS_KM if radius_km is None else radius_km
        self.window_days = config.WINDOW_DAYS if window_days is None else window_days

    def risk(self, crop: str, cell: str) -> dict:
        crop_n = normalize_crop(crop)
        lat, lon = cell_to_latlon(cell)
        reasons, weather_score, top = [], 0.0, None

        try:
            w = self.fetch(lat, lon)
            names = CROP_DISEASES.get(crop_n, ["unknown"])
            scored = [(weather_risk(f"{crop_n}___{n}", w), n) for n in names]
            best, top = max(scored, key=lambda s: s[0].score)
            weather_score = best.score
            reasons += [f"{top.replace('_', ' ')}: {r}" for r in best.reasons] or ["Forecast is not favourable for disease"]
        except Exception:
            reasons.append("Weather forecast unavailable - risk is based on nearby cases only")

        cutoff = aware(self.now()) - timedelta(days=self.window_days)
        nearby = []
        for c in self.repo.list_clusters(CONFIRMED):
            d = haversine_km(c.lat, c.lon, lat, lon)
            if crop_of_disease(c.disease) == crop_n and d <= self.radius_km and aware(c.last_case_at) >= cutoff:
                nearby.append({"cluster_id": c.id, "disease": c.disease, "distance_km": round(d, 1),
                               "n_farmers": c.n_farmers, "simulated": c.simulated})

        score = weather_score
        if nearby:
            score = min(1.0, score + 0.30)
            reasons.append(f"{len(nearby)} officer-confirmed outbreak(s) within {self.radius_km:.0f} km")
        level = level_for(score)
        if nearby and level == LOW:
            level = MEDIUM                    # a confirmed outbreak next door is never 'Low'
        return {"crop": crop_n, "cell": cell, "level": level, "score": round(score, 3),
                "top_disease": top, "reasons": reasons, "nearby_confirmed": nearby}
