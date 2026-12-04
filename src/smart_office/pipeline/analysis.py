"""Couche d'intelligence : FrameResult -> activite, score, recommandations, alertes."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass, field
from typing import Optional

from ..activity_monitoring.activity_state import ActivityTracker
from ..alert_management.manager import AlertManager
from ..common.config import AppConfig
from ..common.types import ActivitySnapshot, Alert, PostureLabel, ScoreResult, SittingState
from ..ergonomic_scoring.scorer import ErgonomicScorer
from ..recommendation_engine.engine import RecommendationEngine, load_catalog
from .orchestrator import FrameResult, TrackResult

SAMPLE_PERIOD_S = 1.0  # echantillonnage de la timeline persistee


@dataclass
class PersonLive:
    """Etat instantane d'une personne (affiche en direct)."""
    track_id: int
    posture: str
    view: Optional[str]
    issues: list[str]
    metrics: dict[str, Optional[float]]
    score: Optional[float]
    score_components: dict[str, Optional[float]]
    posture_state: str
    motion: Optional[float]
    is_idle: bool
    low_motion_seconds: float
    continuous_sitting_seconds: float


@dataclass
class LiveSnapshot:
    persons: list[PersonLive]
    new_alerts: list[Alert]


@dataclass
class PersonSummary:
    track_id: int
    avg_score: Optional[float]
    label_seconds: dict[str, float]
    sitting_s: float
    standing_s: float
    idle_s: float
    active_s: float
    tracked_s: float
    max_continuous_sitting_s: float
    alert_count: int


@dataclass
class SessionSummary:
    duration_s: float
    avg_score: Optional[float]
    person_count: int
    alert_count: int
    sitting_s: float
    standing_s: float
    idle_s: float
    active_s: float
    label_seconds: dict[str, float]
    persons: list[PersonSummary]
    samples: list[dict]
    events: list[dict]
    alerts: list[Alert]

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class _PersonState:
    activity: ActivityTracker
    scorer: ErgonomicScorer
    engine: RecommendationEngine
    last_t: Optional[float] = None
    last_sample_t: float = -1e9
    last_label: Optional[PostureLabel] = None
    last_sitting: Optional[SittingState] = None
    label_seconds: dict[str, float] = field(default_factory=lambda: defaultdict(float))
    sitting_s: float = 0.0
    standing_s: float = 0.0
    idle_s: float = 0.0
    tracked_s: float = 0.0
    score_sum: float = 0.0
    score_time: float = 0.0
    max_sitting_run: float = 0.0
    alert_count: int = 0


class SessionAnalyzer:
    """Accumule les statistiques d'une session. Les durees reposent sur les timestamps
    des frames (plafonnes par `max_gap_seconds`), jamais sur l'horloge murale."""

    def __init__(self, cfg: AppConfig) -> None:
        self._cfg = cfg
        self._catalog = load_catalog()
        self._alerts = AlertManager(cfg.alerts)
        self._states: dict[int, _PersonState] = {}
        self._samples: list[dict] = []
        self._events: list[dict] = []
        self._t_first: Optional[float] = None
        self._t_last = 0.0

    def _state(self, track_id: int) -> _PersonState:
        if track_id not in self._states:
            c = self._cfg
            self._states[track_id] = _PersonState(
                ActivityTracker(c.activity, c.pose.min_visibility),
                ErgonomicScorer(c.scoring),
                RecommendationEngine(c.recommendations, c.scoring, self._catalog),
            )
        return self._states[track_id]

    def update(self, result: FrameResult) -> LiveSnapshot:
        t = result.timestamp
        if self._t_first is None:
            self._t_first = t
        self._t_last = max(self._t_last, t)
        persons: list[PersonLive] = []
        new_alerts: list[Alert] = []
        for tr in result.tracks:
            live, alerts = self._update_person(t, tr)
            persons.append(live)
            new_alerts.extend(alerts)
        return LiveSnapshot(persons, new_alerts)

    def _update_person(self, t: float, tr: TrackResult) -> tuple[PersonLive, list[Alert]]:
        tid = tr.track.track_id
        st = self._state(tid)
        dt = 0.0 if st.last_t is None else min(max(0.0, t - st.last_t), self._cfg.activity.max_gap_seconds)
        st.last_t = t

        activity: ActivitySnapshot = st.activity.update(t, tr.track.bbox, tr.pose)
        assessment = tr.assessment
        label = assessment.label if assessment else None
        score: ScoreResult = st.scorer.update(t, dt, label, activity)
        recs = st.engine.evaluate(dt, assessment, activity, score)
        alerts = self._alerts.submit(t, tid, recs)
        st.alert_count += len(alerts)

        # --- statistiques ---
        st.tracked_s += dt
        st.label_seconds[(label or PostureLabel.UNKNOWN).value] += dt
        if activity.posture_state == SittingState.SITTING:
            st.sitting_s += dt
        elif activity.posture_state == SittingState.STANDING:
            st.standing_s += dt
        if activity.is_idle:
            st.idle_s += dt
        if score.total is not None:
            st.score_sum += score.total * dt
            st.score_time += dt
        st.max_sitting_run = max(st.max_sitting_run, activity.continuous_sitting_seconds)

        # --- historique des changements ---
        if label is not None and st.last_label is not None and label != st.last_label:
            self._events.append({"t": round(t, 2), "track_id": tid, "kind": "posture",
                                 "from_value": st.last_label.value, "to_value": label.value})
        if label is not None:
            st.last_label = label
        if st.last_sitting not in (None, activity.posture_state) \
                and activity.posture_state != SittingState.UNKNOWN:
            self._events.append({"t": round(t, 2), "track_id": tid, "kind": "activity",
                                 "from_value": st.last_sitting.value,
                                 "to_value": activity.posture_state.value})
        if activity.posture_state != SittingState.UNKNOWN:
            st.last_sitting = activity.posture_state

        if t - st.last_sample_t >= SAMPLE_PERIOD_S:
            st.last_sample_t = t
            self._samples.append({
                "t": round(t, 2), "track_id": tid,
                "label": (label or PostureLabel.UNKNOWN).value, "score": score.total,
                "motion": None if activity.motion is None else round(activity.motion, 4),
                "posture_state": activity.posture_state.value,
            })

        metrics = assessment.metrics.as_dict() if assessment else {}
        live = PersonLive(
            track_id=tid,
            posture=(label or PostureLabel.UNKNOWN).value,
            view=assessment.metrics.view.value if assessment else None,
            issues=assessment.issues if assessment else [],
            metrics={k: (None if v is None else round(v, 1)) for k, v in metrics.items()},
            score=score.total,
            score_components=score.components,
            posture_state=activity.posture_state.value,
            motion=None if activity.motion is None else round(activity.motion, 4),
            is_idle=activity.is_idle,
            low_motion_seconds=round(activity.low_motion_seconds, 1),
            continuous_sitting_seconds=round(activity.continuous_sitting_seconds, 1),
        )
        return live, alerts

    def finalize(self) -> SessionSummary:
        persons: list[PersonSummary] = []
        label_total: dict[str, float] = defaultdict(float)
        for tid, st in sorted(self._states.items()):
            for k, v in st.label_seconds.items():
                label_total[k] += v
            persons.append(PersonSummary(
                track_id=tid,
                avg_score=round(st.score_sum / st.score_time, 1) if st.score_time > 0 else None,
                label_seconds={k: round(v, 2) for k, v in st.label_seconds.items()},
                sitting_s=round(st.sitting_s, 2), standing_s=round(st.standing_s, 2),
                idle_s=round(st.idle_s, 2), active_s=round(max(0.0, st.tracked_s - st.idle_s), 2),
                tracked_s=round(st.tracked_s, 2),
                max_continuous_sitting_s=round(st.max_sitting_run, 1),
                alert_count=st.alert_count,
            ))
        score_time = sum(s.score_time for s in self._states.values())
        avg = (sum(s.score_sum for s in self._states.values()) / score_time) if score_time > 0 else None
        return SessionSummary(
            duration_s=round(self._t_last - (self._t_first or 0.0), 2),
            avg_score=None if avg is None else round(avg, 1),
            person_count=len(persons),
            alert_count=len(self._alerts.history),
            sitting_s=round(sum(p.sitting_s for p in persons), 2),
            standing_s=round(sum(p.standing_s for p in persons), 2),
            idle_s=round(sum(p.idle_s for p in persons), 2),
            active_s=round(sum(p.active_s for p in persons), 2),
            label_seconds={k: round(v, 2) for k, v in label_total.items()},
            persons=persons,
            samples=self._samples,
            events=self._events,
            alerts=list(self._alerts.history),
        )
