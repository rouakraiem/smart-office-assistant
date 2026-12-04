"""Estimation de pose MediaPipe appliquee au crop de chaque personne suivie.

MediaPipe n'attribue pas d'identifiants stables : on l'execute sur la bbox de
chaque track ByteTrack, ce qui associe naturellement un squelette a un ID.
"""
from __future__ import annotations

from typing import Optional

import cv2
import numpy as np

from ..common.config import PoseConfig, resolve_path
from ..common.errors import ModelNotFoundError
from ..common.types import BBox, Landmark, PoseResult

MIN_CROP_SIZE = 48  # px : en dessous, la pose n'est pas fiable

# Indices MediaPipe Pose
NOSE, L_EAR, R_EAR = 0, 7, 8
L_SHOULDER, R_SHOULDER = 11, 12
L_HIP, R_HIP = 23, 24
L_KNEE, R_KNEE = 25, 26

# Squelette dessine a l'ecran (haut du corps + jambes)
SKELETON_CONNECTIONS = [
    (L_EAR, NOSE), (NOSE, R_EAR),
    (L_SHOULDER, R_SHOULDER), (L_SHOULDER, L_HIP), (R_SHOULDER, R_HIP), (L_HIP, R_HIP),
    (L_SHOULDER, 13), (13, 15), (R_SHOULDER, 14), (14, 16),
    (L_HIP, L_KNEE), (L_KNEE, 27), (R_HIP, R_KNEE), (R_KNEE, 28),
]


class MediaPipePoseEstimator:
    def __init__(self, cfg: PoseConfig) -> None:
        self._cfg = cfg
        try:
            import mediapipe as mp
            from mediapipe.tasks import python as mp_python
            from mediapipe.tasks.python import vision
        except ImportError as exc:
            raise ModelNotFoundError(
                "Le paquet 'mediapipe' n'est pas installe : pip install -r requirements.txt"
            ) from exc
        path = resolve_path(cfg.model_path)
        if not path.is_file():
            raise ModelNotFoundError(
                f"Modele MediaPipe introuvable : {path}\n"
                "Executez : python scripts/download_models.py"
            )
        self._mp = mp
        options = vision.PoseLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(path)),
            running_mode=vision.RunningMode.IMAGE,
            num_poses=1,
            min_pose_detection_confidence=cfg.min_detection_confidence,
            min_pose_presence_confidence=cfg.min_presence_confidence,
            min_tracking_confidence=cfg.min_tracking_confidence,
        )
        self._landmarker = vision.PoseLandmarker.create_from_options(options)

    def _crop_box(self, bbox: BBox, w: int, h: int) -> tuple[int, int, int, int]:
        mx, my = bbox.width * self._cfg.crop_margin, bbox.height * self._cfg.crop_margin
        x1 = max(0, int(bbox.x1 - mx))
        y1 = max(0, int(bbox.y1 - my))
        x2 = min(w, int(bbox.x2 + mx))
        y2 = min(h, int(bbox.y2 + my))
        return x1, y1, x2, y2

    def estimate(self, image: np.ndarray, bbox: BBox) -> Optional[PoseResult]:
        h, w = image.shape[:2]
        x1, y1, x2, y2 = self._crop_box(bbox, w, h)
        cw, ch = x2 - x1, y2 - y1
        if cw < MIN_CROP_SIZE or ch < MIN_CROP_SIZE:
            return None
        rgb = cv2.cvtColor(image[y1:y2, x1:x2], cv2.COLOR_BGR2RGB)
        mp_image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB,
                                  data=np.ascontiguousarray(rgb))
        result = self._landmarker.detect(mp_image)
        if not result.pose_landmarks:
            return None
        landmarks = tuple(
            Landmark(x=x1 + lm.x * cw, y=y1 + lm.y * ch, visibility=float(lm.visibility or 0.0))
            for lm in result.pose_landmarks[0]
        )
        return PoseResult(landmarks)

    def close(self) -> None:
        self._landmarker.close()
