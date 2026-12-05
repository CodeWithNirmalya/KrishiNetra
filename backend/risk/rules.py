"""Rule-based weather risk per disease family. Transparent: every score carries reasons.

!! The thresholds below are working defaults. README requires that thresholds cite
published agronomy sources: fill `source` for each family (e.g. state agri-university
extension sheets) before the final report. Nothing here is a validated model."""
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from risk.openmeteo import WeatherSummary

# family -> ideal temp band (C), weights for humidity / rain / wind, source
FAMILIES: Dict[str, dict] = {
    "late_blight":   {"temp": (10, 24), "hum": .45, "rain": .35, "wind": .20, "source": "TODO cite"},
    "early_blight":  {"temp": (24, 32), "hum": .40, "rain": .30, "wind": .30, "source": "TODO cite"},
    "bacterial":     {"temp": (25, 35), "hum": .35, "rain": .40, "wind": .25, "source": "TODO cite"},
    "mildew":        {"temp": (15, 28), "hum": .55, "rain": .10, "wind": .35, "source": "TODO cite"},
    "rust":          {"temp": (15, 28), "hum": .50, "rain": .25, "wind": .25, "source": "TODO cite"},
    "leaf_spot":     {"temp": (22, 32), "hum": .40, "rain": .40, "wind": .20, "source": "TODO cite"},
    "scab":          {"temp": (10, 24), "hum": .40, "rain": .45, "wind": .15, "source": "TODO cite"},
    "rot":           {"temp": (20, 30), "hum": .45, "rain": .40, "wind": .15, "source": "TODO cite"},
    "virus":         {"temp": (25, 35), "hum": .10, "rain": .10, "wind": .80, "source": "TODO cite"},  # vector spread
    "default":       {"temp": (18, 30), "hum": .45, "rain": .35, "wind": .20, "source": "TODO cite"},
}

# crop -> diseases to watch (README class list; family decides which rule applies)
CROP_DISEASES: Dict[str, List[str]] = {
    "tomato": ["Late_blight", "Early_blight", "Bacterial_spot", "Septoria_leaf_spot", "Yellow_Leaf_Curl_Virus"],
    "potato": ["Early_blight", "Late_blight"],
    "apple": ["Apple_scab", "Black_rot", "Cedar_apple_rust"],
    "grape": ["Black_rot", "Esca", "Leaf_blight"],
    "corn": ["Common_rust", "Northern_Leaf_Blight", "Cercospora_leaf_spot"],
    "pepper": ["Bacterial_spot"],
    "cherry": ["Powdery_mildew"],
    "peach": ["Bacterial_spot"],
    "strawberry": ["Leaf_scorch"],
}
ALIASES = {"maize": "corn", "bell": "pepper", "capsicum": "pepper"}


def normalize_crop(crop: str) -> str:
    c = crop.lower().replace("_", " ").replace(",", " ")
    for key in list(CROP_DISEASES) + list(ALIASES):
        if key in c:
            return ALIASES.get(key, key)
    return c.strip()


def crop_of_disease(disease: str) -> str:
    return normalize_crop(disease.split("___")[0])


def family_for(disease: str) -> str:
    d = disease.lower().replace(" ", "_")
    if "late_blight" in d:
        return "late_blight"
    if "early_blight" in d:
        return "early_blight"
    for key in ("bacterial", "mildew", "rust", "leaf_spot", "scab", "rot", "virus"):
        if key in d:
            return key
    if "cercospora" in d or "septoria" in d:
        return "leaf_spot"
    return "default"


@dataclass
class WeatherRisk:
    score: float
    reasons: List[str] = field(default_factory=list)


def _ramp(x, lo, hi):
    return max(0.0, min(1.0, (x - lo) / (hi - lo)))


def weather_risk(disease: str, w: WeatherSummary) -> WeatherRisk:
    rule = FAMILIES[family_for(disease)]
    lo, hi = rule["temp"]
    reasons = []
    if lo <= w.avg_temp_c <= hi:
        t_fit = 1.0
        reasons.append(f"Temperature {w.avg_temp_c:.0f}C suits it ({lo}-{hi}C)")
    else:
        gap = (lo - w.avg_temp_c) if w.avg_temp_c < lo else (w.avg_temp_c - hi)
        t_fit = max(0.0, 1 - gap / 8)
    h = max(_ramp(w.avg_humidity, 60, 95), _ramp(w.humid_hours_pct, 20, 70))
    r = _ramp(w.total_rain_mm, 2, 30)
    wd = _ramp(w.max_wind_kmh, 10, 35)
    if h >= .6:
        reasons.append(f"High humidity (avg {w.avg_humidity:.0f}%, {w.humid_hours_pct:.0f}% of hours >= 85%)")
    if r >= .5:
        reasons.append(f"Significant rain ({w.total_rain_mm:.0f} mm)")
    if wd >= .5:
        reasons.append(f"Strong wind ({w.max_wind_kmh:.0f} km/h) can spread spores or insect vectors")
    return WeatherRisk(score=round(t_fit * (rule["hum"] * h + rule["rain"] * r + rule["wind"] * wd), 3),
                       reasons=reasons)
