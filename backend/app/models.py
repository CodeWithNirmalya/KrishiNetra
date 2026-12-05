from datetime import datetime, timezone
from sqlalchemy import String, Integer, Float, Boolean, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base
now = lambda: datetime.now(timezone.utc)

class Device(Base):  # random ID only, no PII
    __tablename__ = "devices"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    village: Mapped[str | None] = mapped_column(String(80))
    cell: Mapped[str | None] = mapped_column(String(24))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class Detection(Base):  # W3 clusters on this table
    __tablename__ = "detections"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_id: Mapped[str | None] = mapped_column(String(36), index=True)
    crop: Mapped[str] = mapped_column(String(40))
    disease: Mapped[str] = mapped_column(String(80), index=True)
    confidence: Mapped[float] = mapped_column(Float)
    severity: Mapped[float | None] = mapped_column(Float)
    cell: Mapped[str | None] = mapped_column(String(24), index=True)  # ~1 km grid id
    cell_lat: Mapped[float | None] = mapped_column(Float)  # cell centre, never exact GPS
    cell_lon: Mapped[float | None] = mapped_column(Float)
    consent: Mapped[bool] = mapped_column(Boolean, default=False)
    photo_path: Mapped[str | None] = mapped_column(String(200))  # only with consent
    simulated: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)

class PushSub(Base):
    __tablename__ = "push_subs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_id: Mapped[str | None] = mapped_column(String(36), index=True)
    endpoint: Mapped[str] = mapped_column(Text, unique=True)
    p256dh: Mapped[str] = mapped_column(String(200))
    auth: Mapped[str] = mapped_column(String(100))
    cell: Mapped[str | None] = mapped_column(String(24), index=True)
    cell_lat: Mapped[float | None] = mapped_column(Float)
    cell_lon: Mapped[float | None] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class Cluster(Base):  # owned by W3, schema shared
    __tablename__ = "clusters"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    disease: Mapped[str] = mapped_column(String(80))
    cell_lat: Mapped[float] = mapped_column(Float)
    cell_lon: Mapped[float] = mapped_column(Float)
    n_cases: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(12), default="pending")  # pending|confirmed|dismissed|alerted|archived
    simulated: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    decided_by: Mapped[str | None] = mapped_column(String(40))

class Alert(Base):  # owned by W3, schema shared
    __tablename__ = "alerts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cluster_id: Mapped[int] = mapped_column(Integer, index=True)
    message: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
