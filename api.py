"""W3 endpoints for W2's FastAPI app:

    from api import create_w3_router
    app.include_router(create_w3_router(outbreak_service, risk_service, officer_dep), prefix="/api/v1")

officer_dep = W2's officer-login dependency (protects the review queue). Pass None for local demos.
"""
from typing import Optional


def create_w3_router(outbreak, risk, officer_dep=None):
    from typing import Literal
    from fastapi import APIRouter, Depends, HTTPException, Query
    from pydantic import BaseModel

    class VerifyBody(BaseModel):
        decision: Literal["confirm", "dismiss"]
        officer_id: Optional[str] = None

    guard = [Depends(officer_dep)] if officer_dep else []
    router = APIRouter()

    @router.get("/alerts")
    def alerts(cell: str):
        return {"alerts": outbreak.alerts_for_cell(cell)}

    @router.get("/risk")
    def get_risk(crop: str, cell: str):
        return risk.risk(crop, cell)

    @router.get("/clusters", dependencies=guard)
    def clusters(status: Optional[Literal["pending", "confirmed", "dismissed"]] = Query(None)):
        return {"clusters": [c.__dict__ for c in outbreak.list_clusters(status)]}

    @router.post("/clusters/run", dependencies=guard)
    def run():
        return outbreak.run_clustering()

    @router.post("/clusters/{cluster_id}/verify", dependencies=guard)
    def verify(cluster_id: int, body: VerifyBody):
        try:
            res = outbreak.verify(cluster_id, body.decision, body.officer_id)
        except LookupError:
            raise HTTPException(404, "cluster not found")
        except ValueError as e:
            raise HTTPException(409, str(e))
        return {"cluster": res["cluster"].__dict__, "notified": res["notified"]}

    return router
