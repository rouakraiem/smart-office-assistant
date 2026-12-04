import pytest

from smart_office.posture_analysis.angles import angle_from_horizontal, angle_from_vertical, distance


def test_vertical_alignment_is_zero():
    assert angle_from_vertical((100, 50), (100, 200)) == pytest.approx(0)


def test_45_degrees():
    assert angle_from_vertical((150, 100), (100, 150)) == pytest.approx(45)


def test_horizontal_segment_is_90():
    assert angle_from_vertical((200, 100), (100, 100)) == pytest.approx(90)


def test_sign_independent():
    assert angle_from_vertical((50, 100), (100, 150)) == pytest.approx(
        angle_from_vertical((150, 100), (100, 150)))


def test_horizontal_line():
    assert angle_from_horizontal((0, 100), (100, 100)) == pytest.approx(0)
    assert angle_from_horizontal((0, 100), (100, 110)) == pytest.approx(5.71, abs=0.01)
    assert angle_from_horizontal((100, 110), (0, 100)) == pytest.approx(5.71, abs=0.01)


def test_distance():
    assert distance((0, 0), (3, 4)) == 5
