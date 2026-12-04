from helpers import make_pose  # noqa: F401
from smart_office.common.config import PostureThresholds, SmoothingConfig
from smart_office.common.types import PostureLabel, PostureMetrics, ViewType
from smart_office.posture_analysis.classifier import classify, level_for
from smart_office.posture_analysis.temporal import TemporalPostureAnalyzer

TH = PostureThresholds()


def metrics(**kw):
    return PostureMetrics(view=ViewType.FRONT, **kw)


def test_level_boundaries():
    th = TH.trunk_angle
    assert level_for(10, th) == 0
    assert level_for(10.01, th) == 1
    assert level_for(20, th) == 1
    assert level_for(20.01, th) == 2


def test_worst_metric_wins():
    a = classify(metrics(trunk_angle=5, shoulder_tilt=8), TH)
    assert a.label == PostureLabel.BAD
    assert a.issues == ["shoulder_tilt"]


def test_unknown_when_nothing_measurable():
    assert classify(metrics(), TH).label == PostureLabel.UNKNOWN


def test_correct():
    assert classify(metrics(trunk_angle=3, head_tilt=2), TH).label == PostureLabel.CORRECT


def test_state_change_requires_persistence():
    an = TemporalPostureAnalyzer(TH, SmoothingConfig(ema_alpha=1.0, min_state_seconds=2.0))
    assert an.update(metrics(trunk_angle=3), 0.0).label == PostureLabel.CORRECT
    # mauvaise posture breve (1 s) : ignoree
    assert an.update(metrics(trunk_angle=40), 0.5).label == PostureLabel.CORRECT
    assert an.update(metrics(trunk_angle=40), 1.5).label == PostureLabel.CORRECT
    # persistante (>= 2 s) : acceptee
    assert an.update(metrics(trunk_angle=40), 2.6).label == PostureLabel.BAD


def test_brief_glitch_resets_candidate():
    an = TemporalPostureAnalyzer(TH, SmoothingConfig(ema_alpha=1.0, min_state_seconds=2.0))
    an.update(metrics(trunk_angle=3), 0.0)
    an.update(metrics(trunk_angle=40), 1.0)
    an.update(metrics(trunk_angle=3), 1.5)   # retour a la normale
    assert an.update(metrics(trunk_angle=40), 3.2).label == PostureLabel.CORRECT


def test_ema_smooths_noise():
    an = TemporalPostureAnalyzer(TH, SmoothingConfig(ema_alpha=0.3, min_state_seconds=0))
    an.update(metrics(trunk_angle=5), 0.0)
    a = an.update(metrics(trunk_angle=25), 0.1)
    assert a.metrics.trunk_angle == 0.3 * 25 + 0.7 * 5


def test_missing_metric_dropped_after_hold():
    an = TemporalPostureAnalyzer(TH, SmoothingConfig(ema_alpha=1.0, metric_hold_seconds=1.0))
    an.update(metrics(trunk_angle=5), 0.0)
    assert an.update(metrics(), 0.5).metrics.trunk_angle == 5
    assert an.update(metrics(), 2.0).metrics.trunk_angle is None
