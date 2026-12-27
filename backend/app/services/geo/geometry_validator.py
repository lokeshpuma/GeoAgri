"""
Shared Polygon Geometry Validator (PRD v4.0 P1-12).
Used by both /api/v1/field/area and /api/v1/predict/full-report to ensure
consistent rejection of out-of-bounds, degenerate, and self-intersecting polygons.
"""
from __future__ import annotations

from shapely.geometry import Polygon


def validate_polygon_geometry(polygon: list[list[float]] | list[tuple[float, float]]) -> tuple[bool, str | None]:
    """
    Validates a polygon ring of [lon, lat] points.
    Returns (is_valid, error_message).
    """
    if polygon is None:
        return True, None
    if len(polygon) < 3:
        return False, "Invalid polygon geometry: polygon must have at least 3 points."

    coords: list[tuple[float, float]] = []
    for pt in polygon:
        if not isinstance(pt, (list, tuple)) or len(pt) < 2:
            return False, "Invalid polygon geometry: invalid coordinate point format."
        lon_val, lat_val = float(pt[0]), float(pt[1])
        if not (-180.0 <= lon_val <= 180.0 and -90.0 <= lat_val <= 90.0):
            return False, f"Invalid polygon geometry: coordinate out of bounds ({lon_val}, {lat_val})."
        coords.append((lon_val, lat_val))

    if coords[0] != coords[-1]:
        coords.append(coords[0])
    if len(coords) < 4:
        return False, "Invalid polygon geometry: at least 3 distinct vertices are required."

    poly = Polygon(coords)
    if not poly.is_valid:
        return False, "Invalid polygon geometry: polygon is self-intersecting or malformed."
    if poly.area <= 0:
        return False, "Invalid polygon geometry: polygon has zero area."

    return True, None
