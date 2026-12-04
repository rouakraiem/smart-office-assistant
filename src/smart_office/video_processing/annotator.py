"""Dessin des resultats sur la frame (bbox, ID, squelette, posture, trajectoire)."""
from __future__ import annotations

from typing import Optional

import cv2
import numpy as np

from ..common.types import PostureLabel
from ..person_tracking.bytetrack_tracker import TrackStore
from ..pipeline.orchestrator import FrameResult
from ..pose_estimation.mediapipe_estimator import SKELETON_CONNECTIONS

# BGR
COLORS = {
    PostureLabel.CORRECT: (80, 175, 76),
    PostureLabel.WARNING: (0, 140, 255),
    PostureLabel.BAD: (60, 60, 230),
    PostureLabel.UNKNOWN: (160, 160, 160),
}
LABEL_TEXT = {
    PostureLabel.CORRECT: "CORRECTE",
    PostureLabel.WARNING: "ATTENTION",
    PostureLabel.BAD: "MAUVAISE",
    PostureLabel.UNKNOWN: "N/A",
}


def annotate(image: np.ndarray, result: FrameResult, store: TrackStore,
             min_visibility: float = 0.5,
             scores: Optional[dict[int, Optional[float]]] = None) -> np.ndarray:
    out = image.copy()
    for tr in result.tracks:
        label = tr.assessment.label if tr.assessment else PostureLabel.UNKNOWN
        color = COLORS[label]
        b = tr.track.bbox
        p1, p2 = (int(b.x1), int(b.y1)), (int(b.x2), int(b.y2))
        cv2.rectangle(out, p1, p2, color, 2)

        trail = store.trail(tr.track.track_id)
        for a, c in zip(trail, trail[1:]):
            cv2.line(out, (int(a[0]), int(a[1])), (int(c[0]), int(c[1])), color, 1)

        if tr.pose is not None:
            lms = tr.pose.landmarks
            for i, j in SKELETON_CONNECTIONS:
                if lms[i].visibility >= min_visibility and lms[j].visibility >= min_visibility:
                    cv2.line(out, (int(lms[i].x), int(lms[i].y)), (int(lms[j].x), int(lms[j].y)),
                             (255, 255, 255), 2)
            for lm in lms:
                if lm.visibility >= min_visibility:
                    cv2.circle(out, (int(lm.x), int(lm.y)), 3, color, -1)

        text = f"ID {tr.track.track_id} | {LABEL_TEXT[label]}"
        score = (scores or {}).get(tr.track.track_id)
        if score is not None:
            text += f" | {score:.0f}/100"
        (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)
        y0 = max(th + 8, p1[1])
        cv2.rectangle(out, (p1[0], y0 - th - 8), (p1[0] + tw + 8, y0), color, -1)
        cv2.putText(out, text, (p1[0] + 4, y0 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                    (255, 255, 255), 1, cv2.LINE_AA)
    return out
