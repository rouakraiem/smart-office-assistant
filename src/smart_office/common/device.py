"""Selection du peripherique de calcul (CPU / CUDA / MPS).

L'inference YOLO peut tourner sur GPU. Ce module choisit le meilleur
peripherique disponible et expose un resume pour l'interface (voir /api/health).
Les imports de `torch` sont differees : importer ce module reste leger.
"""
from __future__ import annotations

from typing import Optional


def resolve_device(requested: Optional[str]) -> str:
    """Retourne le peripherique a utiliser pour l'inference.

    - `requested` explicite ("cpu", "cuda:0", "mps") : utilise tel quel.
    - `None` : selection automatique -> CUDA, sinon MPS (Apple), sinon CPU.
    """
    if requested:
        return requested
    try:
        import torch
    except Exception:
        return "cpu"
    try:
        if torch.cuda.is_available():
            return "cuda:0"
        mps = getattr(torch.backends, "mps", None)
        if mps is not None and mps.is_available():
            return "mps"
    except Exception:
        pass
    return "cpu"


def is_cuda(device: str) -> bool:
    """Vrai si le peripherique est un GPU CUDA (autorise le FP16)."""
    return device.startswith("cuda")


def device_info() -> dict:
    """Resume de l'etat GPU/torch pour l'endpoint /api/health. Ne leve jamais."""
    info = {"selected": "cpu", "torch": None, "cuda_available": False,
            "cuda_version": None, "gpus": []}
    try:
        import torch
    except Exception:
        return info
    info["torch"] = torch.__version__
    info["cuda_version"] = getattr(torch.version, "cuda", None)
    try:
        if torch.cuda.is_available():
            info["cuda_available"] = True
            info["selected"] = "cuda:0"
            info["gpus"] = [torch.cuda.get_device_name(i)
                            for i in range(torch.cuda.device_count())]
    except Exception:
        pass
    return info
