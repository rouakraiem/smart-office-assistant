# Architecture

```
VideoSource ─► YoloPersonDetector ─► ByteTrackTracker ─► TrackStore
 (webcam/fichier)   (classe person)      (ID stables)
                                            │ par personne
                                            ▼
                         MediaPipePoseEstimator (crop de la bbox, toutes les N frames)
                                            ▼
                    compute_metrics (angles, vue face/profil)
                                            ▼
              TemporalPostureAnalyzer (EMA + anti-rebond) ─► PostureAssessment
                                            ▼
   ┌──────────────────────── SessionAnalyzer (couche intelligence) ─────────────────────────┐
   │ ActivityTracker ─► ErgonomicScorer ─► RecommendationEngine ─► AlertManager              │
   └───────────────────────────────────────┬────────────────────────────────────────────────┘
                                           ▼
 AnalysisManager (thread) ─► annotate() ─► JPEG ─► /api/stream (MJPEG)
                         ─► snapshot    ─► /api/analysis/status (polling 800 ms)
                         ─► finalize()  ─► SQLite (sessions, persons, samples, events, alerts)
                                           ▼
                        React : Live, Dashboard, Activity, Recommandations, Historique, PDF
```

## Packages

| Package | Rôle |
|---|---|
| `common` | types partagés, configuration Pydantic, exceptions |
| `video_processing` | lecture webcam/fichier (timestamps déterministes), annotation |
| `person_detection` | YOLO restreint à la classe `person` |
| `person_tracking` | ByteTrack + trajectoires |
| `pose_estimation` | MediaPipe PoseLandmarker appliqué au crop de chaque track |
| `posture_analysis` | angles, vue, classification, lissage |
| `activity_monitoring` | mouvement (étendue sur fenêtre glissante), assis/debout, faible mouvement, pauses |
| `ergonomic_scoring` | score /100 par composantes |
| `recommendation_engine` | règles + catalogue français (`catalog_fr.yaml`) |
| `alert_management` | délai anti-répétition, historique |
| `pipeline` | `VisionPipeline` (CV) et `SessionAnalyzer` (intelligence, agrégats de session) |
| `backend_api` | API REST, flux MJPEG, SQLite, PDF |
| `frontend` | interface React |

## Score ergonomique /100

`score = Σ wᵢ·sᵢ / Σ wᵢ` (poids renormalisés si une composante est indisponible) :

| Composante | Poids | Calcul |
|---|---|---|
| Qualité posturale | 0,40 | part du temps en posture correcte sur la fenêtre glissante (Attention × 0,5, Mauvaise × 0) |
| Durée des écarts | 0,25 | pénalité linéaire selon la mauvaise posture *continue* (tolérance 10 s → 0 à 300 s) |
| Sédentarité | 0,20 | pénalité linéaire selon le temps assis continu (30 min → 0 à 90 min) |
| Mouvement | 0,15 | pénalité linéaire selon la durée de faible mouvement (120 s → 0 à 600 s) |

Sans donnée posturale, **le score vaut `None`** : aucune valeur n'est inventée.

## Choix de conception

- **Pose par crop** : MediaPipe n'attribue pas d'identifiants stables ; la pose est exécutée sur la bbox de chaque track.
- **Pose toutes les N frames**, décalée par ID, pour tenir le temps réel sur CPU.
- **Métriques dépendantes de la vue** : épaules/inclinaison de tête en vue de face, projection de la tête en profil.
  Une métrique non fiable vaut `None`.
- **Anti-rebond** : un changement d'état doit persister `min_state_seconds` (EMA + persistance temporelle).
- **Mouvement** : étendue de trajectoires sur une fenêtre de 2 s divisée par la hauteur du corps — robuste au bruit
  des landmarks, indépendante du FPS et de la distance à la caméra.
- **Timestamps de la vidéo** (`index / fps`) et non horloge murale : les durées ne dépendent pas de la vitesse de traitement.
  L'écart entre deux frames est plafonné (`max_gap_seconds`).
- **Flux** : MJPEG pour la vidéo annotée et *polling* JSON pour les métriques (plus simple et robuste qu'un WebSocket).
- **Stockage** : SQLite (`sqlite3`), requêtes isolées dans `Repository`.
- **Une analyse à la fois**, dans un thread ; la session est toujours sauvegardée (`finally`), même en cas d'erreur.
