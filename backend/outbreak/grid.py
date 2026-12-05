"""~1 km grid cells (privacy: the system never stores exact coordinates).

ASSUMPTION: cell id format "<lat_idx>_<lon_idx>" on a 0.01 degree grid (~1.1 km).
Agree the real format with W2 (storage) and W4 (cell picker); only this file changes.
"""
import math

CELL_DEG = 0.01
EARTH_RADIUS_KM = 6371.0088


def latlon_to_cell(lat: float, lon: float) -> str:
    return f"{math.floor(round(lat / CELL_DEG, 6))}_{math.floor(round(lon / CELL_DEG, 6))}"


def cell_to_latlon(cell: str):
    i, j = cell.split("_")
    return (int(i) + 0.5) * CELL_DEG, (int(j) + 0.5) * CELL_DEG


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))
