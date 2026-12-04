"""Fabrique de landmarks GEOMETRIQUES pour tests unitaires des formules.

Ces donnees servent uniquement a verifier les calculs d'angles : elles ne simulent
en aucun cas des resultats de detection.
"""
from smart_office.common.types import Landmark, PoseResult


def make_pose(points: dict[int, tuple[float, float]], visibility: float = 0.99) -> PoseResult:
    lms = [Landmark(0.0, 0.0, 0.0) for _ in range(33)]
    for idx, (x, y) in points.items():
        lms[idx] = Landmark(x, y, visibility)
    return PoseResult(tuple(lms))
