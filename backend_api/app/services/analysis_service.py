"""Gestionnaire d'analyse : une analyse a la fois, executee dans un thread dedie."""
from __future__ import annotations

import re
import threading
import time
import uuid
from pathlib import Path
from typing import Callable, Iterator, Optional

import cv2

from smart_office.common.config import AppConfig
from smart_office.common.errors import SmartOfficeError, VideoSourceError
from smart_office.pipeline.analysis import SessionAnalyzer
from smart_office.pipeline.orchestrator import VisionPipeline
from smart_office.video_processing.annotator import annotate
from smart_office.video_processing.sources import VideoSource

from ..db import Repository
from ..settings import Settings

ALLOWED_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}
VIDEO_ID_RE = re.compile(r"^[a-f0-9]{32}\.(mp4|avi|mov|mkv|webm)$")
JPEG_PARAMS = [int(cv2.IMWRITE_JPEG_QUALITY), 65]


class AnalysisBusyError(SmartOfficeError):
    """Une analyse est deja en cours."""


def default_pipeline_factory(cfg: AppConfig, fps: float) -> VisionPipeline:
    return VisionPipeline(cfg, fps)


class AnalysisManager:
    def __init__(self, repo: Repository, settings: Settings,
                 pipeline_factory: Callable[[AppConfig, float], VisionPipeline] = default_pipeline_factory,
                 source_factory: Callable[..., VideoSource] = VideoSource) -> None:
        self._repo = repo
        self._settings = settings
        self._pipeline_factory = pipeline_factory
        self._source_factory = source_factory
        self._lock = threading.Lock()
        self._cond = threading.Condition()
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._state = "idle"          # idle | running | finished | error
        self._reset_live()

    def _reset_live(self) -> None:
        self._session_id: Optional[int] = None
        self._source_name = ""
        self._error: Optional[str] = None
        self._elapsed = 0.0
        self._fps = 0.0
        self._progress: Optional[float] = None
        self._persons: list[dict] = []
        self._alerts: list[dict] = []
        self._jpeg: Optional[bytes] = None
        self._frame_id = 0

    # ---------- fichiers importes ----------
    def save_upload(self, filename: str, stream) -> dict:
        ext = Path(filename or "").suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise VideoSourceError(f"Format non supporte ({ext or 'inconnu'}). "
                                   f"Formats acceptes : {', '.join(sorted(ALLOWED_EXTENSIONS))}")
        video_id = f"{uuid.uuid4().hex}{ext}"
        dest = self._settings.upload_dir / video_id
        with open(dest, "wb") as out:
            while chunk := stream.read(1024 * 1024):
                out.write(chunk)
        try:  # valide que le fichier est lisible avant de l'accepter
            with self._source_factory(str(dest)) as src:
                info = {"fps": round(src.fps, 1), "frames": src.frame_count,
                        "width": src.size[0], "height": src.size[1]}
        except VideoSourceError:
            dest.unlink(missing_ok=True)
            raise
        return {"video_id": video_id, "filename": filename, **info}

    def _upload_path(self, video_id: str) -> Path:
        if not VIDEO_ID_RE.match(video_id or ""):
            raise VideoSourceError("Identifiant de video invalide.")
        path = self._settings.upload_dir / video_id
        if not path.is_file():
            raise VideoSourceError("Video introuvable : importez-la a nouveau.")
        return path

    # ---------- controle ----------
    def start(self, source_type: str, webcam_index: int = 0, video_id: Optional[str] = None,
              consent_recording: bool = False, video_name: Optional[str] = None) -> int:
        with self._lock:
            if self._state == "running":
                raise AnalysisBusyError("Une analyse est deja en cours : arretez-la d'abord.")
            cfg = self._settings.load_app_config()
            upload: Optional[Path] = None
            if source_type == "webcam":
                src = self._source_factory(webcam_index, cfg.video.max_width, cfg.video.webcam_fallback_fps)
                name = f"Webcam {webcam_index}"
            elif source_type == "video":
                upload = self._upload_path(video_id or "")
                src = self._source_factory(str(upload), cfg.video.max_width, cfg.video.webcam_fallback_fps)
                name = video_name or upload.name
            else:
                raise VideoSourceError("Source inconnue (attendu : 'webcam' ou 'video').")
            src.open()
            try:
                pipeline = self._pipeline_factory(cfg, src.fps)
            except Exception:
                src.close()
                raise

            writer = None
            recording_path: Optional[str] = None
            session_id = self._repo.create_session(source_type, name, consent_recording)
            if consent_recording:  # enregistrement uniquement avec consentement explicite
                path = self._settings.recordings_dir / f"session_{session_id}.mp4"
                writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), src.fps, src.size)
                recording_path = str(path)

            self._stop.clear()
            self._reset_live()
            self._session_id, self._source_name, self._state = session_id, name, "running"
            self._thread = threading.Thread(
                target=self._run, daemon=True,
                args=(src, pipeline, cfg, writer, recording_path, upload, source_type == "video"))
            self._thread.start()
            return session_id

    def stop(self, timeout: float = 20.0) -> Optional[int]:
        thread = self._thread
        if self._state != "running" or thread is None:
            return self._session_id
        self._stop.set()
        thread.join(timeout)
        return self._session_id

    # ---------- thread de traitement ----------
    def _run(self, src: VideoSource, pipeline: VisionPipeline, cfg: AppConfig, writer,
             recording_path: Optional[str], upload: Optional[Path], paced: bool) -> None:
        analyzer = SessionAnalyzer(cfg)
        session_id = self._session_id
        status, error = "completed", None
        wall0 = time.monotonic()
        try:
            for frame in src:
                if self._stop.is_set():
                    status = "stopped"
                    break
                t0 = time.perf_counter()
                result = pipeline.process(frame)
                live = analyzer.update(result)
                scores = {p.track_id: p.score for p in live.persons}
                vis = annotate(frame.image, result, pipeline.track_store, cfg.pose.min_visibility, scores)
                if writer is not None:
                    writer.write(vis)
                ok, buf = cv2.imencode(".jpg", vis, JPEG_PARAMS)
                if ok:
                    self._publish(frame.timestamp, buf.tobytes(), live, src, t0)
                if paced:  # fichier : cadence temps reel pour pouvoir suivre l'analyse
                    delay = frame.timestamp - (time.monotonic() - wall0)
                    if delay > 0:
                        self._stop.wait(min(delay, 0.5))
        except Exception as exc:  # erreur pendant le traitement : la session est quand meme sauvegardee
            status, error = "error", str(exc)
        finally:
            try:
                pipeline.close()
            finally:
                src.close()
                if writer is not None:
                    writer.release()
            summary = analyzer.finalize().to_dict()
            try:
                self._repo.finalize_session(session_id, summary, status, error, recording_path)
            finally:
                # confidentialite : une video importee n'est conservee qu'avec consentement
                if upload is not None and not recording_path:
                    upload.unlink(missing_ok=True)
                with self._cond:
                    self._state = "error" if status == "error" else "finished"
                    self._error = error
                    self._persons = []
                    self._cond.notify_all()

    def _publish(self, timestamp: float, jpeg, live, src: VideoSource, t0: float) -> None:
        dt = max(time.perf_counter() - t0, 1e-6)
        with self._cond:
            self._jpeg = jpeg
            self._frame_id += 1
            self._elapsed = timestamp
            self._fps = 1.0 / dt if self._fps == 0 else 0.9 * self._fps + 0.1 * (1.0 / dt)
            if src.frame_count:
                self._progress = min(1.0, (self._frame_id) / src.frame_count)
            self._persons = [p.__dict__ for p in live.persons]
            for a in live.new_alerts:
                self._alerts.append(a.__dict__)
            self._alerts = self._alerts[-30:]
            self._cond.notify_all()

    # ---------- lecture de l'etat ----------
    def status(self) -> dict:
        with self._cond:
            return {
                "state": self._state, "session_id": self._session_id, "source": self._source_name,
                "elapsed_s": round(self._elapsed, 1), "fps": round(self._fps, 1),
                "progress": self._progress, "error": self._error,
                "persons": list(self._persons), "alerts": list(self._alerts),
            }

    def stream(self) -> Iterator[bytes]:
        """Flux MJPEG (multipart/x-mixed-replace)."""
        last = 0
        while True:
            with self._cond:
                self._cond.wait_for(lambda: self._frame_id != last or self._state != "running", timeout=1.0)
                if self._frame_id != last and self._jpeg is not None:
                    jpeg, last = self._jpeg, self._frame_id
                elif self._state != "running":
                    return
                else:
                    continue
            yield (b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: "
                   + str(len(jpeg)).encode() + b"\r\n\r\n" + jpeg + b"\r\n")

    @property
    def is_running(self) -> bool:
        return self._state == "running"
