"""Moteur de recommandations : regles declaratives evaluees sur des indicateurs mesures."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import yaml

from ..common.config import RecommendationConfig, ScoringConfig
from ..common.types import (
    ActivitySnapshot, PostureAssessment, Recommendation, ScoreResult,
)

CATALOG_PATH = Path(__file__).with_name("catalog_fr.yaml")

# metrique de posture -> regle du catalogue
ISSUE_TO_RULE = {
    "head_forward_angle": "head_forward",
    "trunk_angle": "trunk_lean",
    "shoulder_tilt": "shoulders_uneven",
    "head_tilt": "head_tilted",
}


def load_catalog(path: Path = CATALOG_PATH) -> dict[str, dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


class RecommendationEngine:
    """Un moteur par personne. `evaluate` retourne les recommandations ACTUELLEMENT
    applicables ; le dedoublonnage et le delai entre notifications sont geres par
    AlertManager."""

    def __init__(self, cfg: RecommendationConfig, scoring: ScoringConfig,
                 catalog: Optional[dict[str, dict]] = None) -> None:
        self._cfg = cfg
        self._scoring = scoring
        self._catalog = catalog or load_catalog()
        self._issue_seconds: dict[str, float] = {}
        self._low_score_seconds = 0.0

    def _rec(self, rule_id: str, severity: str) -> Recommendation:
        entry = self._catalog[rule_id]
        return Recommendation(rule_id, entry["category"], severity, entry["title"], entry["message"])

    def evaluate(self, dt: float, assessment: Optional[PostureAssessment],
                 activity: ActivitySnapshot, score: ScoreResult) -> list[Recommendation]:
        recs: list[Recommendation] = []
        cfg = self._cfg

        if assessment is not None:  # sans pose, on ne modifie pas les compteurs
            flagged = {ISSUE_TO_RULE[m]: lvl for m, lvl in assessment.levels.items() if lvl >= 1}
            for rule in list(self._issue_seconds):
                if rule not in flagged:
                    del self._issue_seconds[rule]
            for rule, lvl in flagged.items():
                self._issue_seconds[rule] = self._issue_seconds.get(rule, 0.0) + dt
                if self._issue_seconds[rule] >= cfg.issue_min_seconds:
                    recs.append(self._rec(rule, "warning" if lvl >= 2 else "info"))

        sitting_min = activity.continuous_sitting_seconds / 60.0
        if sitting_min >= cfg.pause_after_minutes:
            hard = sitting_min >= self._scoring.sitting_hard_minutes
            recs.append(self._rec("prolonged_sitting", "critical" if hard else "warning"))

        if activity.is_idle:
            recs.append(self._rec("prolonged_idle", "info"))

        if score.total is not None and score.total < cfg.low_score_threshold:
            self._low_score_seconds += dt
            if self._low_score_seconds >= cfg.low_score_min_seconds:
                recs.append(self._rec("low_score", "warning"))
        else:
            self._low_score_seconds = 0.0
        return recs
