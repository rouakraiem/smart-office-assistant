"""Suivi multi-personnes ByteTrack (implementation de la librairie `supervision`)."""
from __future__ import annotations

from collections import deque

import numpy as np

from ..common.config import TrackingConfig
from ..common.errors import ModelNotFoundError
from ..common.types import BBox, Detection, Track


class ByteTrackTracker:
    def __init__(self, cfg: TrackingConfig, fps: float) -> None:
        try:
            import supervision as sv
        except ImportError as exc:
            raise ModelNotFoundError(
                "Le paquet 'supervision' n'est pas installe : pip install -r requirements.txt"
            ) from exc
        self._sv = sv
        self._tracker = sv.ByteTrack(
            track_activation_threshold=cfg.activation_threshold,
            lost_track_buffer=cfg.lost_track_buffer,
            minimum_matching_threshold=cfg.matching_threshold,
            frame_rate=max(1, int(round(fps))),
            minimum_consecutive_frames=cfg.minimum_consecutive_frames,
        )

    def update(self, detections: list[Detection]) -> list[Track]:
        """Doit etre appele a chaque frame, meme sans detection (vieillissement des tracks)."""
        sv = self._sv
        if detections:
            dets = sv.Detections(
                xyxy=np.array([[d.bbox.x1, d.bbox.y1, d.bbox.x2, d.bbox.y2] for d in detections],
                              dtype=np.float32),
                confidence=np.array([d.confidence for d in detections], dtype=np.float32),
                class_id=np.zeros(len(detections), dtype=int),
            )
        else:
            dets = sv.Detections.empty()
        out = self._tracker.update_with_detections(dets)
        tracks: list[Track] = []
        if out.tracker_id is None:
            return tracks
        for i in range(len(out)):
            conf = float(out.confidence[i]) if out.confidence is not None else 0.0
            tracks.append(Track(int(out.tracker_id[i]), BBox(*map(float, out.xyxy[i])), conf))
        return tracks


class TrackStore:
    """Historique des trajectoires par identifiant (centres de bbox, en pixels)."""

    def __init__(self, trail_length: int, max_idle_seconds: float = 5.0) -> None:
        self._trail_length = trail_length
        self._max_idle = max_idle_seconds
        self._trails: dict[int, deque] = {}
        self._last_seen: dict[int, float] = {}

    def update(self, tracks: list[Track], timestamp: float) -> list[int]:
        """Met a jour les trajectoires. Retourne les ids purges (inactifs trop longtemps)."""
        for t in tracks:
            self._trails.setdefault(t.track_id, deque(maxlen=self._trail_length)).append(t.bbox.center)
            self._last_seen[t.track_id] = timestamp
        stale = [i for i, seen in self._last_seen.items() if timestamp - seen > self._max_idle]
        for i in stale:
            self._trails.pop(i, None)
            self._last_seen.pop(i, None)
        return stale

    def trail(self, track_id: int) -> list[tuple[float, float]]:
        return list(self._trails.get(track_id, []))
