"""Chargement et validation de la configuration (YAML -> Pydantic)."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import yaml
from pydantic import BaseModel, Field, ValidationError, model_validator

from .errors import ConfigError

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "default.yaml"


def resolve_path(path: str | Path) -> Path:
    p = Path(path)
    return p if p.is_absolute() else PROJECT_ROOT / p


class VideoConfig(BaseModel):
    max_width: int = Field(640, ge=160)
    webcam_fallback_fps: float = Field(30.0, gt=0)


class DetectionConfig(BaseModel):
    model_path: str = "models/yolov8n.pt"
    confidence: float = Field(0.40, gt=0, le=1)
    imgsz: int = Field(480, ge=160)
    device: Optional[str] = None


class TrackingConfig(BaseModel):
    activation_threshold: float = Field(0.40, gt=0, le=1)
    lost_track_buffer: int = Field(30, ge=1)
    matching_threshold: float = Field(0.80, gt=0, le=1)
    minimum_consecutive_frames: int = Field(2, ge=1)
    trail_length: int = Field(40, ge=2)


class PoseConfig(BaseModel):
    model_path: str = "models/pose_landmarker_lite.task"
    every_n_frames: int = Field(3, ge=1)
    crop_margin: float = Field(0.15, ge=0, le=1)
    min_visibility: float = Field(0.50, ge=0, le=1)
    min_detection_confidence: float = Field(0.50, ge=0, le=1)
    min_presence_confidence: float = Field(0.50, ge=0, le=1)
    min_tracking_confidence: float = Field(0.50, ge=0, le=1)


class ViewConfig(BaseModel):
    front_ratio_min: float = 0.60
    profile_ratio_max: float = 0.35
    upper_body_front_ratio_min: float = 0.40
    upper_body_profile_ratio_max: float = 0.25

    @model_validator(mode="after")
    def _check(self) -> "ViewConfig":
        if self.profile_ratio_max >= self.front_ratio_min:
            raise ValueError("profile_ratio_max doit etre < front_ratio_min")
        if self.upper_body_profile_ratio_max >= self.upper_body_front_ratio_min:
            raise ValueError("upper_body_profile_ratio_max doit etre < upper_body_front_ratio_min")
        return self


class Threshold(BaseModel):
    ok: float = Field(gt=0)
    warning: float = Field(gt=0)

    @model_validator(mode="after")
    def _check(self) -> "Threshold":
        if self.warning <= self.ok:
            raise ValueError("warning doit etre > ok")
        return self


class PostureThresholds(BaseModel):
    trunk_angle: Threshold = Threshold(ok=10, warning=20)
    head_forward_angle: Threshold = Threshold(ok=20, warning=30)
    shoulder_tilt: Threshold = Threshold(ok=3, warning=6)
    head_tilt: Threshold = Threshold(ok=5, warning=10)


class SmoothingConfig(BaseModel):
    ema_alpha: float = Field(0.30, gt=0, le=1)
    metric_hold_seconds: float = Field(1.0, ge=0)
    min_state_seconds: float = Field(2.0, ge=0)


class ActivityConfig(BaseModel):
    motion_window_seconds: float = Field(2.0, gt=0)
    motion_threshold: float = Field(0.04, gt=0)      # etendue du mouvement / hauteur bbox
    idle_min_seconds: float = Field(120.0, gt=0)     # immobilite avant d'etre signalee
    sitting_thigh_ratio: float = Field(0.5, gt=0)    # (genou_y - hanche_y) / tronc
    sitting_bbox_aspect: float = Field(1.5, gt=0)    # repli : hauteur/largeur de la bbox
    break_min_seconds: float = Field(60.0, ge=0)     # duree hors position assise = pause
    state_min_seconds: float = Field(2.0, ge=0)      # anti-rebond assis/debout
    max_gap_seconds: float = Field(1.0, gt=0)        # plafond du dt entre deux frames


class ScoreWeights(BaseModel):
    posture_quality: float = Field(0.40, ge=0)
    bad_duration: float = Field(0.25, ge=0)
    sedentary: float = Field(0.20, ge=0)
    movement: float = Field(0.15, ge=0)

    @model_validator(mode="after")
    def _check(self) -> "ScoreWeights":
        if self.posture_quality + self.bad_duration + self.sedentary + self.movement <= 0:
            raise ValueError("la somme des poids doit etre > 0")
        return self


class ScoringConfig(BaseModel):
    window_seconds: float = Field(120.0, gt=0)
    weights: ScoreWeights = ScoreWeights()
    warning_weight: float = Field(0.5, ge=0, le=1)
    bad_grace_seconds: float = Field(10.0, ge=0)
    bad_max_seconds: float = Field(300.0, gt=0)
    sitting_soft_minutes: float = Field(30.0, ge=0)
    sitting_hard_minutes: float = Field(90.0, gt=0)
    idle_soft_seconds: float = Field(120.0, ge=0)
    idle_hard_seconds: float = Field(600.0, gt=0)

    @model_validator(mode="after")
    def _check(self) -> "ScoringConfig":
        if self.bad_max_seconds <= self.bad_grace_seconds:
            raise ValueError("bad_max_seconds doit etre > bad_grace_seconds")
        if self.sitting_hard_minutes <= self.sitting_soft_minutes:
            raise ValueError("sitting_hard_minutes doit etre > sitting_soft_minutes")
        if self.idle_hard_seconds <= self.idle_soft_seconds:
            raise ValueError("idle_hard_seconds doit etre > idle_soft_seconds")
        return self


class RecommendationConfig(BaseModel):
    issue_min_seconds: float = Field(60.0, ge=0)     # un probleme doit persister N secondes
    pause_after_minutes: float = Field(45.0, gt=0)
    low_score_threshold: float = Field(50.0, ge=0, le=100)
    low_score_min_seconds: float = Field(60.0, ge=0)


class AlertConfig(BaseModel):
    cooldown_seconds: float = Field(300.0, ge=0)
    break_cooldown_seconds: float = Field(900.0, ge=0)


class AppConfig(BaseModel):
    video: VideoConfig = VideoConfig()
    detection: DetectionConfig = DetectionConfig()
    tracking: TrackingConfig = TrackingConfig()
    pose: PoseConfig = PoseConfig()
    view: ViewConfig = ViewConfig()
    posture_thresholds: PostureThresholds = PostureThresholds()
    smoothing: SmoothingConfig = SmoothingConfig()
    activity: ActivityConfig = ActivityConfig()
    scoring: ScoringConfig = ScoringConfig()
    recommendations: RecommendationConfig = RecommendationConfig()
    alerts: AlertConfig = AlertConfig()


def load_config(path: str | Path | None = None) -> AppConfig:
    cfg_path = Path(path) if path else DEFAULT_CONFIG_PATH
    if not cfg_path.exists():
        raise ConfigError(f"Fichier de configuration introuvable : {cfg_path}")
    try:
        data = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
        return AppConfig.model_validate(data)
    except (yaml.YAMLError, ValidationError) as exc:
        raise ConfigError(f"Configuration invalide ({cfg_path}) :\n{exc}") from exc
