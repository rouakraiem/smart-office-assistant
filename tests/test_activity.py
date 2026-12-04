import pytest

from helpers import make_pose
from smart_office.activity_monitoring.activity_state import ActivityTracker
from smart_office.activity_monitoring.motion import MotionEstimator
from smart_office.activity_monitoring.sitting import classify_sitting
from smart_office.common.config import ActivityConfig
from smart_office.common.types import BBox, SittingState

CFG = ActivityConfig(idle_min_seconds=10, break_min_seconds=5, state_min_seconds=1)
SH_L, SH_R, HIP_L, HIP_R, KNEE_L, KNEE_R = 11, 12, 23, 24, 25, 26


def test_static_person_has_low_motion():
    est = MotionEstimator(2.0)
    motion = None
    for i in range(60):
        jitter = (i % 2) * 2  # bruit de 2 px
        motion = est.update(i / 10, BBox(100 + jitter, 100, 200 + jitter, 600), None)
    assert motion is not None and motion < 0.01


def test_moving_person_has_high_motion():
    est = MotionEstimator(2.0)
    motion = None
    for i in range(60):
        motion = est.update(i / 10, BBox(100 + 20 * i / 10 * 5, 100, 200 + 100 * i / 10, 600), None)
    assert motion > 0.1


def test_motion_unknown_until_enough_history():
    est = MotionEstimator(2.0)
    assert est.update(0.0, BBox(0, 0, 100, 500), None) is None


def test_sitting_from_thigh_geometry():
    sitting = make_pose({SH_L: (100, 100), SH_R: (200, 100), HIP_L: (110, 300), HIP_R: (190, 300),
                         KNEE_L: (110, 310), KNEE_R: (190, 310)})
    standing = make_pose({SH_L: (100, 100), SH_R: (200, 100), HIP_L: (110, 300), HIP_R: (190, 300),
                          KNEE_L: (110, 480), KNEE_R: (190, 480)})
    bb = BBox(0, 0, 300, 600)
    assert classify_sitting(sitting, bb, CFG, 0.5) == SittingState.SITTING
    assert classify_sitting(standing, bb, CFG, 0.5) == SittingState.STANDING


def test_sitting_fallback_on_bbox_shape():
    assert classify_sitting(None, BBox(0, 0, 400, 450), CFG, 0.5) == SittingState.SITTING
    assert classify_sitting(None, BBox(0, 0, 200, 600), CFG, 0.5) == SittingState.STANDING
    assert classify_sitting(None, BBox(0, 0, 0, 0), CFG, 0.5) == SittingState.UNKNOWN


def test_idle_detected_after_threshold_and_reset_by_movement():
    tr = ActivityTracker(CFG)
    still = BBox(100, 100, 400, 450)
    snap = None
    for i in range(150):  # 15 s immobile a 10 fps
        snap = tr.update(i / 10, still, None)
    assert snap.is_idle and snap.low_motion_seconds >= 10
    # mouvement ample sur 3 s
    for i in range(150, 180):
        snap = tr.update(i / 10, BBox(100 + (i - 150) * 8, 100, 400 + (i - 150) * 8, 450), None)
    assert not snap.is_idle and snap.low_motion_seconds == 0


def test_continuous_sitting_reset_by_real_break_only():
    tr = ActivityTracker(CFG)
    sit, stand = BBox(0, 0, 400, 450), BBox(0, 0, 200, 600)
    for i in range(100):
        snap = tr.update(i / 10, sit, None)
    assert snap.continuous_sitting_seconds == pytest.approx(9.9, abs=0.2)
    # debout 2 s seulement : pas une pause (break_min = 5 s)
    for i in range(100, 120):
        snap = tr.update(i / 10, stand, None)
    assert snap.continuous_sitting_seconds > 9
    # debout 7 s : pause validee
    for i in range(120, 190):
        snap = tr.update(i / 10, stand, None)
    assert snap.continuous_sitting_seconds == 0
