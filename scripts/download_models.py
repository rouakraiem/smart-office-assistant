"""Telecharge les modeles preentraines dans models/."""
from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

MODELS_DIR = Path(__file__).resolve().parents[1] / "models"

MODELS = {
    "yolov8n.pt": "https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8n.pt",
    "pose_landmarker_lite.task": (
        "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
        "pose_landmarker_lite/float16/latest/pose_landmarker_lite.task"
    ),
}


def main() -> int:
    MODELS_DIR.mkdir(exist_ok=True)
    failed = 0
    for name, url in MODELS.items():
        dest = MODELS_DIR / name
        if dest.exists() and dest.stat().st_size > 0:
            print(f"[ok]   {name} deja present")
            continue
        print(f"[...]  telechargement de {name}")
        try:
            urllib.request.urlretrieve(url, dest)
            print(f"[ok]   {name} ({dest.stat().st_size / 1e6:.1f} Mo)")
        except Exception as exc:  # reseau, proxy, URL changee...
            dest.unlink(missing_ok=True)
            failed += 1
            print(f"[ERR]  {name} : {exc}\n       Telechargez-le manuellement : {url}\n"
                  f"       et placez-le dans {MODELS_DIR}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
