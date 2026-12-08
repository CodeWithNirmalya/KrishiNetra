"""Cluster lifecycle: Pending -> Confirmed (alert + push) / Dismissed (archived).
Push is sent ONLY after an officer confirms - never automatically."""
import logging
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from typing import Callable, List, Optional

from . import config
from .clustering import find_clusters
from .grid import cell_to_latlon, haversine_km
from .models import CONFIRMED, DISMISSED, PENDING, Alert, Cluster, aware
from .push import PushSendResult, send_push
from .repository import Repository

log = logging.getLogger(__name__)


def pretty(disease: str) -> str:
    crop, _, name = disease.partition("___")
    return f"{crop.replace('_', ' ')} - {name.replace('_', ' ')}" if name else disease.replace("_", " ")


class OutbreakService:
    def __init__(self, repo: Repository, push_sender: Optional[Callable] = None,
                 now_fn: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
                 eps_km=None, window_days=None, min_cases=None, min_farmers=None, alert_radius_km=None):
        self.repo, self.push_sender, self.now = repo, push_sender, now_fn
        self.eps_km = config.EPS_KM if eps_km is None else eps_km
        self.window_days = config.WINDOW_DAYS if window_days is None else window_days
        self.min_cases = config.MIN_CASES if min_cases is None else min_cases
        self.min_farmers = config.MIN_FARMERS if min_farmers is None else min_farmers
        self.alert_radius_km = config.ALERT_RADIUS_KM if alert_radius_km is None else alert_radius_km

    # ---- clustering (new detection / schedule / POST /clusters/run) ----
    def run_clustering(self) -> dict:
        now = aware(self.now())
        cands = find_clusters(self.repo.recent_detections(self.window_days, now),
                              self.eps_km, self.min_cases, self.min_farmers)
        existing = [c for c in self.repo.list_clusters()
                    if aware(c.last_case_at) >= now - timedelta(days=self.window_days)]
        created, updated = [], []
        for cand in cands:
            match = next((c for c in existing if c.disease == cand.disease and
                          haversine_km(c.lat, c.lon, cand.lat, cand.lon) <= self.eps_km), None)
            if match is None:
                c = self.repo.create_cluster(Cluster(
                    id=0, disease=cand.disease, crop=cand.crop, lat=cand.lat, lon=cand.lon,
                    radius_km=cand.radius_km, n_cases=cand.n_cases, n_farmers=cand.n_farmers,
                    avg_severity=cand.avg_severity, detection_ids=cand.detection_ids,
                    status=PENDING, created_at=now, last_case_at=cand.last_case_at,
                    simulated=cand.simulated))
                created.append(c.id)
            elif match.status != DISMISSED:         # a dismissed cluster is not recreated
                self.repo.update_cluster(replace(
                    match, lat=cand.lat, lon=cand.lon, radius_km=cand.radius_km,
                    n_cases=cand.n_cases, n_farmers=cand.n_farmers, avg_severity=cand.avg_severity,
                    detection_ids=cand.detection_ids, last_case_at=cand.last_case_at))
                updated.append(match.id)
        return {"created": created, "updated": updated}

    # ---- officer queue ----
    def list_clusters(self, status: Optional[str] = None) -> List[Cluster]:
        return sorted(self.repo.list_clusters(status), key=lambda c: c.created_at, reverse=True)

    def verify(self, cluster_id: int, decision: str, officer_id: Optional[str] = None) -> dict:
        if decision not in ("confirm", "dismiss"):
            raise ValueError("decision must be 'confirm' or 'dismiss'")
        c = self.repo.get_cluster(cluster_id)
        if c is None:
            raise LookupError("cluster not found")
        if c.status != PENDING:
            raise ValueError(f"cluster already {c.status}")
        now = aware(self.now())
        if decision == "dismiss":      # archived; its detections stay as labels for retraining
            c = replace(c, status=DISMISSED, reviewed_by=officer_id, reviewed_at=now)
            self.repo.update_cluster(c)
            return {"cluster": c, "notified": 0}

        c = replace(c, status=CONFIRMED, reviewed_by=officer_id, reviewed_at=now)
        self.repo.update_cluster(c)
        title, body = self._message(c)
        self.repo.save_alert(Alert(id=0, cluster_id=c.id, title=title, body=body, created_at=now))
        return {"cluster": c, "notified": self._notify(c, title, body)}

    def _message(self, c: Cluster):
        tag = "[SIMULATED] " if c.simulated else ""
        return (f"{tag}Disease alert near you",
                f"{tag}{pretty(c.disease)} confirmed by an extension officer: {c.n_farmers} farmers "
                f"within {max(c.radius_km, 1):.0f} km. Check your crop and open the app for advice.")

    def _notify(self, c: Cluster, title: str, body: str) -> int:
        payload = {"title": title, "body": body, "level": "ALERT", "cluster_id": c.id,
                   "lat": c.lat, "lon": c.lon, "simulated": c.simulated, "url": "/alerts"}
        sent = 0
        for sub in self.repo.list_subscriptions():
            lat, lon = cell_to_latlon(sub.cell)
            if haversine_km(c.lat, c.lon, lat, lon) > self.alert_radius_km:
                continue                                   # outside the radius: no alert
            result = send_push(sub, payload, self.push_sender)
            if result is PushSendResult.SENT:
                sent += 1
            elif result is PushSendResult.EXPIRED:
                self.repo.delete_subscription(sub.endpoint)
        return sent

    # ---- GET /alerts?cell= ----
    def alerts_for_cell(self, cell: str) -> List[dict]:
        lat, lon = cell_to_latlon(cell)
        cutoff = aware(self.now()) - timedelta(days=self.window_days)
        out = []
        for c in self.repo.list_clusters(CONFIRMED):
            d = haversine_km(c.lat, c.lon, lat, lon)
            if aware(c.last_case_at) >= cutoff and d <= self.alert_radius_km:
                out.append({"cluster_id": c.id, "disease": c.disease, "crop": c.crop,
                            "distance_km": round(d, 1), "n_farmers": c.n_farmers,
                            "lat": c.lat, "lon": c.lon, "simulated": c.simulated,
                            "message": self._message(c)[1], "confirmed_at": c.reviewed_at})
        return sorted(out, key=lambda a: a["distance_km"])
