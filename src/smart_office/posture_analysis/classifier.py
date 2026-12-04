"""Classification Correcte / Attention / Mauvaise a partir des seuils configurables."""
from __future__ import annotations

from ..common.config import PostureThresholds, Threshold
from ..common.types import PostureAssessment, PostureLabel, PostureMetrics

_LEVEL_TO_LABEL = {0: PostureLabel.CORRECT, 1: PostureLabel.WARNING, 2: PostureLabel.BAD}


def level_for(value: float, th: Threshold) -> int:
    if value <= th.ok:
        return 0
    if value <= th.warning:
        return 1
    return 2


def classify(metrics: PostureMetrics, thresholds: PostureThresholds) -> PostureAssessment:
    """Le label global est le pire niveau parmi les metriques disponibles."""
    levels: dict[str, int] = {}
    for name, value in metrics.as_dict().items():
        if value is not None:
            levels[name] = level_for(value, getattr(thresholds, name))
    if not levels:
        return PostureAssessment(PostureLabel.UNKNOWN, metrics, levels)
    return PostureAssessment(_LEVEL_TO_LABEL[max(levels.values())], metrics, levels)
