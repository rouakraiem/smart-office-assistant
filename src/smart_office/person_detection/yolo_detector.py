"""Detection de personnes (YOLO preentraine, classe COCO 'person')."""
from __future__ import annotations

import logging

import numpy as np

from ..common.config import DetectionConfig, resolve_path
from ..common.device import is_cuda, resolve_device
from ..common.errors import ModelNotFoundError
from ..common.types import BBox, Detection

PERSON_CLASS_ID = 0
logger = logging.getLogger(__name__)


class YoloPersonDetector:
    def __init__(self, cfg: DetectionConfig) -> None:
        self._cfg = cfg
        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise ModelNotFoundError(
                "Le paquet 'ultralytics' n'est pas installe : pip install -r requirements.txt"
            ) from exc
        path = resolve_path(cfg.model_path)
        if not path.is_file():
            raise ModelNotFoundError(
                f"Modele YOLO introuvable : {path}\n"
                "Executez : python scripts/download_models.py"
            )
        self._model = YOLO(str(path))
        self._device = resolve_device(cfg.device)
        self._half = is_cuda(self._device)  # FP16 accelere l'inference sur GPU
        logger.info("Inference YOLO sur '%s' (FP16: %s)", self._device, self._half)

    def detect(self, image: np.ndarray) -> list[Detection]:
        result = self._model.predict(
            image,
            classes=[PERSON_CLASS_ID],
            conf=self._cfg.confidence,
            imgsz=self._cfg.imgsz,
            device=self._device,
            half=self._half,
            verbose=False,
        )[0]
        if result.boxes is None or len(result.boxes) == 0:
            return []
        xyxy = result.boxes.xyxy.cpu().numpy()
        conf = result.boxes.conf.cpu().numpy()
        return [Detection(BBox(*map(float, b)), float(c)) for b, c in zip(xyxy, conf)]
