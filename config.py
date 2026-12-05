import os

# Demo mode = 2 cases / 2 farmers (README: "demo: 2 cases"). Set W3_DEMO_MODE=1 for the live demo.
DEMO_MODE = os.getenv("W3_DEMO_MODE", "0") == "1"

EPS_KM = float(os.getenv("CLUSTER_EPS_KM", "5"))              # README default: 5 km
WINDOW_DAYS = int(os.getenv("CLUSTER_WINDOW_DAYS", "7"))      # README default: 7 days
MIN_CASES = int(os.getenv("CLUSTER_MIN_CASES", "2" if DEMO_MODE else "3"))
MIN_FARMERS = int(os.getenv("CLUSTER_MIN_FARMERS", "2" if DEMO_MODE else "3"))
ALERT_RADIUS_KM = float(os.getenv("ALERT_RADIUS_KM", str(EPS_KM)))
RUN_EVERY_MINUTES = int(os.getenv("RUN_EVERY_MINUTES", "30"))

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
WEATHER_TIMEOUT_S = 10
WEATHER_CACHE_MINUTES = 60

VAPID_PRIVATE_KEY = os.getenv("VAPID_PRIVATE_KEY", "")
VAPID_CLAIMS_SUB = os.getenv("VAPID_CLAIMS_SUB", "mailto:admin@krishinetra.example")
