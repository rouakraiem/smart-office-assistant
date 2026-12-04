"""Application FastAPI : API REST + flux video MJPEG (+ frontend compile si present)."""
from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from smart_office.common.config import AppConfig, PROJECT_ROOT, resolve_path
from smart_office.common.device import device_info
from smart_office.common.errors import (
    ConfigError, ModelNotFoundError, SmartOfficeError, VideoSourceError, WebcamUnavailableError,
)

from .db import Repository
from .schemas import StartRequest
from .services.analysis_service import AnalysisBusyError, AnalysisManager
from .services.report_service import build_report_pdf
from .settings import Settings

FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"


class SPAStaticFiles(StaticFiles):
    """Sert le frontend compile ; toute route inconnue renvoie index.html (routage cote client)."""

    async def get_response(self, path: str, scope):
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code == 404 and not path.startswith("api/"):
                return await super().get_response("index.html", scope)
            raise


def create_app(settings: Optional[Settings] = None, manager: Optional[AnalysisManager] = None) -> FastAPI:
    settings = settings or Settings()
    repo = Repository(settings.db_path)
    repo.mark_interrupted_sessions()
    manager = manager or AnalysisManager(repo, settings)

    app = FastAPI(title="Smart Office Assistant API", version="1.0.0")
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                       allow_methods=["*"], allow_headers=["*"])
    app.state.repo, app.state.manager, app.state.settings = repo, manager, settings

    @app.exception_handler(SmartOfficeError)
    async def smart_office_error(_: Request, exc: SmartOfficeError) -> JSONResponse:
        if isinstance(exc, AnalysisBusyError):
            code = 409
        elif isinstance(exc, ModelNotFoundError):
            code = 503
        elif isinstance(exc, (WebcamUnavailableError, VideoSourceError)):
            code = 400
        elif isinstance(exc, ConfigError):
            code = 500
        else:
            code = 400
        return JSONResponse(status_code=code, content={"detail": str(exc)})

    # ---------- sante ----------
    @app.get("/api/health")
    def health() -> dict:
        issues = []
        for pkg, label in (("cv2", "opencv-python"), ("ultralytics", "ultralytics"),
                           ("mediapipe", "mediapipe"), ("supervision", "supervision")):
            if importlib.util.find_spec(pkg) is None:
                issues.append(f"Paquet manquant : {label} (pip install -r requirements.txt)")
        cfg = settings.load_app_config()
        for path in (cfg.detection.model_path, cfg.pose.model_path):
            if not resolve_path(path).is_file():
                issues.append(f"Modèle manquant : {path} (python scripts/download_models.py)")
        return {"ok": not issues, "issues": issues, "device": device_info()}

    # ---------- analyse ----------
    @app.post("/api/videos/upload")
    def upload_video(file: UploadFile = File(...)) -> dict:
        return manager.save_upload(file.filename or "", file.file)

    @app.post("/api/analysis/start")
    def start_analysis(req: StartRequest) -> dict:
        session_id = manager.start(req.source, req.webcam_index, req.video_id,
                                   req.consent_recording, req.video_name)
        return {"session_id": session_id}

    @app.post("/api/analysis/stop")
    def stop_analysis() -> dict:
        return {"session_id": manager.stop()}

    @app.get("/api/analysis/status")
    def analysis_status() -> dict:
        return manager.status()

    @app.get("/api/stream")
    def stream() -> StreamingResponse:
        if not manager.is_running:
            raise HTTPException(404, "Aucune analyse en cours.")
        return StreamingResponse(manager.stream(),
                                 media_type="multipart/x-mixed-replace; boundary=frame",
                                 headers={"Cache-Control": "no-store"})

    # ---------- sessions ----------
    @app.get("/api/sessions")
    def list_sessions() -> list[dict]:
        return repo.list_sessions()

    @app.get("/api/sessions/{session_id}")
    def get_session(session_id: int) -> dict:
        detail = repo.get_session(session_id)
        if detail is None:
            raise HTTPException(404, "Session introuvable.")
        return detail

    @app.delete("/api/sessions/{session_id}")
    def delete_session(session_id: int) -> dict:
        if manager.is_running and manager.status()["session_id"] == session_id:
            raise HTTPException(409, "Arrêtez l'analyse avant de supprimer cette session.")
        recording = repo.delete_session(session_id)
        if recording is None:
            raise HTTPException(404, "Session introuvable.")
        if recording:
            Path(recording).unlink(missing_ok=True)
        return {"deleted": session_id}

    @app.get("/api/sessions/{session_id}/report.pdf")
    def report(session_id: int) -> Response:
        detail = repo.get_session(session_id)
        if detail is None:
            raise HTTPException(404, "Session introuvable.")
        pdf = build_report_pdf(detail)
        return Response(pdf, media_type="application/pdf", headers={
            "Content-Disposition": f'attachment; filename="rapport_session_{session_id}.pdf"'})

    @app.get("/api/sessions/{session_id}/recording")
    def recording(session_id: int) -> FileResponse:
        path = repo.recording_path(session_id)
        if not path or not Path(path).is_file():
            raise HTTPException(404, "Aucun enregistrement (le consentement n'a pas été donné).")
        return FileResponse(path, media_type="video/mp4")

    # ---------- statistiques / recommandations ----------
    @app.get("/api/stats/overview")
    def overview() -> dict:
        return repo.overview()

    @app.get("/api/recommendations")
    def recommendations() -> dict:
        return repo.recommendations_overview()

    # ---------- configuration des seuils ----------
    @app.get("/api/config")
    def get_config() -> dict:
        return {"config": settings.load_app_config().model_dump(mode="json"),
                "customized": settings.user_config_path.exists()}

    @app.put("/api/config")
    def put_config(payload: dict) -> dict:
        try:
            cfg = AppConfig.model_validate(payload)
        except ValidationError as exc:
            raise HTTPException(422, exc.errors(include_url=False, include_context=False)) from exc
        settings.save_user_config(cfg)
        return {"config": cfg.model_dump(mode="json"), "customized": True}

    @app.delete("/api/config")
    def reset_config() -> dict:
        settings.reset_user_config()
        return {"config": settings.load_app_config().model_dump(mode="json"), "customized": False}

    if FRONTEND_DIST.is_dir():  # mode "production" : un seul serveur
        app.mount("/", SPAStaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
    return app

