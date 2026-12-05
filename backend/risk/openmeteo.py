"""Open-Meteo client (free, no key). Check Open-Meteo's terms of use before launch (README)."""
import time
from dataclasses import dataclass

import requests

from outbreak import config


@dataclass
class WeatherSummary:
    avg_temp_c: float
    avg_humidity: float
    humid_hours_pct: float     # % of hours with RH >= 85 (leaf-wetness proxy)
    total_rain_mm: float
    max_wind_kmh: float


def summarize(payload: dict) -> WeatherSummary:
    h = payload["hourly"]
    temps = [x for x in h["temperature_2m"] if x is not None]
    hum = [x for x in h["relative_humidity_2m"] if x is not None]
    rain = [x for x in h["precipitation"] if x is not None]
    wind = [x for x in h["wind_speed_10m"] if x is not None]
    return WeatherSummary(
        avg_temp_c=sum(temps) / len(temps), avg_humidity=sum(hum) / len(hum),
        humid_hours_pct=100.0 * sum(1 for x in hum if x >= 85) / len(hum),
        total_rain_mm=sum(rain), max_wind_kmh=max(wind) if wind else 0.0)


class WeatherClient:
    """Forecast + last 2 days, cached per ~1 km cell so the API never hammers Open-Meteo."""
    def __init__(self, session=requests, ttl_minutes=None):
        self.session = session
        self.ttl = 60 * (config.WEATHER_CACHE_MINUTES if ttl_minutes is None else ttl_minutes)
        self._cache = {}

    def get(self, lat: float, lon: float) -> WeatherSummary:
        key = (round(lat, 2), round(lon, 2))
        hit = self._cache.get(key)
        if hit and time.time() - hit[0] < self.ttl:
            return hit[1]
        r = self.session.get(config.OPEN_METEO_URL, timeout=config.WEATHER_TIMEOUT_S, params={
            "latitude": lat, "longitude": lon, "past_days": 2, "forecast_days": 3, "timezone": "auto",
            "hourly": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"})
        r.raise_for_status()
        w = summarize(r.json())
        self._cache[key] = (time.time(), w)
        return w
