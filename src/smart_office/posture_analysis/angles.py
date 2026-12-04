"""Calculs geometriques 2D en coordonnees image (y vers le bas)."""
from __future__ import annotations

import math

Point = tuple[float, float]


def distance(a: Point, b: Point) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def angle_from_vertical(top: Point, bottom: Point) -> float:
    """Angle (0-180 deg) entre le segment bottom->top et la verticale ascendante.

    0 = `top` pile au-dessus de `bottom` ; 90 = alignes horizontalement.
    Non signe : le sens (avant/arriere) depend de l'orientation de la camera.
    """
    dx = top[0] - bottom[0]
    dy = top[1] - bottom[1]
    return math.degrees(math.atan2(abs(dx), -dy))


def angle_from_horizontal(a: Point, b: Point) -> float:
    """Inclinaison non signee (0-90 deg) de la droite (a, b) par rapport a l'horizontale."""
    return math.degrees(math.atan2(abs(b[1] - a[1]), abs(b[0] - a[0])))
