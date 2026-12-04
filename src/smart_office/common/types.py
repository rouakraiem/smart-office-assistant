"""Types partages entre modules (aucune dependance a FastAPI ou a un modele IA)."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

import numpy as np


class PostureLabel(str, Enum):
    CORRECT = "correct"
    WARNING = "warning"
    BAD = "bad"
    UNKNOWN = "unknown"


class ViewType(str, Enum):
    FRONT = "front"
    PROFILE = "profile"
    AMBIGUOUS = "ambiguous"


@dataclass(frozen=True)
class BBox:
    x1: float
    y1: float
    x2: float
    y2: float

    @property
    def width(self) -> float:
        return max(0.0, self.x2 - self.x1)

    @property
    def height(self) -> float:
        return max(0.0, self.y2 - self.y1)

    @property
    def center(self) -> tuple[float, float]:
        return ((self.x1 + self.x2) / 2.0, (self.y1 + self.y2) / 2.0)


@dataclass(frozen=True)
class Detection:
    bbox: BBox
    confidence: float


@dataclass(frozen=True)
class Track:
    track_id: int
    bbox: BBox
    confidence: float


@dataclass(frozen=True)
class Landmark:
    """Coordonnees en pixels de la frame complete."""
    x: float
    y: float
    visibility: float


@dataclass(frozen=True)
class PoseResult:
    landmarks: tuple[Landmark, ...]  # 33 points MediaPipe


@dataclass(frozen=True)
class PostureMetrics:
    """Angles en degres. None = non mesurable (vue inadaptee ou landmarks invisibles)."""
    view: ViewType
    trunk_angle: Optional[float] = None
    head_forward_angle: Optional[float] = None
    shoulder_tilt: Optional[float] = None
    head_tilt: Optional[float] = None

    def as_dict(self) -> dict[str, Optional[float]]:
        return {
            "trunk_angle": self.trunk_angle,
            "head_forward_angle": self.head_forward_angle,
            "shoulder_tilt": self.shoulder_tilt,
            "head_tilt": self.head_tilt,
        }


@dataclass(frozen=True)
class PostureAssessment:
    label: PostureLabel
    metrics: PostureMetrics
    levels: dict[str, int] = field(default_factory=dict)  # 0 ok, 1 attention, 2 mauvaise

    @property
    def issues(self) -> list[str]:
        return [name for name, lvl in self.levels.items() if lvl >= 1]


class SittingState(str, Enum):
    SITTING = "sitting"
    STANDING = "standing"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class ActivitySnapshot:
    posture_state: SittingState
    motion: Optional[float]            # etendue du mouvement / hauteur bbox (None = pas assez de donnees)
    is_idle: bool                      # faible mouvement depuis >= idle_min_seconds
    low_motion_seconds: float          # duree courante de faible mouvement
    continuous_sitting_seconds: float  # temps assis continu (remis a zero par une pause)


@dataclass(frozen=True)
class ScoreResult:
    total: Optional[float]                       # 0-100, None si pas de donnees posturales
    components: dict[str, Optional[float]]       # posture_quality, bad_duration, sedentary, movement


@dataclass(frozen=True)
class Recommendation:
    rule_id: str
    category: str      # posture | break | activity | score
    severity: str      # info | warning | critical
    title: str
    message: str


@dataclass(frozen=True)
class Alert:
    id: int
    t: float
    track_id: int
    rule_id: str
    category: str
    severity: str
    title: str
    message: str


@dataclass
class Frame:
    image: np.ndarray
    index: int
    timestamp: float  # secondes depuis le debut de la source
