import json, unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from outbreak.clustering import find_clusters
from outbreak.grid import cell_to_latlon, haversine_km, latlon_to_cell
from outbreak.models import CONFIRMED, DISMISSED, PENDING, Detection, PushSub
from outbreak.repository import InMemoryRepository
from outbreak.service import OutbreakService
from outbreak.simulator import demo_scenario, simulate_outbreak
from risk.engine import RiskService
from risk.openmeteo import WeatherSummary, summarize
from risk.rules import crop_of_disease, normalize_crop, weather_risk

NOW = datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)
WET = WeatherSummary(18, 92, 80, 40, 20)
DRY = WeatherSummary(38, 30, 0, 0, 5)
BASE = (13.0827, 80.2707)


def det(dev, lat, lon, disease="Tomato___Late_blight", consent=True, age_h=3):
    return Detection(0, dev, "Tomato", disease, 0.5, 0.9, latlon_to_cell(lat, lon),
                     NOW - timedelta(hours=age_h), consent)


def make(sender=None, **kw):
    repo = InMemoryRepository()
    repo.add_detections(demo_scenario(*BASE, now=NOW))
    svc = OutbreakService(repo, push_sender=sender, now_fn=lambda: NOW, min_cases=2, min_farmers=2, **kw)
    return repo, svc


class Grid(unittest.TestCase):
    def test_roundtrip_and_distance(self):
        lat, lon = cell_to_latlon(latlon_to_cell(*BASE))
        self.assertLess(haversine_km(lat, lon, *BASE), 1.0)
        self.assertAlmostEqual(haversine_km(0, 0, 0, 1), 111.2, delta=0.5)


class Clustering(unittest.TestCase):
    def test_demo_scenario_ab_cluster_c_excluded(self):
        repo, _ = make()
        c = find_clusters(repo.detections, 5, 2, 2)
        self.assertEqual(len(c), 1)
        self.assertEqual(c[0].n_farmers, 2)
        self.assertNotIn(3, c[0].detection_ids)           # farmer C (25 km away)

    def test_one_farmer_many_reports_is_not_an_outbreak(self):
        ds = [det("same", *BASE) for _ in range(4)]
        self.assertEqual(find_clusters(ds, 5, 2, 2), [])

    def test_no_consent_never_clusters(self):
        ds = [det("a", *BASE, consent=False), det("b", BASE[0], BASE[1] + .01, consent=False)]
        self.assertEqual(find_clusters(ds, 5, 2, 2), [])

    def test_diseases_not_mixed(self):
        ds = [det("a", *BASE), det("b", BASE[0], BASE[1] + .01, disease="Tomato___Bacterial_spot")]
        self.assertEqual(find_clusters(ds, 5, 2, 2), [])

    def test_readme_default_needs_three_farmers(self):
        repo, _ = make()
        self.assertEqual(find_clusters(repo.detections, 5, 3, 3), [])


class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.sent = []
        def sender(subscription_info, data, **kw):
            status_by_endpoint = {"dead-410": 410, "dead-404": 404, "failed": 500}
            status = status_by_endpoint.get(subscription_info["endpoint"])
            if status is not None:
                error = Exception()
                error.response = SimpleNamespace(status_code=status)
                raise error
            self.sent.append((subscription_info["endpoint"], json.loads(data)))
        self.repo, self.svc = make(sender)
        far = latlon_to_cell(BASE[0] + 25 / 111, BASE[1])
        near = latlon_to_cell(*BASE)
        self.repo.subs = [PushSub("A", near, "ep-A", "k", "a"), PushSub("B", near, "ep-B", "k", "a"),
                          PushSub("C", far, "ep-C", "k", "a"), PushSub("D", near, "dead-410", "k", "a"),
                          PushSub("E", near, "dead-404", "k", "a"), PushSub("F", near, "failed", "k", "a")]

    def test_run_creates_pending_and_is_idempotent(self):
        r1 = self.svc.run_clustering()
        r2 = self.svc.run_clustering()
        self.assertEqual(len(r1["created"]), 1)
        self.assertEqual((r2["created"], len(r2["updated"])), ([], 1))
        self.assertEqual(len(self.svc.list_clusters(PENDING)), 1)
        self.assertEqual(self.sent, [])                    # nothing pushed before officer decision

    def test_confirm_pushes_only_inside_radius_and_cleans_dead_subs(self):
        self.svc.run_clustering()
        cid = self.svc.list_clusters(PENDING)[0].id
        res = self.svc.verify(cid, "confirm", "officer1")
        self.assertEqual(res["cluster"].status, CONFIRMED)
        self.assertEqual(res["notified"], 2)
        self.assertEqual(sorted(e for e, _ in self.sent), ["ep-A", "ep-B"])   # C (far) gets nothing
        self.assertTrue(self.sent[0][1]["simulated"])
        self.assertIn("[SIMULATED]", self.sent[0][1]["body"])
        endpoints = [s.endpoint for s in self.repo.subs]
        self.assertNotIn("dead-410", endpoints)
        self.assertNotIn("dead-404", endpoints)
        self.assertIn("failed", endpoints)
        self.assertEqual(len(self.repo.alerts), 1)

    def test_dismiss_sends_nothing_and_is_not_recreated(self):
        self.svc.run_clustering()
        cid = self.svc.list_clusters()[0].id
        self.assertEqual(self.svc.verify(cid, "dismiss")["notified"], 0)
        self.assertEqual(self.sent, [])
        self.svc.run_clustering()
        self.assertEqual([c.status for c in self.svc.list_clusters()], [DISMISSED])

    def test_cannot_verify_twice_or_unknown(self):
        self.svc.run_clustering()
        cid = self.svc.list_clusters()[0].id
        self.svc.verify(cid, "confirm")
        with self.assertRaises(ValueError): self.svc.verify(cid, "confirm")
        with self.assertRaises(LookupError): self.svc.verify(999, "confirm")
        with self.assertRaises(ValueError): self.svc.verify(cid, "maybe")

    def test_alerts_endpoint_logic(self):
        self.svc.run_clustering()
        near, far = latlon_to_cell(*BASE), latlon_to_cell(BASE[0] + 25 / 111, BASE[1])
        self.assertEqual(self.svc.alerts_for_cell(near), [])          # pending is not shown
        self.svc.verify(self.svc.list_clusters()[0].id, "confirm")
        self.assertEqual(len(self.svc.alerts_for_cell(near)), 1)
        self.assertEqual(self.svc.alerts_for_cell(far), [])


class Risk(unittest.TestCase):
    def rs(self, w, repo=None):
        def fetch(a, b):
            if w is None: raise RuntimeError("down")
            return w
        return RiskService(repo or InMemoryRepository(), fetch, lambda: NOW)

    def test_wet_beats_dry(self):
        cell = latlon_to_cell(*BASE)
        wet, dry = self.rs(WET).risk("Tomato", cell), self.rs(DRY).risk("Tomato", cell)
        self.assertEqual(wet["level"], "High"); self.assertEqual(dry["level"], "Low")
        self.assertTrue(wet["reasons"])

    def test_confirmed_outbreak_nearby_raises_risk(self):
        repo, svc = make()
        svc.run_clustering(); svc.verify(svc.list_clusters()[0].id, "confirm")
        r = self.rs(DRY, repo).risk("Tomato", latlon_to_cell(*BASE))
        self.assertEqual(r["level"], "Medium"); self.assertEqual(len(r["nearby_confirmed"]), 1)
        self.assertEqual(self.rs(DRY, repo).risk("Potato", latlon_to_cell(*BASE))["nearby_confirmed"], [])

    def test_weather_down_does_not_crash(self):
        r = self.rs(None).risk("Tomato", latlon_to_cell(*BASE))
        self.assertEqual(r["level"], "Low"); self.assertIn("unavailable", r["reasons"][0])

    def test_crop_names_and_payload(self):
        self.assertEqual(normalize_crop("Pepper,_bell"), "pepper")
        self.assertEqual(normalize_crop("Corn_(maize)"), "corn")
        self.assertEqual(crop_of_disease("Tomato___Late_blight"), "tomato")
        s = summarize({"hourly": {"temperature_2m": [20, 22], "relative_humidity_2m": [90, 70],
                                  "precipitation": [1.0, .5], "wind_speed_10m": [5, 12]}})
        self.assertEqual((s.total_rain_mm, s.humid_hours_pct), (1.5, 50.0))
        self.assertGreater(weather_risk("Tomato___Late_blight", WET).score, .6)


class Simulator(unittest.TestCase):
    def test_simulated_outbreak_is_labelled_and_clusters(self):
        ds = simulate_outbreak(*BASE, "Potato___Early_blight", "Potato", 5, now=NOW)
        self.assertTrue(all(d.simulated for d in ds))
        c = find_clusters(ds, 5, 3, 3)
        self.assertEqual(len(c), 1); self.assertTrue(c[0].simulated)


class SQLiteBackend(unittest.TestCase):
    """Same flow as Lifecycle, but through the SQLite default storage."""
    def test_full_flow_on_sqlite(self):
        from outbreak.sqlite_repo import SQLiteRepository
        sent = []
        repo = SQLiteRepository(":memory:")
        repo.add_detections(demo_scenario(*BASE, now=NOW))
        near = latlon_to_cell(*BASE)
        far = latlon_to_cell(BASE[0] + 25 / 111, BASE[1])
        for n, cell in (("A", near), ("B", near), ("C", far)):
            repo.add_subscription(PushSub(n, cell, f"ep-{n}", "k", "a"))
        svc = OutbreakService(repo, push_sender=lambda subscription_info, data, **kw: sent.append(subscription_info["endpoint"]),
                              now_fn=lambda: NOW, min_cases=2, min_farmers=2)
        self.assertEqual(len(svc.run_clustering()["created"]), 1)
        self.assertEqual(svc.run_clustering()["created"], [])               # idempotent
        cid = svc.list_clusters(PENDING)[0].id
        self.assertEqual(svc.verify(cid, "confirm", "o1")["notified"], 2)
        self.assertEqual(sorted(sent), ["ep-A", "ep-B"])
        self.assertEqual(len(svc.alerts_for_cell(near)), 1)
        self.assertEqual(svc.alerts_for_cell(far), [])
        self.assertEqual(svc.list_clusters(CONFIRMED)[0].reviewed_by, "o1")
        with self.assertRaises(ValueError): svc.verify(cid, "dismiss")
        r = RiskService(repo, lambda a, b: DRY, lambda: NOW).risk("Tomato", near)
        self.assertEqual(r["level"], "Medium")


if __name__ == "__main__":
    unittest.main(verbosity=2)
