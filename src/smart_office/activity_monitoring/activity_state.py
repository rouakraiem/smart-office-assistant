"""Suivi d'activite par personne : assis / debout, mouvement, immobilite, pauses."""
from __future__ import annotations

from typing import Optional

from ..common.config import ActivityConfig
from ..common.types import ActivitySnapshot, BBox, PoseResult, SittingState
from .motion import MotionEstimator
from .sitting import classify_sitting


class ActivityTracker:
    """Un tracker par personne suivie.

    L'immobilite est un indicateur a surveiller (peu de mouvement pendant une duree
    prolongee), jamais une inference de fatigue.
    """

    def __init__(self, cfg: ActivityConfig, min_visibility: float = 0.5) -> None:
        self._cfg = cfg
        self._min_vis = min_visibility
        self._motion = MotionEstimator(cfg.motion_window_seconds, min_visibility)
        self._last_t: Optional[float] = None
        self._state = SittingState.UNKNOWN
        self._candidate: Optional[SittingState] = None
        self._candidate_since = 0.0
        self._low_motion_run = 0.0
        self._sitting_run = 0.0
        self._not_sitting_run = 0.0

    def update(self, t: float, bbox: BBox, pose: Optional[PoseResult]) -> ActivitySnapshot:
        dt = 0.0 if self._last_t is None else min(max(0.0, t - self._last_t), self._cfg.max_gap_seconds)
        self._last_t = t

        motion = self._motion.update(t, bbox, pose)
        raw_state = classify_sitting(pose, bbox, self._cfg, self._min_vis)
        state = self._debounce(raw_state, t)

        if motion is not None and motion < self._cfg.motion_threshold:
            self._low_motion_run += dt
        elif motion is not None:
            self._low_motion_run = 0.0

        if state == SittingState.SITTING:
            self._sitting_run += dt
            self._not_sitting_run = 0.0
        elif state == SittingState.STANDING:
            self._not_sitting_run += dt
            if self._not_sitting_run >= self._cfg.break_min_seconds:
                self._sitting_run = 0.0  # une vraie pause remet le compteur a zero

        return ActivitySnapshot(
            posture_state=state,
            motion=motion,
            is_idle=self._low_motion_run >= self._cfg.idle_min_seconds,
            low_motion_seconds=self._low_motion_run,
            continuous_sitting_seconds=self._sitting_run,
        )

    def _debounce(self, state: SittingState, t: float) -> SittingState:
        if self._state == SittingState.UNKNOWN:
            self._state, self._candidate = state, None
            return self._state
        if state == self._state:
            self._candidate = None
            return self._state
        if self._candidate != state:
            self._candidate, self._candidate_since = state, t
        if t - self._candidate_since >= self._cfg.state_min_seconds:
            self._state, self._candidate = state, None
        return self._state
