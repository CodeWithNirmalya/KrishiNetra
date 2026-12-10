import math
STEP = 0.01  # ~1.1 km in latitude
def snap(lat: float, lon: float):
    """Exact GPS -> (cell_id, centre_lat, centre_lon). Exact coords are never stored."""
    i, j = math.floor(lat / STEP), math.floor(lon / STEP)
    return f"{i}_{j}", round((i + .5) * STEP, 5), round((j + .5) * STEP, 5)

def centre(cell: str):
    """Cell id -> (centre_lat, centre_lon), the inverse of snap()."""
    i, j = (int(part) for part in cell.split("_"))
    return round((i + .5) * STEP, 5), round((j + .5) * STEP, 5)
