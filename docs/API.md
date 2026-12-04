# API REST

Base : `http://127.0.0.1:8000`. Les erreurs renvoient `{"detail": "message"}` (400 source invalide, 409 analyse déjà
en cours, 503 modèle/dépendance manquant, 404 introuvable, 422 configuration invalide).

| Méthode | Route | Rôle |
|---|---|---|
| GET | `/api/health` | Paquets et modèles disponibles (`ok`, `issues`) |
| POST | `/api/videos/upload` | Importe une vidéo (multipart `file`) et la valide |
| POST | `/api/analysis/start` | `{source: "webcam"\|"video", webcam_index, video_id, consent_recording}` |
| POST | `/api/analysis/stop` | Arrête l'analyse et sauvegarde la session |
| GET | `/api/analysis/status` | État, FPS, personnes (posture, score, activité) et alertes récentes |
| GET | `/api/stream` | Flux MJPEG de la vidéo annotée (404 si aucune analyse) |
| GET | `/api/sessions` | Liste des sessions |
| GET | `/api/sessions/{id}` | Détail : personnes, timeline (1 Hz), événements, alertes |
| DELETE | `/api/sessions/{id}` | Supprime la session (et l'enregistrement éventuel) |
| GET | `/api/sessions/{id}/report.pdf` | Rapport PDF |
| GET | `/api/sessions/{id}/recording` | Vidéo annotée (uniquement avec consentement) |
| GET | `/api/stats/overview` | Chiffres et tendances du dashboard |
| GET | `/api/recommendations` | Agrégat par règle + historique |
| GET / PUT / DELETE | `/api/config` | Lire, enregistrer ou réinitialiser les seuils (`data/user_config.yaml`) |

Documentation interactive générée par FastAPI : `/docs`.
