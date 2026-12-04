"""Calcul des metriques posturales a partir des landmarks MediaPipe."""
from __future__ import annotations

from typing import Optional

from ..common.config import ViewConfig
from ..common.types import BBox, PoseResult, PostureMetrics, ViewType
from ..pose_estimation.mediapipe_estimator import (
    L_EAR, L_HIP, L_SHOULDER, R_EAR, R_HIP, R_SHOULDER,
)
from .angles import Point, angle_from_horizontal, angle_from_vertical, distance
from .view_detector import detect_view


def _midpoint(a: Optional[Point], b: Optional[Point]) -> Optional[Point]:
    pts = [p for p in (a, b) if p is not None]
    if not pts:
        return None
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def compute_metrics(pose: PoseResult, bbox: BBox, view_cfg: ViewConfig,
                    min_visibility: float) -> PostureMetrics:
    """Chaque metrique n'est calculee que si la vue la rend fiable et si les
    landmarks necessaires sont visibles ; sinon elle vaut None (jamais inventee)."""
    lms = pose.landmarks

    def pt(i: int) -> Optional[Point]:
        lm = lms[i]
        return (lm.x, lm.y) if lm.visibility >= min_visibility else None

    ls, rs = pt(L_SHOULDER), pt(R_SHOULDER)
    le, re = pt(L_EAR), pt(R_EAR)
    lh, rh = pt(L_HIP), pt(R_HIP)

    shoulder_mid = _midpoint(ls, rs)
    hip_mid = _midpoint(lh, rh)
    shoulder_width = distance(ls, rs) if ls and rs else None
    torso_length = distance(shoulder_mid, hip_mid) if shoulder_mid and hip_mid else None

    view = detect_view(shoulder_width, torso_length, bbox.height, view_cfg)

    trunk = angle_from_vertical(shoulder_mid, hip_mid) if shoulder_mid and hip_mid else None

    head_forward = shoulder_tilt = head_tilt = None
    if view == ViewType.PROFILE:
        # cote le plus visible : paire (oreille, epaule) de meme cote
        candidates = []
        for ear_i, sh_i in ((L_EAR, L_SHOULDER), (R_EAR, R_SHOULDER)):
            e, s = pt(ear_i), pt(sh_i)
            if e and s:
                candidates.append((lms[ear_i].visibility + lms[sh_i].visibility, e, s))
        if candidates:
            _, e, s = max(candidates, key=lambda c: c[0])
            head_forward = angle_from_vertical(e, s)
    elif view == ViewType.FRONT:
        if ls and rs:
            shoulder_tilt = angle_from_horizontal(ls, rs)
        if le and re:
            head_tilt = angle_from_horizontal(le, re)

    return PostureMetrics(view=view, trunk_angle=trunk, head_forward_angle=head_forward,
                          shoulder_tilt=shoulder_tilt, head_tilt=head_tilt)
