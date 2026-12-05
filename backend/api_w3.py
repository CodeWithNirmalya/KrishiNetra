
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import Literal, Optional

from app.db import get_db
from app.auth import require_officer
from outbreak.sqlalchemy_repo import SQLAlchemyRepository
from outbreak.service import OutbreakService
from risk.engine import RiskService
from risk.openmeteo import WeatherClient


weather_client = WeatherClient()


def get_services(db: Session = Depends(get_db)):
    repo = SQLAlchemyRepository(db)

    outbreak = OutbreakService(repo)

    risk = RiskService(
        repo,
        weather_client.get,
        lambda: datetime.now(timezone.utc)
    )

    return outbreak, risk


def create_w3_router():
    router = APIRouter()

    class VerifyBody(BaseModel):
        decision: Literal["confirm", "dismiss"]
        officer_id: Optional[str] = None

    @router.get("/alerts")
    def alerts(cell: str, services=Depends(get_services)):
        outbreak, _ = services
        return {"alerts": outbreak.alerts_for_cell(cell)}

    @router.get("/risk")
    def get_risk(crop: str, cell: str, services=Depends(get_services)):
        _, risk = services
        return risk.risk(crop, cell)

    @router.get("/clusters")
    def clusters(
        status: Optional[Literal["pending", "confirmed", "dismissed"]] = Query(None),
        services=Depends(get_services),
        officer=Depends(require_officer)
    ):
        outbreak, _ = services
        return {"clusters": [c.__dict__ for c in outbreak.list_clusters(status)]}

    @router.post("/clusters/run")
    def run(
        services=Depends(get_services),
        officer=Depends(require_officer)
    ):
        outbreak, _ = services
        return outbreak.run_clustering()

    @router.post("/clusters/{cluster_id}/verify")
    def verify(
        cluster_id: int,
        body: VerifyBody,
        services=Depends(get_services),
        officer=Depends(require_officer)
    ):
        outbreak, _ = services

        try:
            result = outbreak.verify(
                cluster_id, body.decision, body.officer_id or officer
            )
        except LookupError:
            raise HTTPException(404, "cluster not found")
        except ValueError as e:
            raise HTTPException(409, str(e))

        return {
            "cluster": result["cluster"].__dict__,
            "notified": result["notified"]
        }

    return router
