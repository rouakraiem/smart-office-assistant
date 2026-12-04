"""Estimation du mouvement d'une personne, independante de la distance a la camera."""
from __future__ import annotations

import math
from collections import deque
from typing import Optional

from ..common.types import BBox, PoseResult
from ..pose_estimation.mediapipe_estimator import L_SHOULDER, NOSE, R_SHOULDER


class MotionEstimator:
    """Etendue (diagonale de la boite englobante) des trajectoires de points de reference
    sur une fenetre glissante, divisee par la hauteur de la personne.

    Utiliser l'etendue sur une fenetre, plutot qu'une vitesse image par image, rend la
    mesure robuste au bruit des landmarks et independante du FPS.
    Points suivis : centre de la bbox, nez, milieu des epaules.
    """

    def __init__(self, window_seconds: float, min_visibility: float = 0.5) -> None:
        self._window = window_seconds
        self._min_vis = min_visibility
        self._series: dict[str, deque] = {}
        self._first_t: Optional[float] = None
        self._last_pose: Optional[PoseResult] = None

    def update(self, t: float, bbox: BBox, pose: Optional[PoseResult]) -> Optional[float]:
        if self._first_t is None:
            self._first_t = t
        self._push("bbox", t, bbox.center)
        # le pipeline reutilise la meme pose entre deux estimations : on n'ajoute que les nouvelles
        if pose is not None and pose is not self._last_pose:
            self._last_pose = pose
            lm = pose.landmarks
            if lm[NOSE].visibility >= self._min_vis:
                self._push("nose", t, (lm[NOSE].x, lm[NOSE].y))
            ls, rs = lm[L_SHOULDER], lm[R_SHOULDER]
            if ls.visibility >= self._min_vis and rs.visibility >= self._min_vis:
                self._push("shoulders", t, ((ls.x + rs.x) / 2, (ls.y + rs.y) / 2))
        # pas assez d'historique pour conclure
        if t - self._first_t < self._window * 0.5 or bbox.height <= 0:
            return None
        extents = [self._extent(s) for s in self._series.values() if len(s) >= 2]
        if not extents:
            return None
        return max(extents) / bbox.height

    def _push(self, name: str, t: float, xy: tuple[float, float]) -> None:
        series = self._series.setdefault(name, deque())
        series.append((t, xy[0], xy[1]))
        while series and t - series[0][0] > self._window:
            series.popleft()

    @staticmethod
    def _extent(series: deque) -> float:
        xs = [p[1] for p in series]
        ys = [p[2] for p in series]
        return math.hypot(max(xs) - min(xs), max(ys) - min(ys))
