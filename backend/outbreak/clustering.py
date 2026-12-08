"""DBSCAN per disease over space; time is handled by the window the caller passes in.
A cluster needs >= min_cases reports AND >= min_farmers distinct devices."""
from collections import Counter
from dataclasses import dataclass
from typing import List

import numpy as np
from sklearn.cluster import DBSCAN

from . import config
from .grid import EARTH_RADIUS_KM, cell_to_latlon, haversine_km
from .models import Detection, aware


@dataclass
class Candidate:
    disease: str
    crop: str
    lat: float
    lon: float
    radius_km: float
    n_cases: int
    n_farmers: int
    avg_severity: float
    detection_ids: List[int]
    last_case_at: object
    simulated: bool


def find_clusters(detections: List[Detection], eps_km: float = None, min_cases: int = None,
                  min_farmers: int = None) -> List[Candidate]:
    eps_km = config.EPS_KM if eps_km is None else eps_km
    min_cases = config.MIN_CASES if min_cases is None else min_cases
    min_farmers = config.MIN_FARMERS if min_farmers is None else min_farmers

    groups = {}
    for d in detections:
        if d.consent:                       # no consent -> never used for community alerts
            groups.setdefault(d.disease, []).append(d)

    out: List[Candidate] = []
    for disease, grp in groups.items():
        if len(grp) < min_cases:
            continue
        pts = [cell_to_latlon(d.cell) for d in grp]
        labels = DBSCAN(eps=eps_km / EARTH_RADIUS_KM, min_samples=min_cases,
                        metric="haversine", algorithm="ball_tree").fit_predict(np.radians(pts))
        for lab in sorted(set(labels) - {-1}):
            idx = [i for i, l in enumerate(labels) if l == lab]
            members = [grp[i] for i in idx]
            if len({m.device_id for m in members}) < min_farmers:
                continue
            clat = float(np.mean([pts[i][0] for i in idx]))
            clon = float(np.mean([pts[i][1] for i in idx]))
            out.append(Candidate(
                disease=disease,
                crop=Counter(m.crop for m in members).most_common(1)[0][0],
                lat=clat, lon=clon,
                radius_km=round(max(haversine_km(clat, clon, *pts[i]) for i in idx), 3),
                n_cases=len(members),
                n_farmers=len({m.device_id for m in members}),
                avg_severity=float(np.mean([m.severity for m in members])),
                detection_ids=[m.id for m in members],
                last_case_at=max(aware(m.created_at) for m in members),
                simulated=all(m.simulated for m in members)))
    return out
