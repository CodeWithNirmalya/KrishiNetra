"""End-to-end W3 demo with NO database server and NO browser:  python demo.py
(Push is printed instead of sent. Set W3_DEMO_MODE=1 is not needed: thresholds are passed here.)"""
from datetime import datetime, timezone

from outbreak.grid import latlon_to_cell
from outbreak.models import PushSub
from outbreak.simulator import demo_scenario
from outbreak.service import OutbreakService
from outbreak.sqlite_repo import SQLiteRepository
from risk.engine import RiskService
from risk.openmeteo import WeatherClient

BASE = (13.0827, 80.2707)


def fake_push(subscription_info, data, **kw):
    print(f"   PUSH -> {subscription_info['endpoint']}: {data}")


repo = SQLiteRepository(":memory:")
repo.add_detections(demo_scenario(*BASE))
cells = {"A": latlon_to_cell(*BASE), "B": latlon_to_cell(BASE[0], BASE[1] + 2 / 108.9),
         "C": latlon_to_cell(BASE[0] + 25 / 111, BASE[1])}
for name, cell in cells.items():
    repo.add_subscription(PushSub(f"sim-farmer-{name}", cell, f"endpoint-{name}", "k", "a"))

now = lambda: datetime.now(timezone.utc)
outbreak = OutbreakService(repo, push_sender=fake_push, now_fn=now, min_cases=2, min_farmers=2)

print("1. Clustering ->", outbreak.run_clustering())
pending = outbreak.list_clusters("pending")
print("2. Officer queue:", [(c.id, c.disease, c.n_farmers, "SIMULATED" if c.simulated else "") for c in pending])
print("3. Officer confirms (push goes only to farmers inside 5 km):")
print("   notified:", outbreak.verify(pending[0].id, "confirm", "officer-1")["notified"])
for name in "ABC":
    print(f"4. /alerts for farmer {name}:", [a["distance_km"] for a in outbreak.alerts_for_cell(cells[name])])

risk = RiskService(repo, WeatherClient().get, now)
r = risk.risk("Tomato", cells["A"])
print("5. /risk Tomato at farmer A:", r["level"], "-", r["reasons"])
