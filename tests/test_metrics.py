import math

import pytest

from helpers import make_pose
from smart_office.common.config import ViewConfig
from smart_office.common.types import BBox, ViewType
from smart_office.posture_analysis.metrics import compute_metrics

VIEW = ViewConfig()
BBOX = BBox(0, 0, 300, 600)
L_EAR, R_EAR, L_SH, R_SH, L_HIP, R_HIP = 7, 8, 11, 12, 23, 24


def test_frontal_upright_has_no_tilt():
    pose = make_pose({L_SH: (100, 200), R_SH: (200, 200), L_HIP: (110, 320), R_HIP: (190, 320),
                      L_EAR: (125, 120), R_EAR: (175, 120)})
    m = compute_metrics(pose, BBOX, VIEW, 0.5)
    assert m.view == ViewType.FRONT
    assert m.trunk_angle == pytest.approx(0, abs=1e-6)
    assert m.shoulder_tilt == pytest.approx(0, abs=1e-6)
    assert m.head_tilt == pytest.approx(0, abs=1e-6)
    assert m.head_forward_angle is None  # non applicable en vue de face


def test_frontal_uneven_shoulders():
    pose = make_pose({L_SH: (100, 200), R_SH: (200, 220), L_HIP: (110, 320), R_HIP: (190, 320)})
    m = compute_metrics(pose, BBOX, VIEW, 0.5)
    assert m.shoulder_tilt == pytest.approx(math.degrees(math.atan2(20, 100)))


def test_profile_head_forward():
    # epaules quasi superposees (profil), oreille decalee de 60 px vers l'avant
    pose = make_pose({L_SH: (200, 200), R_SH: (205, 200), L_HIP: (200, 400), R_HIP: (205, 400),
                      L_EAR: (260, 120), R_EAR: (262, 120)})
    m = compute_metrics(pose, BBOX, VIEW, 0.5)
    assert m.view == ViewType.PROFILE
    assert m.head_forward_angle == pytest.approx(math.degrees(math.atan2(60, 80)), abs=1e-6)
    assert m.shoulder_tilt is None and m.head_tilt is None


def test_trunk_lean_in_profile():
    pose = make_pose({L_SH: (260, 200), R_SH: (262, 200), L_HIP: (200, 400), R_HIP: (202, 400)})
    m = compute_metrics(pose, BBOX, VIEW, 0.5)
    assert m.trunk_angle == pytest.approx(math.degrees(math.atan2(60, 200)), abs=0.5)


def test_invisible_landmarks_yield_none():
    pose = make_pose({L_SH: (100, 200), R_SH: (200, 200)}, visibility=0.1)
    m = compute_metrics(pose, BBOX, VIEW, 0.5)
    assert m.view == ViewType.AMBIGUOUS
    assert all(v is None for v in m.as_dict().values())


def test_upper_body_only_uses_bbox_ratio():
    # hanches masquees (bureau) : vue de face deduite du rapport largeur d'epaules / hauteur bbox
    pose = make_pose({L_SH: (100, 200), R_SH: (240, 200), L_EAR: (150, 100), R_EAR: (190, 100)})
    m = compute_metrics(pose, BBox(0, 0, 300, 350), VIEW, 0.5)
    assert m.view == ViewType.FRONT
    assert m.trunk_angle is None
    assert m.shoulder_tilt == pytest.approx(0, abs=1e-6)
