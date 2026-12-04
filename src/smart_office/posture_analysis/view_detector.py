"""Detection heuristique de l'orientation du corps par rapport a la camera."""
from __future__ import annotations

from typing import Optional

from ..common.config import ViewConfig
from ..common.types import ViewType


def detect_view(shoulder_width: Optional[float], torso_length: Optional[float],
                bbox_height: float, cfg: ViewConfig) -> ViewType:
    """Classe la vue en face / profil / ambigue.

    Utilise le rapport largeur d'epaules / longueur du tronc quand les hanches sont
    visibles ; sinon (personne assise derriere un bureau) le rapport largeur
    d'epaules / hauteur de la bbox avec des seuils dedies.
    """
    if not shoulder_width or shoulder_width <= 0:
        return ViewType.AMBIGUOUS
    if torso_length and torso_length > 0:
        ratio = shoulder_width / torso_length
        front_min, profile_max = cfg.front_ratio_min, cfg.profile_ratio_max
    elif bbox_height > 0:
        ratio = shoulder_width / bbox_height
        front_min, profile_max = cfg.upper_body_front_ratio_min, cfg.upper_body_profile_ratio_max
    else:
        return ViewType.AMBIGUOUS
    if ratio >= front_min:
        return ViewType.FRONT
    if ratio <= profile_max:
        return ViewType.PROFILE
    return ViewType.AMBIGUOUS
