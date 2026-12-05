from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List, Optional

PENDING, CONFIRMED, DISMISSED = "pending", "confirmed", "dismissed"


def aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


@dataclass
class Detection:               # written by W2 (/diagnose); W3 only reads
    id: int
    device_id: str             # random device id, no personal data
    crop: str
    disease: str               # e.g. "Tomato___Late_blight"
    severity: float            # 0..1
    confidence: float
    cell: str                  # ~1 km grid cell
    created_at: datetime
    consent: bool = True
    simulated: bool = False


@dataclass
class Cluster:
    id: int
    disease: str
    crop: str
    lat: float
    lon: float
    radius_km: float
    n_cases: int
    n_farmers: int
    avg_severity: float
    detection_ids: List[int]
    status: str
    created_at: datetime
    last_case_at: datetime
    simulated: bool = False
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None


@dataclass
class Alert:
    id: int
    cluster_id: int
    title: str
    body: str
    created_at: datetime


@dataclass
class PushSub:                 # stored by W2 (/push/subscribe); cell = where the farmer is
    device_id: str
    cell: str
    endpoint: str
    p256dh: str
    auth: str

    def to_info(self) -> dict:
        return {"endpoint": self.endpoint, "keys": {"p256dh": self.p256dh, "auth": self.auth}}
