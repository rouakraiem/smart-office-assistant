"""Sources video : fichier ou webcam, avec erreurs explicites."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Iterator, Optional, Union

import cv2

from ..common.errors import VideoSourceError, WebcamUnavailableError
from ..common.types import Frame

SourceType = Union[int, str, Path]


class VideoSource:
    """Lit des frames horodatees.

    - fichier : timestamp = index / fps (deterministe, independant de la vitesse de traitement)
    - webcam  : timestamp = horloge monotone
    """

    def __init__(self, source: SourceType, max_width: Optional[int] = None,
                 fallback_fps: float = 30.0) -> None:
        self.source = source
        self.max_width = max_width
        self.is_webcam = isinstance(source, int)
        self._fallback_fps = fallback_fps
        self._cap: Optional[cv2.VideoCapture] = None
        self._index = 0
        self._t0 = 0.0
        self._pending: Optional[object] = None
        self.fps = fallback_fps
        self.frame_count = 0
        self.size = (0, 0)

    def open(self) -> "VideoSource":
        if self.is_webcam:
            cap = cv2.VideoCapture(self.source)
            if not cap.isOpened():
                cap.release()
                raise WebcamUnavailableError(
                    f"Webcam {self.source} indisponible : verifiez qu'elle est branchee, "
                    "non utilisee par une autre application et autorisee par le systeme."
                )
            # buffer minimal : evite d'accumuler des frames en retard (latence live)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        else:
            path = Path(self.source)
            if not path.is_file():
                raise VideoSourceError(f"Fichier video introuvable : {path}")
            cap = cv2.VideoCapture(str(path))
            if not cap.isOpened():
                cap.release()
                raise VideoSourceError(f"Video invalide ou format non supporte : {path}")

        ok, first = cap.read()
        if not ok or first is None:
            cap.release()
            raise VideoSourceError("Impossible de lire une image : source vide ou corrompue.")

        fps = cap.get(cv2.CAP_PROP_FPS)
        self.fps = fps if fps and 1.0 <= fps <= 240.0 else self._fallback_fps
        self.frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0) if not self.is_webcam else 0
        self._cap = cap
        self._pending = first
        self._t0 = time.monotonic()
        self.size = self._resize(first).shape[1::-1]
        return self

    def _resize(self, img):
        if self.max_width and img.shape[1] > self.max_width:
            scale = self.max_width / img.shape[1]
            return cv2.resize(img, (self.max_width, int(img.shape[0] * scale)),
                              interpolation=cv2.INTER_AREA)
        return img

    def read(self) -> Optional[Frame]:
        if self._cap is None:
            raise VideoSourceError("Source non ouverte : appelez open() d'abord.")
        if self._pending is not None:
            img, self._pending = self._pending, None
        else:
            ok, img = self._cap.read()
            if not ok or img is None:
                return None
        ts = time.monotonic() - self._t0 if self.is_webcam else self._index / self.fps
        frame = Frame(image=self._resize(img), index=self._index, timestamp=ts)
        self._index += 1
        return frame

    def __iter__(self) -> Iterator[Frame]:
        while (frame := self.read()) is not None:
            yield frame

    def close(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None

    def __enter__(self) -> "VideoSource":
        return self.open()

    def __exit__(self, *exc) -> None:
        self.close()
