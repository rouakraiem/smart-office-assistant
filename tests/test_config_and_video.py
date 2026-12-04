import cv2
import numpy as np
import pytest

from smart_office.common.config import AppConfig, load_config
from smart_office.common.errors import ConfigError, VideoSourceError
from smart_office.video_processing.sources import VideoSource


def test_default_yaml_is_valid():
    cfg = load_config()
    assert cfg.posture_thresholds.trunk_angle.ok < cfg.posture_thresholds.trunk_angle.warning


def test_invalid_threshold_rejected(tmp_path):
    f = tmp_path / "bad.yaml"
    f.write_text("posture_thresholds:\n  trunk_angle: {ok: 20, warning: 10}\n")
    with pytest.raises(ConfigError):
        load_config(f)


def test_missing_config():
    with pytest.raises(ConfigError):
        load_config("nope.yaml")


def test_defaults_construct():
    AppConfig()


def test_missing_video_file():
    with pytest.raises(VideoSourceError, match="introuvable"):
        VideoSource("does_not_exist.mp4").open()


def test_corrupt_video_file(tmp_path):
    f = tmp_path / "corrupt.mp4"
    f.write_bytes(b"this is not a video")
    with pytest.raises(VideoSourceError):
        VideoSource(str(f)).open()


def test_reads_all_frames_with_deterministic_timestamps(tmp_path):
    path = str(tmp_path / "t.avi")
    w = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"MJPG"), 10, (64, 48))
    for i in range(12):
        w.write(np.full((48, 64, 3), i * 10, np.uint8))
    w.release()
    with VideoSource(path) as src:
        frames = list(src)
    assert len(frames) == 12
    assert frames[0].timestamp == 0 and frames[10].timestamp == pytest.approx(1.0)


def test_resize_limits_width(tmp_path):
    path = str(tmp_path / "big.avi")
    w = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"MJPG"), 10, (640, 480))
    for _ in range(3):
        w.write(np.zeros((480, 640, 3), np.uint8))
    w.release()
    with VideoSource(path, max_width=320) as src:
        assert next(iter(src)).image.shape[:2] == (240, 320)
