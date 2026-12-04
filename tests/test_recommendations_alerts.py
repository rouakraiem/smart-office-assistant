from smart_office.alert_management.manager import AlertManager
from smart_office.common.config import AlertConfig, RecommendationConfig, ScoringConfig
from smart_office.common.types import (
    ActivitySnapshot, PostureAssessment, PostureLabel, PostureMetrics, Recommendation,
    ScoreResult, SittingState, ViewType,
)
from smart_office.recommendation_engine.engine import RecommendationEngine, load_catalog

NO_SCORE = ScoreResult(None, {})


def act(sitting=0.0, idle=False):
    return ActivitySnapshot(SittingState.SITTING, 0.1, idle, 0.0, sitting)


def assess(**levels):
    return PostureAssessment(PostureLabel.BAD, PostureMetrics(ViewType.PROFILE), levels)


def make_engine(**kw):
    return RecommendationEngine(RecommendationConfig(**kw), ScoringConfig())


def test_catalog_complete_and_not_medical():
    cat = load_catalog()
    for rule in ("head_forward", "trunk_lean", "shoulders_uneven", "head_tilted",
                 "prolonged_sitting", "prolonged_idle", "low_score"):
        assert cat[rule]["title"] and cat[rule]["message"]
    text = " ".join(e["message"].lower() for e in cat.values())
    assert "diagnostic" not in text and "fatigue" not in text


def test_issue_needs_persistence():
    eng = make_engine(issue_min_seconds=5)
    for _ in range(4):
        assert eng.evaluate(1.0, assess(head_forward_angle=2), act(), NO_SCORE) == []
    recs = eng.evaluate(1.0, assess(head_forward_angle=2), act(), NO_SCORE)
    assert [r.rule_id for r in recs] == ["head_forward"] and recs[0].severity == "warning"


def test_issue_counter_resets_when_fixed():
    eng = make_engine(issue_min_seconds=3)
    for _ in range(2):
        eng.evaluate(1.0, assess(trunk_angle=1), act(), NO_SCORE)
    eng.evaluate(1.0, assess(trunk_angle=0), act(), NO_SCORE)
    assert eng.evaluate(1.0, assess(trunk_angle=1), act(), NO_SCORE) == []


def test_no_pose_does_not_change_counters():
    eng = make_engine(issue_min_seconds=3)
    eng.evaluate(2.0, assess(trunk_angle=1), act(), NO_SCORE)
    eng.evaluate(5.0, None, act(), NO_SCORE)
    assert eng.evaluate(1.0, assess(trunk_angle=1), act(), NO_SCORE)


def test_break_reminder_and_severity_escalation():
    eng = make_engine(pause_after_minutes=45)
    assert eng.evaluate(1, None, act(sitting=44 * 60), NO_SCORE) == []
    assert eng.evaluate(1, None, act(sitting=46 * 60), NO_SCORE)[0].severity == "warning"
    assert eng.evaluate(1, None, act(sitting=95 * 60), NO_SCORE)[0].severity == "critical"


def test_idle_is_presented_as_activity_indicator():
    rec = make_engine().evaluate(1, None, act(idle=True), NO_SCORE)[0]
    assert rec.rule_id == "prolonged_idle" and rec.category == "activity"


def test_low_score_needs_duration():
    eng = make_engine(low_score_threshold=50, low_score_min_seconds=3)
    low = ScoreResult(30.0, {})
    assert eng.evaluate(2, None, act(), low) == []
    assert eng.evaluate(2, None, act(), low)[0].rule_id == "low_score"
    assert eng.evaluate(2, None, act(), ScoreResult(80.0, {})) == []


REC = Recommendation("head_forward", "posture", "warning", "t", "m")
BREAK = Recommendation("prolonged_sitting", "break", "warning", "t", "m")


def test_alert_cooldown():
    mgr = AlertManager(AlertConfig(cooldown_seconds=100, break_cooldown_seconds=500))
    assert len(mgr.submit(0, 1, [REC])) == 1
    assert mgr.submit(50, 1, [REC]) == []
    assert len(mgr.submit(100, 1, [REC])) == 1
    assert len(mgr.history) == 2 and mgr.history[1].id == 2


def test_alert_retriggers_after_resolution():
    mgr = AlertManager(AlertConfig(cooldown_seconds=1000))
    mgr.submit(0, 1, [REC])
    mgr.submit(10, 1, [])           # condition disparue
    assert len(mgr.submit(20, 1, [REC])) == 1


def test_break_uses_its_own_cooldown_and_tracks_are_independent():
    mgr = AlertManager(AlertConfig(cooldown_seconds=10, break_cooldown_seconds=500))
    mgr.submit(0, 1, [BREAK])
    assert mgr.submit(100, 1, [BREAK]) == []
    assert len(mgr.submit(100, 2, [BREAK])) == 1
