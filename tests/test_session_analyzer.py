"""Test de la logique d'agregation avec des FrameResult construits a la main
(plomberie de la couche intelligence ; aucune detection n'est simulee ici)."""
import pytest

from smart_office.common.config import load_config
from smart_office.common.types import (
    BBox, PostureAssessment, PostureLabel, PostureMetrics, Track, ViewType,
)
from smart_office.pipeline.analysis import SessionAnalyzer
from smart_office.pipeline.orchestrator import FrameResult, TrackResult


def frame(t, label, levels, bbox=BBox(0, 0, 400, 450), tid=1):
    a = PostureAssessment(label, PostureMetrics(ViewType.PROFILE), levels)
    return FrameResult(int(t * 10), t, [TrackResult(Track(tid, bbox, 0.9), None, a)])


def make_cfg():
    cfg = load_config()
    cfg.recommendations.issue_min_seconds = 3
    cfg.alerts.cooldown_seconds = 1000
    return cfg


def test_durations_scores_alerts_and_events():
    an = SessionAnalyzer(make_cfg())
    all_alerts = []
    for i in range(100):                       # 10 s correct
        all_alerts += an.update(frame(i / 10, PostureLabel.CORRECT, {"trunk_angle": 0})).new_alerts
    for i in range(100, 250):                  # 15 s mauvaise (tete avancee)
        all_alerts += an.update(frame(i / 10, PostureLabel.BAD, {"head_forward_angle": 2})).new_alerts
    s = an.finalize()

    assert s.person_count == 1
    assert s.duration_s == pytest.approx(24.9, abs=0.01)
    assert s.label_seconds["correct"] == pytest.approx(9.9, abs=0.15)
    assert s.label_seconds["bad"] == pytest.approx(15.0, abs=0.15)
    assert s.sitting_s == pytest.approx(s.duration_s, abs=0.2)
    assert 0 < s.avg_score < 100

    assert [a.rule_id for a in all_alerts] == ["head_forward"]   # une seule alerte (cooldown)
    assert s.alert_count == 1 and s.persons[0].alert_count == 1
    assert any(e["kind"] == "posture" and e["from_value"] == "correct" and e["to_value"] == "bad"
               for e in s.events)
    assert 20 <= len(s.samples) <= 26                           # ~1 Hz


def test_two_people_are_independent():
    an = SessionAnalyzer(make_cfg())
    for i in range(50):
        t = i / 10
        a = frame(t, PostureLabel.CORRECT, {"trunk_angle": 0}, tid=1)
        b = frame(t, PostureLabel.BAD, {"trunk_angle": 2}, tid=2)
        an.update(FrameResult(i, t, a.tracks + b.tracks))
    s = an.finalize()
    by_id = {p.track_id: p for p in s.persons}
    assert by_id[1].avg_score > by_id[2].avg_score
    assert by_id[2].label_seconds.get("correct", 0) == 0


def test_no_pose_means_no_score():
    an = SessionAnalyzer(make_cfg())
    for i in range(20):
        an.update(FrameResult(i, i / 10, [TrackResult(Track(1, BBox(0, 0, 400, 450), 0.9), None, None)]))
    s = an.finalize()
    assert s.avg_score is None and s.label_seconds["unknown"] > 0


def test_large_time_gap_is_capped():
    an = SessionAnalyzer(make_cfg())
    an.update(frame(0.0, PostureLabel.CORRECT, {}))
    an.update(frame(500.0, PostureLabel.CORRECT, {}))   # track perdu puis retrouve
    assert an.finalize().persons[0].tracked_s <= 1.0 + 1e-6
