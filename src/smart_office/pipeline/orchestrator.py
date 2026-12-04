"""Orchestration frame par frame : detection -> tracking -> pose -> posture."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Optional

from ..common.config import AppConfig
from ..common.types import Frame, PoseResult, PostureAssessment, PostureLabel, Track
from ..person_detection.yolo_detector import YoloPersonDetector
from ..person_tracking.bytetrack_tracker import ByteTrackTracker, TrackStore
from ..pose_estimation.mediapipe_estimator import MediaPipePoseEstimator
from ..posture_analysis.metrics import compute_metrics
from ..posture_analysis.temporal import TemporalPostureAnalyzer


@dataclass
class TrackResult:
    track: Track
    pose: Optional[PoseResult]
    assessment: Optional[PostureAssessment]


@dataclass
class FrameResult:
    frame_index: int
    timestamp: float
    tracks: list[TrackResult]


class VisionPipeline:
    """Les modeles sont charges au constructeur : une erreur de modele manquant
    est donc levee avant le debut du traitement."""

    def __init__(self, cfg: AppConfig, fps: float, enable_pose: bool = True) -> None:
        self.cfg = cfg
        self.detector = YoloPersonDetector(cfg.detection)
        self.tracker = ByteTrackTracker(cfg.tracking, fps)
        self.track_store = TrackStore(cfg.tracking.trail_length)
        self.pose_estimator = MediaPipePoseEstimator(cfg.pose) if enable_pose else None
        self._analyzers: dict[int, TemporalPostureAnalyzer] = {}
        self._poses: dict[int, Optional[PoseResult]] = {}
        self._assessments: dict[int, Optional[PostureAssessment]] = {}

    def process(self, frame: Frame) -> FrameResult:
        detections = self.detector.detect(frame.image)
        tracks = self.tracker.update(detections)
        for stale_id in self.track_store.update(tracks, frame.timestamp):
            self._analyzers.pop(stale_id, None)
            self._poses.pop(stale_id, None)
            self._assessments.pop(stale_id, None)

        results: list[TrackResult] = []
        n = self.cfg.pose.every_n_frames
        for tr in tracks:
            tid = tr.track_id
            if self.pose_estimator is not None:
                # decalage par ID : evite que toutes les poses tombent sur la meme frame
                if tid not in self._poses or (frame.index + tid) % n == 0:
                    pose = self.pose_estimator.estimate(frame.image, tr.bbox)
                    self._poses[tid] = pose
                    self._assessments[tid] = self._assess(tid, pose, tr, frame.timestamp)
            results.append(TrackResult(tr, self._poses.get(tid), self._assessments.get(tid)))
        return FrameResult(frame.index, frame.timestamp, results)

    def _assess(self, tid: int, pose: Optional[PoseResult], tr: Track,
                t: float) -> Optional[PostureAssessment]:
        if pose is None:
            return None
        analyzer = self._analyzers.setdefault(
            tid, TemporalPostureAnalyzer(self.cfg.posture_thresholds, self.cfg.smoothing))
        raw = compute_metrics(pose, tr.bbox, self.cfg.view, self.cfg.pose.min_visibility)
        return analyzer.update(raw, t)

    def close(self) -> None:
        if self.pose_estimator is not None:
            self.pose_estimator.close()


class PostureSummary:
    """Temps cumule (secondes) par personne et par etat de posture, calcule sur les timestamps reels."""

    def __init__(self) -> None:
        self.seconds: dict[int, dict[str, float]] = defaultdict(lambda: defaultdict(float))
        self._last_t: Optional[float] = None

    def add(self, result: FrameResult) -> None:
        dt = 0.0 if self._last_t is None else max(0.0, result.timestamp - self._last_t)
        self._last_t = result.timestamp
        for tr in result.tracks:
            label = tr.assessment.label if tr.assessment else PostureLabel.UNKNOWN
            self.seconds[tr.track.track_id][label.value] += dt
