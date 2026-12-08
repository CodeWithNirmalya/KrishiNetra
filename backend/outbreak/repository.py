"""Boundary between W3 and W2's database.

W2 owns the schema (README: "not yet defined"). W3 codes against this interface.
PostgresRepository is written AFTER W2 shares tables; see sql/w3_tables_proposal.sql
for the two tables W3 itself needs (clusters, alerts)."""
from abc import ABC, abstractmethod
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from .models import Alert, Cluster, Detection, PushSub, aware


class Repository(ABC):
    @abstractmethod
    def recent_detections(self, days: int, now: datetime) -> List[Detection]: ...
    @abstractmethod
    def list_clusters(self, status: Optional[str] = None) -> List[Cluster]: ...
    @abstractmethod
    def get_cluster(self, cluster_id: int) -> Optional[Cluster]: ...
    @abstractmethod
    def create_cluster(self, c: Cluster) -> Cluster: ...
    @abstractmethod
    def update_cluster(self, c: Cluster) -> None: ...
    @abstractmethod
    def save_alert(self, a: Alert) -> Alert: ...
    @abstractmethod
    def list_subscriptions(self) -> List[PushSub]: ...
    @abstractmethod
    def delete_subscription(self, endpoint: str) -> None: ...


class InMemoryRepository(Repository):
    """Tests, simulator and demo without a database."""
    def __init__(self):
        self.detections, self.clusters, self.alerts, self.subs = [], {}, [], []
        self._next_det, self._next_cl, self._next_al = 1, 1, 1

    def add_detections(self, items: List[Detection]) -> List[int]:
        ids = []
        for d in items:
            d = replace(d, id=self._next_det)
            self._next_det += 1
            self.detections.append(d)
            ids.append(d.id)
        return ids

    def recent_detections(self, days, now):
        cutoff = aware(now) - timedelta(days=days)
        return [d for d in self.detections if aware(d.created_at) >= cutoff]

    def list_clusters(self, status=None):
        return [c for c in self.clusters.values() if status in (None, c.status)]

    def get_cluster(self, cluster_id):
        return self.clusters.get(cluster_id)

    def create_cluster(self, c):
        c = replace(c, id=self._next_cl)
        self._next_cl += 1
        self.clusters[c.id] = c
        return c

    def update_cluster(self, c):
        self.clusters[c.id] = c

    def save_alert(self, a):
        a = replace(a, id=self._next_al)
        self._next_al += 1
        self.alerts.append(a)
        return a

    def list_subscriptions(self):
        return list(self.subs)

    def delete_subscription(self, endpoint):
        self.subs = [s for s in self.subs if s.endpoint != endpoint]
