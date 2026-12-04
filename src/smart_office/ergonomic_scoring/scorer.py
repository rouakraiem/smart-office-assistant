"""Score ergonomique /100, entierement calcule a partir d'indicateurs mesures."""
from __future__ import annotations

from collections import deque
from typing import Optional

from ..common.config import ScoringConfig
from ..common.types import ActivitySnapshot, PostureLabel, ScoreResult


def linear_penalty(value: float, soft: float, hard: float) -> float:
    """100 jusqu'a `soft`, 0 a partir de `hard`, lineaire entre les deux."""
    if value <= soft:
        return 100.0
    if value >= hard:
        return 0.0
    return 100.0 * (hard - value) / (hard - soft)


class ErgonomicScorer:
    """Un scorer par personne.

    Score = somme ponderee de 4 composantes (0-100) :
      posture_quality : part du temps en posture correcte sur la fenetre glissante
                        (Attention compte `warning_weight`, Mauvaise compte 0)
      bad_duration    : penalite selon la plus longue mauvaise posture continue en cours
      sedentary       : penalite selon le temps assis continu
      movement        : penalite selon la duree de faible mouvement
    Une composante indisponible est exclue et les poids sont renormalises. Sans donnee
    posturale, le score est None : on n'invente jamais de valeur.
    """

    def __init__(self, cfg: ScoringConfig) -> None:
        self._cfg = cfg
        self._window: deque[tuple[float, float, PostureLabel]] = deque()
        self._bad_run = 0.0

    def update(self, t: float, dt: float, label: Optional[PostureLabel],
               activity: ActivitySnapshot) -> ScoreResult:
        cfg = self._cfg
        if label is not None and label != PostureLabel.UNKNOWN:
            self._window.append((t, dt, label))
            self._bad_run = self._bad_run + dt if label == PostureLabel.BAD else 0.0
        while self._window and t - self._window[0][0] > cfg.window_seconds:
            self._window.popleft()

        components: dict[str, Optional[float]] = {
            "posture_quality": self._posture_quality(),
            "bad_duration": linear_penalty(self._bad_run, cfg.bad_grace_seconds, cfg.bad_max_seconds)
            if self._window else None,
            "sedentary": linear_penalty(activity.continuous_sitting_seconds,
                                        cfg.sitting_soft_minutes * 60, cfg.sitting_hard_minutes * 60),
            "movement": linear_penalty(activity.low_motion_seconds,
                                       cfg.idle_soft_seconds, cfg.idle_hard_seconds),
        }
        if components["posture_quality"] is None:
            return ScoreResult(None, components)

        weights = cfg.weights.model_dump()
        used = {k: w for k, w in weights.items() if components[k] is not None and w > 0}
        total_w = sum(used.values())
        if total_w <= 0:
            return ScoreResult(None, components)
        total = sum(components[k] * w for k, w in used.items()) / total_w
        rounded = {k: (round(v, 1) if v is not None else None) for k, v in components.items()}
        return ScoreResult(round(total, 1), rounded)

    def _posture_quality(self) -> Optional[float]:
        total = sum(dt for _, dt, _ in self._window)
        if total <= 0:
            return None
        weight = {PostureLabel.CORRECT: 1.0, PostureLabel.WARNING: self._cfg.warning_weight,
                  PostureLabel.BAD: 0.0}
        return 100.0 * sum(dt * weight[lbl] for _, dt, lbl in self._window) / total
