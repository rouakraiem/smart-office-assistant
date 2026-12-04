"""Lissage temporel : EMA sur les metriques + anti-rebond sur l'etat."""
from __future__ import annotations

from dataclasses import replace
from typing import Optional

from ..common.config import PostureThresholds, SmoothingConfig
from ..common.types import PostureAssessment, PostureLabel, PostureMetrics
from .classifier import classify

_METRIC_NAMES = ("trunk_angle", "head_forward_angle", "shoulder_tilt", "head_tilt")


class TemporalPostureAnalyzer:
    """Un analyseur par personne suivie.

    1. EMA sur chaque angle (reduit le bruit des landmarks). Une mesure manquante
       est conservee `metric_hold_seconds` puis abandonnee.
    2. Un changement d'etat n'est accepte que s'il persiste `min_state_seconds`
       (evite les alertes parasites sur un mouvement bref).
    """

    def __init__(self, thresholds: PostureThresholds, smoothing: SmoothingConfig) -> None:
        self._th = thresholds
        self._cfg = smoothing
        self._ema: dict[str, Optional[float]] = {n: None for n in _METRIC_NAMES}
        self._last_valid_t: dict[str, float] = {}
        self._label = PostureLabel.UNKNOWN
        self._candidate: Optional[PostureLabel] = None
        self._candidate_since = 0.0

    def update(self, raw: PostureMetrics, timestamp: float) -> PostureAssessment:
        smoothed: dict[str, Optional[float]] = {}
        for name in _METRIC_NAMES:
            value = getattr(raw, name)
            if value is not None:
                prev = self._ema[name]
                a = self._cfg.ema_alpha
                self._ema[name] = value if prev is None else a * value + (1 - a) * prev
                self._last_valid_t[name] = timestamp
            elif timestamp - self._last_valid_t.get(name, -1e9) > self._cfg.metric_hold_seconds:
                self._ema[name] = None
            smoothed[name] = self._ema[name]

        metrics = replace(raw, **smoothed)
        assessment = classify(metrics, self._th)
        stable = self._debounce(assessment.label, timestamp)
        return replace(assessment, label=stable)

    def _debounce(self, label: PostureLabel, t: float) -> PostureLabel:
        if self._label == PostureLabel.UNKNOWN:  # premiere mesure : adoptee immediatement
            self._label, self._candidate = label, None
            return self._label
        if label == self._label:
            self._candidate = None
            return self._label
        if self._candidate != label:
            self._candidate, self._candidate_since = label, t
        if t - self._candidate_since >= self._cfg.min_state_seconds:
            self._label, self._candidate = label, None
        return self._label
