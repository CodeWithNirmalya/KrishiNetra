"""Default storage for W3 (SQLite, standard library, zero setup).

Use this until W2's PostgreSQL schema is final: W3 runs end-to-end on its own tables.
Switching later = write a PostgresRepository with the same methods (see repository.py);
nothing else in W3 changes. Table names/columns are W3's own defaults."""
import json
import sqlite3
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from .models import Alert, Cluster, Detection, PushSub, aware
from .repository import Repository

SCHEMA = """
CREATE TABLE IF NOT EXISTS detections (
  id INTEGER PRIMARY KEY AUTOINCREMENT, device_id TEXT NOT NULL, crop TEXT NOT NULL,
  disease TEXT NOT NULL, severity REAL NOT NULL, confidence REAL NOT NULL, cell TEXT NOT NULL,
  created_at TEXT NOT NULL, consent INTEGER NOT NULL DEFAULT 1, simulated INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS clusters (
  id INTEGER PRIMARY KEY AUTOINCREMENT, disease TEXT NOT NULL, crop TEXT NOT NULL,
  lat REAL NOT NULL, lon REAL NOT NULL, radius_km REAL NOT NULL, n_cases INTEGER NOT NULL,
  n_farmers INTEGER NOT NULL, avg_severity REAL NOT NULL, detection_ids TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('pending','confirmed','dismissed')),
  simulated INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, last_case_at TEXT NOT NULL,
  reviewed_by TEXT, reviewed_at TEXT);
CREATE TABLE IF NOT EXISTS alerts (
  id INTEGER PRIMARY KEY AUTOINCREMENT, cluster_id INTEGER NOT NULL REFERENCES clusters(id),
  title TEXT NOT NULL, body TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS push_subscriptions (
  endpoint TEXT PRIMARY KEY, device_id TEXT NOT NULL, cell TEXT NOT NULL,
  p256dh TEXT NOT NULL, auth TEXT NOT NULL);
"""


def _ts(dt: Optional[datetime]) -> Optional[str]:
    return aware(dt).astimezone(timezone.utc).isoformat() if dt else None


def _dt(s: Optional[str]) -> Optional[datetime]:
    return datetime.fromisoformat(s) if s else None


class SQLiteRepository(Repository):
    def __init__(self, path: str = "krishinetra_w3.db"):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    # --- helpers used by the demo / standalone app (W2 normally writes these) ---
    def add_detections(self, items: List[Detection]) -> List[int]:
        ids = []
        with self.db:
            for d in items:
                cur = self.db.execute(
                    "INSERT INTO detections(device_id,crop,disease,severity,confidence,cell,created_at,consent,simulated)"
                    " VALUES (?,?,?,?,?,?,?,?,?)",
                    (d.device_id, d.crop, d.disease, d.severity, d.confidence, d.cell,
                     _ts(d.created_at), int(d.consent), int(d.simulated)))
                ids.append(cur.lastrowid)
        return ids

    def add_subscription(self, s: PushSub) -> None:
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO push_subscriptions VALUES (?,?,?,?,?)",
                            (s.endpoint, s.device_id, s.cell, s.p256dh, s.auth))

    # --- Repository interface ---
    def recent_detections(self, days, now):
        cutoff = aware(now) - timedelta(days=days)
        out = []
        for r in self.db.execute("SELECT * FROM detections"):
            created = _dt(r["created_at"])
            if created >= cutoff:
                out.append(Detection(r["id"], r["device_id"], r["crop"], r["disease"], r["severity"],
                                     r["confidence"], r["cell"], created, bool(r["consent"]), bool(r["simulated"])))
        return out

    @staticmethod
    def _cluster(r) -> Cluster:
        return Cluster(r["id"], r["disease"], r["crop"], r["lat"], r["lon"], r["radius_km"], r["n_cases"],
                       r["n_farmers"], r["avg_severity"], json.loads(r["detection_ids"]), r["status"],
                       _dt(r["created_at"]), _dt(r["last_case_at"]), bool(r["simulated"]),
                       r["reviewed_by"], _dt(r["reviewed_at"]))

    def list_clusters(self, status=None):
        q, args = "SELECT * FROM clusters", ()
        if status:
            q, args = q + " WHERE status=?", (status,)
        return [self._cluster(r) for r in self.db.execute(q, args)]

    def get_cluster(self, cluster_id):
        r = self.db.execute("SELECT * FROM clusters WHERE id=?", (cluster_id,)).fetchone()
        return self._cluster(r) if r else None

    def create_cluster(self, c):
        with self.db:
            cur = self.db.execute(
                "INSERT INTO clusters(disease,crop,lat,lon,radius_km,n_cases,n_farmers,avg_severity,detection_ids,"
                "status,simulated,created_at,last_case_at,reviewed_by,reviewed_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (c.disease, c.crop, c.lat, c.lon, c.radius_km, c.n_cases, c.n_farmers, c.avg_severity,
                 json.dumps(c.detection_ids), c.status, int(c.simulated), _ts(c.created_at),
                 _ts(c.last_case_at), c.reviewed_by, _ts(c.reviewed_at)))
        return replace(c, id=cur.lastrowid)

    def update_cluster(self, c):
        with self.db:
            self.db.execute(
                "UPDATE clusters SET lat=?,lon=?,radius_km=?,n_cases=?,n_farmers=?,avg_severity=?,detection_ids=?,"
                "status=?,last_case_at=?,reviewed_by=?,reviewed_at=? WHERE id=?",
                (c.lat, c.lon, c.radius_km, c.n_cases, c.n_farmers, c.avg_severity, json.dumps(c.detection_ids),
                 c.status, _ts(c.last_case_at), c.reviewed_by, _ts(c.reviewed_at), c.id))

    def save_alert(self, a):
        with self.db:
            cur = self.db.execute("INSERT INTO alerts(cluster_id,title,body,created_at) VALUES (?,?,?,?)",
                                  (a.cluster_id, a.title, a.body, _ts(a.created_at)))
        return replace(a, id=cur.lastrowid)

    def list_subscriptions(self):
        return [PushSub(r["device_id"], r["cell"], r["endpoint"], r["p256dh"], r["auth"])
                for r in self.db.execute("SELECT * FROM push_subscriptions")]

    def delete_subscription(self, endpoint):
        with self.db:
            self.db.execute("DELETE FROM push_subscriptions WHERE endpoint=?", (endpoint,))
