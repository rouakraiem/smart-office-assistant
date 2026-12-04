"""Chemins et chargement de la configuration applicative."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml

from smart_office.common.config import AppConfig, PROJECT_ROOT, load_config


@dataclass
class Settings:
    data_dir: Path = field(default_factory=lambda: Path(
        os.environ.get("SMART_OFFICE_DATA", PROJECT_ROOT / "data")))
    config_override: Optional[str] = field(default_factory=lambda: os.environ.get("SMART_OFFICE_CONFIG"))

    def __post_init__(self) -> None:
        self.data_dir = Path(self.data_dir)
        for d in (self.data_dir, self.upload_dir, self.recordings_dir):
            d.mkdir(parents=True, exist_ok=True)

    @property
    def db_path(self) -> Path:
        return self.data_dir / "smart_office.db"

    @property
    def upload_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def recordings_dir(self) -> Path:
        return self.data_dir / "recordings"

    @property
    def user_config_path(self) -> Path:
        return self.data_dir / "user_config.yaml"

    def load_app_config(self) -> AppConfig:
        """Priorite : reglages sauvegardes depuis l'interface > SMART_OFFICE_CONFIG > defaut."""
        if self.user_config_path.exists():
            return load_config(self.user_config_path)
        return load_config(self.config_override)

    def save_user_config(self, cfg: AppConfig) -> None:
        self.user_config_path.write_text(
            yaml.safe_dump(cfg.model_dump(mode="json"), sort_keys=False, allow_unicode=True),
            encoding="utf-8")

    def reset_user_config(self) -> None:
        self.user_config_path.unlink(missing_ok=True)
