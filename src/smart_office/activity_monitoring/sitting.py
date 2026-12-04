"""Heuristique assis / debout a partir de la pose, avec repli sur la forme de la bbox."""
from __future__ import annotations

from typing import Optional

from ..common.config import ActivityConfig
from ..common.types import BBox, PoseResult, SittingState
from ..pose_estimation.mediapipe_estimator import (
    L_HIP, L_KNEE, L_SHOULDER, R_HIP, R_KNEE, R_SHOULDER,
)


def classify_sitting(pose: Optional[PoseResult], bbox: BBox, cfg: ActivityConfig,
                     min_visibility: float) -> SittingState:
    """Approximation 2D, a documenter comme telle.

    1. Hanches, genoux et epaules visibles : une cuisse quasi horizontale (genou a peu
       pres a la hauteur de la hanche, par rapport a la longueur du tronc) -> assis.
    2. Sinon (bureau qui masque le bas du corps) : bbox large par rapport a sa hauteur
       -> haut du corps seul -> assis.
    Limite : une personne debout tres pres de la camera (haut du corps seul) sera
    classee assise.
    """
    if bbox.width <= 0 or bbox.height <= 0:
        return SittingState.UNKNOWN
    if pose is not None:
        lm = pose.landmarks
        vis = lambda i: lm[i].visibility >= min_visibility  # noqa: E731
        if all(vis(i) for i in (L_SHOULDER, R_SHOULDER)):
            sh_y = (lm[L_SHOULDER].y + lm[R_SHOULDER].y) / 2
            ratios = []
            for hip, knee in ((L_HIP, L_KNEE), (R_HIP, R_KNEE)):
                if vis(hip) and vis(knee):
                    torso = lm[hip].y - sh_y
                    if torso > 1e-6:
                        ratios.append((lm[knee].y - lm[hip].y) / torso)
            if ratios:
                avg = sum(ratios) / len(ratios)
                return SittingState.SITTING if avg < cfg.sitting_thigh_ratio else SittingState.STANDING
    aspect = bbox.height / bbox.width
    return SittingState.SITTING if aspect < cfg.sitting_bbox_aspect else SittingState.STANDING
