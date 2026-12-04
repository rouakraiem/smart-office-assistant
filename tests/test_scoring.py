import pytest

from smart_office.common.config import ScoringConfig
from smart_office.common.types import ActivitySnapshot, PostureLabel, SittingState
from smart_office.ergonomic_scoring.scorer import ErgonomicScorer, linear_penalty


def act(sitting=0.0, low_motion=0.0):
    return ActivitySnapshot(SittingState.SITTING, 0.1, False, low_motion, sitting)


def feed(scorer, label, seconds, a=None, start=0.0, dt=1.0):
    res = None
    for i in range(int(seconds / dt)):
        res = scorer.update(start + i * dt, dt, label, a or act())
    return res


def test_linear_penalty():
    assert linear_penalty(5, 10, 20) == 100
    assert linear_penalty(15, 10, 20) == 50
    assert linear_penalty(25, 10, 20) == 0


def test_perfect_session_scores_100():
    assert feed(ErgonomicScorer(ScoringConfig()), PostureLabel.CORRECT, 60).total == 100


def test_no_posture_data_gives_no_score():
    res = ErgonomicScorer(ScoringConfig()).update(0, 1, None, act())
    assert res.total is None and res.components["posture_quality"] is None


def test_unknown_label_is_not_counted():
    assert ErgonomicScorer(ScoringConfig()).update(0, 1, PostureLabel.UNKNOWN, act()).total is None


def test_bad_posture_lowers_score_monotonically():
    s = ErgonomicScorer(ScoringConfig())
    good = feed(s, PostureLabel.CORRECT, 60).total
    mid = feed(s, PostureLabel.BAD, 30, start=60).total
    worse = feed(s, PostureLabel.BAD, 120, start=90).total
    assert good > mid > worse


def test_warning_counts_half():
    res = feed(ErgonomicScorer(ScoringConfig()), PostureLabel.WARNING, 60)
    assert res.components["posture_quality"] == pytest.approx(50)


def test_bad_run_resets_when_posture_recovers():
    s = ErgonomicScorer(ScoringConfig(bad_grace_seconds=5, bad_max_seconds=50))
    feed(s, PostureLabel.BAD, 40)
    res = feed(s, PostureLabel.CORRECT, 1, start=40)
    assert res.components["bad_duration"] == 100


def test_sedentary_penalty_uses_minutes():
    cfg = ScoringConfig(sitting_soft_minutes=30, sitting_hard_minutes=90)
    res = ErgonomicScorer(cfg).update(0, 1, PostureLabel.CORRECT, act(sitting=60 * 60))
    assert res.components["sedentary"] == 50


def test_weights_renormalised_and_bounded():
    s = ErgonomicScorer(ScoringConfig())
    res = feed(s, PostureLabel.CORRECT, 30, act(sitting=3 * 3600, low_motion=3600))
    assert 0 <= res.total <= 100
    assert res.components["sedentary"] == 0 and res.components["movement"] == 0
    # 0.40 + 0.25 pour 100, 0.20 + 0.15 pour 0 -> 65
    assert res.total == pytest.approx(65.0)


def test_window_forgets_old_data():
    s = ErgonomicScorer(ScoringConfig(window_seconds=30))
    feed(s, PostureLabel.BAD, 60)
    res = feed(s, PostureLabel.CORRECT, 40, start=60)
    assert res.components["posture_quality"] == 100
