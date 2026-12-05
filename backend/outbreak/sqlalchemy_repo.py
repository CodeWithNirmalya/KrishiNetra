
import json
from datetime import timedelta

from sqlalchemy.orm import Session

from app import models as db_models
from outbreak.models import (
    Detection, Cluster, Alert, PushSub, aware
)
from outbreak.repository import Repository


class SQLAlchemyRepository(Repository):

    def __init__(self, db: Session):
        self.db = db

    def recent_detections(self, days, now):
        cutoff = aware(now) - timedelta(days=days)

        rows = self.db.query(db_models.Detection).filter(
            db_models.Detection.created_at >= cutoff,
            db_models.Detection.consent == True,
            db_models.Detection.cell.isnot(None)
        ).all()

        return [
            Detection(
                id=r.id,
                device_id=r.device_id or f"unknown-{r.id}",
                crop=r.crop,
                disease=r.disease,
                severity=r.severity or 0.0,
                confidence=r.confidence,
                cell=r.cell,
                created_at=aware(r.created_at),
                consent=r.consent,
                simulated=r.simulated
            )
            for r in rows
        ]

    def list_clusters(self, status=None):
        query = self.db.query(db_models.Cluster)

        if status:
            query = query.filter(db_models.Cluster.status == status)

        return [self._to_cluster(r) for r in query.all()]

    def get_cluster(self, cluster_id):
        r = self.db.get(db_models.Cluster, cluster_id)
        return self._to_cluster(r) if r else None

    def create_cluster(self, c):
        r = db_models.Cluster(
            disease=c.disease,
            crop=c.crop,
            cell_lat=c.lat,
            cell_lon=c.lon,
            radius_km=c.radius_km,
            n_cases=c.n_cases,
            n_farmers=c.n_farmers,
            avg_severity=c.avg_severity,
            detection_ids=json.dumps(c.detection_ids),
            status=c.status,
            simulated=c.simulated,
            created_at=c.created_at,
            last_case_at=c.last_case_at
        )

        self.db.add(r)
        self.db.commit()
        self.db.refresh(r)

        return self._to_cluster(r)

    def update_cluster(self, c):
        r = self.db.get(db_models.Cluster, c.id)

        if not r:
            return

        r.disease = c.disease
        r.crop = c.crop
        r.cell_lat = c.lat
        r.cell_lon = c.lon
        r.radius_km = c.radius_km
        r.n_cases = c.n_cases
        r.n_farmers = c.n_farmers
        r.avg_severity = c.avg_severity
        r.detection_ids = json.dumps(c.detection_ids)
        r.status = c.status
        r.simulated = c.simulated
        r.last_case_at = c.last_case_at
        r.decided_by = c.reviewed_by
        r.decided_at = c.reviewed_at

        self.db.commit()

    def save_alert(self, a):
        r = db_models.Alert(
            cluster_id=a.cluster_id,
            title=a.title,
            body=a.body,
            message=a.body,
            created_at=a.created_at
        )

        self.db.add(r)
        self.db.commit()
        self.db.refresh(r)

        return a

    def list_subscriptions(self):
        rows = self.db.query(db_models.PushSub).filter(
            db_models.PushSub.cell.isnot(None)
        ).all()

        return [
            PushSub(
                device_id=r.device_id or "",
                cell=r.cell,
                endpoint=r.endpoint,
                p256dh=r.p256dh,
                auth=r.auth
            )
            for r in rows
        ]

    def delete_subscription(self, endpoint):
        self.db.query(db_models.PushSub).filter_by(
            endpoint=endpoint
        ).delete()
        self.db.commit()

    @staticmethod
    def _to_cluster(r):
        return Cluster(
            id=r.id,
            disease=r.disease,
            crop=r.crop or "Unknown",
            lat=r.cell_lat,
            lon=r.cell_lon,
            radius_km=r.radius_km or 0.0,
            n_cases=r.n_cases,
            n_farmers=r.n_farmers or 0,
            avg_severity=r.avg_severity or 0.0,
            detection_ids=json.loads(r.detection_ids or "[]"),
            status=r.status,
            created_at=aware(r.created_at),
            last_case_at=aware(r.last_case_at or r.created_at),
            simulated=r.simulated,
            reviewed_by=r.decided_by,
            reviewed_at=r.decided_at
        )
