"""Tests du backend. Le pipeline Computer Vision est remplace par un double de test
(`StubPipeline`) UNIQUEMENT pour verifier la plomberie : threads, persistance, flux,
suppression des videos, PDF. La CV elle-meme est validee avec scripts/run_cli_demo.py."""
import time

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend_api.app.db import Repository
from backend_api.app.main import create_app
from backend_api.app.services.analysis_service import AnalysisManager
from backend_api.app.services.report_service import build_report_pdf, fmt_duration
from backend_api.app.settings import Settings
from smart_office.common.errors import ModelNotFoundError, WebcamUnavailableError
from smart_office.common.types import (
    BBox, PostureAssessment, PostureLabel, PostureMetrics, Track, ViewType,
)
from smart_office.person_tracking.bytetrack_tracker import TrackStore
from smart_office.pipeline.orchestrator import FrameResult, TrackResult


class StubPipeline:
    def __init__(self, cfg, fps):
        self.track_store = TrackStore(10)

    def process(self, frame):
        tr = Track(1, BBox(10, 10, 150, 130), 0.9)
        self.track_store.update([tr], frame.timestamp)
        label = PostureLabel.BAD if frame.timestamp > 0.5 else PostureLabel.CORRECT
        a = PostureAssessment(label, PostureMetrics(ViewType.FRONT), {"shoulder_tilt": 2 if label == PostureLabel.BAD else 0})
        return FrameResult(frame.index, frame.timestamp, [TrackResult(tr, None, a)])

    def close(self):
        pass


def make_video(path, seconds=1.0, fps=20):
    w = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), fps, (160, 120))
    for i in range(int(seconds * fps)):
        w.write(np.full((120, 160, 3), (i * 5) % 255, np.uint8))
    w.release()


@pytest.fixture
def env(tmp_path):
    settings = Settings(data_dir=tmp_path / "data")
    repo = Repository(settings.db_path)
    manager = AnalysisManager(repo, settings, pipeline_factory=lambda cfg, fps: StubPipeline(cfg, fps))
    app = create_app(settings, manager)
    return TestClient(app), settings, manager


def upload(client, path, name="clip.avi"):
    with open(path, "rb") as f:
        return client.post("/api/videos/upload", files={"file": (name, f, "video/x-msvideo")})


def wait_finished(client, timeout=15):
    end = time.time() + timeout
    while time.time() < end:
        st = client.get("/api/analysis/status").json()
        if st["state"] in ("finished", "error"):
            return st
        time.sleep(0.1)
    raise AssertionError("analyse non terminee")


def test_health_and_empty_state(env):
    client, *_ = env
    assert "ok" in client.get("/api/health").json()
    assert client.get("/api/sessions").json() == []
    ov = client.get("/api/stats/overview").json()
    assert ov["sessions_count"] == 0 and ov["avg_score"] is None
    assert client.get("/api/sessions/999").status_code == 404
    assert client.get("/api/sessions/999/report.pdf").status_code == 404
    assert client.get("/api/stream").status_code == 404


def test_upload_rejects_bad_extension_and_corrupt_video(env, tmp_path):
    client, *_ = env
    bad = tmp_path / "x.txt"
    bad.write_text("hello")
    assert upload(client, bad, "x.txt").status_code == 400
    corrupt = tmp_path / "c.mp4"
    corrupt.write_bytes(b"not a video")
    r = upload(client, corrupt, "c.mp4")
    assert r.status_code == 400
    assert list((env[1].upload_dir).iterdir()) == []  # fichier invalide supprime


def test_full_analysis_flow_persists_and_deletes_video(env, tmp_path):
    client, settings, _ = env
    video = tmp_path / "v.avi"
    make_video(video, seconds=1.5)
    up = upload(client, video).json()
    assert up["frames"] > 0 and up["fps"] > 0

    r = client.post("/api/analysis/start", json={"source": "video", "video_id": up["video_id"],
                                                 "video_name": "clip.avi"})
    assert r.status_code == 200
    sid = r.json()["session_id"]
    # une seconde analyse est refusee pendant que la premiere tourne
    assert client.post("/api/analysis/start", json={"source": "video", "video_id": up["video_id"]}).status_code == 409
    st = wait_finished(client)
    assert st["state"] == "finished"

    detail = client.get(f"/api/sessions/{sid}").json()
    assert detail["status"] == "completed" and detail["source_name"] == "clip.avi"
    assert detail["person_count"] == 1 and detail["avg_score"] is not None
    assert detail["label_seconds"]["bad"] > 0 and detail["label_seconds"]["correct"] > 0
    assert any(e["kind"] == "posture" for e in detail["events"])
    assert len(detail["timeline"]) >= 1

    # confidentialite : pas de consentement -> la video importee est supprimee
    assert list(settings.upload_dir.iterdir()) == []
    assert detail["has_recording"] is False
    assert client.get(f"/api/sessions/{sid}/recording").status_code == 404

    assert client.get("/api/stats/overview").json()["sessions_count"] == 1
    pdf = client.get(f"/api/sessions/{sid}/report.pdf")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")

    assert client.delete(f"/api/sessions/{sid}").status_code == 200
    assert client.get(f"/api/sessions/{sid}").status_code == 404


def test_consent_keeps_annotated_recording(env, tmp_path):
    client, settings, _ = env
    video = tmp_path / "v.avi"
    make_video(video, seconds=1.0)
    up = upload(client, video).json()
    sid = client.post("/api/analysis/start", json={
        "source": "video", "video_id": up["video_id"], "consent_recording": True}).json()["session_id"]
    wait_finished(client)
    assert client.get(f"/api/sessions/{sid}").json()["has_recording"] is True
    assert (settings.recordings_dir / f"session_{sid}.mp4").is_file()
    client.delete(f"/api/sessions/{sid}")
    assert not (settings.recordings_dir / f"session_{sid}.mp4").exists()


def test_stop_and_stream(env, tmp_path):
    client, _, manager = env
    video = tmp_path / "long.avi"
    make_video(video, seconds=6.0)
    up = upload(client, video).json()
    sid = client.post("/api/analysis/start", json={"source": "video", "video_id": up["video_id"]}).json()["session_id"]
    time.sleep(0.8)
    chunk = next(manager.stream())
    assert chunk.startswith(b"--frame") and b"image/jpeg" in chunk
    live = client.get("/api/analysis/status").json()
    assert live["state"] == "running" and live["persons"][0]["track_id"] == 1
    assert client.post("/api/analysis/stop").json()["session_id"] == sid
    assert client.get(f"/api/sessions/{sid}").json()["status"] == "stopped"


def test_start_errors_are_explicit(tmp_path):
    settings = Settings(data_dir=tmp_path / "data")
    repo = Repository(settings.db_path)

    def no_webcam(*a, **k):
        raise WebcamUnavailableError("Webcam 0 indisponible")

    c1 = TestClient(create_app(settings, AnalysisManager(repo, settings, source_factory=no_webcam)))
    r = c1.post("/api/analysis/start", json={"source": "webcam"})
    assert r.status_code == 400 and "Webcam" in r.json()["detail"]

    video = tmp_path / "v.avi"
    make_video(video)

    def missing_model(cfg, fps):
        raise ModelNotFoundError("Modele YOLO introuvable")

    c2 = TestClient(create_app(settings, AnalysisManager(repo, settings, pipeline_factory=missing_model)))
    vid = upload(c2, video).json()["video_id"]
    r = c2.post("/api/analysis/start", json={"source": "video", "video_id": vid})
    assert r.status_code == 503 and "Modele" in r.json()["detail"]
    assert repo.list_sessions() == []  # aucune session fantome

    assert c2.post("/api/analysis/start", json={"source": "video", "video_id": "../../etc/passwd"}).status_code == 400


def test_config_roundtrip_and_validation(env):
    client, *_ = env
    cfg = client.get("/api/config").json()["config"]
    cfg["posture_thresholds"]["trunk_angle"] = {"ok": 8, "warning": 15}
    r = client.put("/api/config", json=cfg)
    assert r.status_code == 200 and r.json()["customized"] is True
    assert client.get("/api/config").json()["config"]["posture_thresholds"]["trunk_angle"]["ok"] == 8
    cfg["posture_thresholds"]["trunk_angle"] = {"ok": 30, "warning": 15}
    assert client.put("/api/config", json=cfg).status_code == 422
    assert client.delete("/api/config").json()["customized"] is False


def test_recommendations_overview_aggregates(env, tmp_path):
    client, settings, manager = env
    cfg = client.get("/api/config").json()["config"]
    cfg["recommendations"]["issue_min_seconds"] = 0.2
    client.put("/api/config", json=cfg)
    video = tmp_path / "v.avi"
    make_video(video, seconds=1.5)
    up = upload(client, video).json()
    client.post("/api/analysis/start", json={"source": "video", "video_id": up["video_id"]})
    wait_finished(client)
    rec = client.get("/api/recommendations").json()
    assert any(r["rule_id"] == "shoulders_uneven" for r in rec["by_rule"])
    assert rec["history"][0]["session_id"] >= 1


def test_pdf_builds_with_empty_and_full_sessions():
    base = {"id": 1, "started_at": "2026-01-01T10:00:00+00:00", "source_name": "x", "status": "completed",
            "duration_s": 3700, "avg_score": None, "person_count": 0, "alert_count": 0, "sitting_s": 0,
            "standing_s": 0, "idle_s": 0, "active_s": 0, "label_seconds": {}, "persons": [],
            "timeline": [], "events": [], "alerts": []}
    assert build_report_pdf(base).startswith(b"%PDF")
    full = dict(base, avg_score=72.4, label_seconds={"correct": 100, "bad": 20},
                persons=[{"track_id": 1, "avg_score": 72.4, "sitting_s": 100, "idle_s": 5,
                          "max_continuous_sitting_s": 90, "alert_count": 1}],
                timeline=[{"t": i, "score": 60 + i % 30, "track_id": 1} for i in range(60)],
                alerts=[{"t": 30, "track_id": 1, "severity": "warning", "title": "Pause recommandée",
                         "message": "Levez-vous."}])
    assert build_report_pdf(full).startswith(b"%PDF")


def test_fmt_duration():
    assert fmt_duration(45) == "45 s" and fmt_duration(125) == "2 min 05 s" and fmt_duration(3700) == "1 h 01 min"
