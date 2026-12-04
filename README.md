# 🖥️ Smart Office Assistant

**Surveillance intelligente de la posture et de l'activité en environnement de bureau.**
Détection multi-personnes (YOLOv8) · suivi d'identifiants (ByteTrack) · estimation de pose (MediaPipe) ·
score ergonomique · recommandations · alertes temps réel · dashboard React · rapports PDF.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5.6-3178C6?logo=typescript&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-5.4-646CFF?logo=vite&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-4.9%2B-5C3EE8?logo=opencv&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Pose-00897B?logo=google&logoColor=white)
![YOLOv8](https://img.shields.io/badge/YOLOv8-Ultralytics-111F68)
![SQLite](https://img.shields.io/badge/SQLite-sqlite3-003B57?logo=sqlite&logoColor=white)
![Tests](https://img.shields.io/badge/tests-73%20pass%C3%A9s-brightgreen?logo=pytest&logoColor=white)

> [!WARNING]
> **Avertissement médical.** L'application fournit des *indicateurs ergonomiques* estimés à partir d'une
> caméra 2D. Elle **ne constitue en aucun cas un dispositif ou un diagnostic médical**. Les seuils sont
> indicatifs et doivent être calibrés sur vos propres vidéos.

---

## Sommaire

- [Présentation](#présentation)
- [Fonctionnalités](#fonctionnalités)
- [Points forts techniques](#points-forts-techniques)
- [Aperçu](#aperçu)
- [Architecture](#architecture)
- [Technologies utilisées](#technologies-utilisées)
- [Installation](#installation)
- [Lancer l'application](#lancer-lapplication)
- [Utilisation](#utilisation)
- [Score ergonomique /100](#score-ergonomique-100)
- [API REST](#api-rest)
- [Configuration et seuils](#configuration-et-seuils)
- [Tests](#tests)
- [Confidentialité](#confidentialité)
- [Limites connues](#limites-connues)
- [Documentation](#documentation)
- [Structure du projet](#structure-du-projet)
- [Pistes d'amélioration](#pistes-damélioration)
- [Licence et auteur](#licence-et-auteur)

---

## Présentation

Smart Office Assistant analyse un flux vidéo (webcam ou fichier importé) pour évaluer la posture et
l'activité des personnes présentes au poste de travail. Le pipeline de vision associe **détection**,
**suivi** et **estimation de pose** afin de produire, en temps réel, une classification posturale, un
**score ergonomique sur 100**, des recommandations en français et des alertes configurables — le tout
exposé via une API REST et une interface web.

> [!NOTE]
> Le projet est structuré autour d'un **cœur métier indépendant du framework web** (`src/smart_office/`),
> d'une API FastAPI et d'un frontend React, dans une logique de séparation des responsabilités et de
> testabilité.

---

## Fonctionnalités

| Module | Contenu |
|---|---|
| 🎯 **Posture** | Angles du tronc, du cou/de la tête et des épaules ; détection de la vue (face/profil) ; classification *Correcte / Attention / Mauvaise* ; lissage temporel |
| 🚶 **Suivi et activité** | Identifiants stables par personne ; assis/debout ; amplitude de mouvement ; faible mouvement prolongé (présenté comme *indicateur à surveiller*, jamais comme fatigue) ; pauses |
| 🧠 **Assistant ergonomique** | Score /100 calculé sur 4 composantes pondérées ; recommandations en français ; rappels de pause ; alertes avec délai anti-répétition |
| 🖥️ **Interface** | Dashboard, Live Monitoring, Activity Analysis, Recommandations, Historique + détail de session, Réglages des seuils, À propos, thème clair/sombre |
| 📄 **Rapports** | Export PDF par session (personnes, timeline, événements, alertes) |
| 🔒 **Confidentialité** | Aucune vidéo conservée par défaut ; enregistrement uniquement sur consentement explicite |

---

## Points forts techniques

- 🧩 **Cœur métier découplé** — `src/smart_office/` ne dépend pas de FastAPI : le pipeline CV est testable
  et réutilisable (CLI, API) sans le serveur web.
- ⚡ **Temps réel sur CPU** — pose recalculée toutes les *N* frames, **décalage par ID** pour éviter que
  toutes les poses tombent sur la même frame ; inférence YOLO à `imgsz=480`.
- 🎚️ **Robustesse temporelle** — lissage exponentiel (EMA) + **anti-rebond** (`min_state_seconds`) : un
  changement d'état doit persister avant d'être accepté.
- ⏱️ **Durées déterministes** — les mesures reposent sur les timestamps des frames (`index / fps`), jamais
  sur l'horloge murale ; l'écart entre deux frames est plafonné (`max_gap_seconds`).
- 🧮 **Score honnête** — aucune valeur inventée : sans donnée posturale, le score vaut `None` et les poids
  sont renormalisés quand une composante est indisponible.
- 🖼️ **Diffusion efficace** — vidéo annotée en **MJPEG** (`multipart/x-mixed-replace`) + *polling* JSON pour
  les métriques, plus simple et robuste qu'un WebSocket.
- 🗄️ **Persistance isolée** — toute la couche SQL est confinée dans `Repository` (classe unique) : migrer
  vers PostgreSQL revient à réécrire cette seule classe.
- 🛟 **Fiabilité** — une seule analyse à la fois dans un thread ; la session est **toujours** sauvegardée
  (`finally`), même en cas d'erreur ; les sessions interrompues sont marquées au redémarrage.
- 🧪 **73 tests** couvrant angles, métriques, classification, lissage, tracking, activité, score,
  recommandations, alertes, base SQLite, API et PDF.

---

## Aperçu

<!-- Déposez vos captures dans docs/screenshots/ puis décommentez le bloc ci-dessous :
<p align="center">
  <img src="docs/screenshots/live-monitoring.png" width="49%" alt="Live Monitoring" />
  <img src="docs/screenshots/dashboard.png" width="49%" alt="Dashboard" />
  <br/>
  <img src="docs/screenshots/activity.png" width="49%" alt="Activity Analysis" />
  <img src="docs/screenshots/session-detail.png" width="49%" alt="Détail de session" />
</p>
-->

Les captures d'écran de l'interface peuvent être placées dans `docs/screenshots/` puis référencées ici.

---

## Architecture

### Vue d'ensemble

```mermaid
flowchart TD
    A["🎥 VideoSource<br/>webcam / fichier"] --> B["🧠 YoloPersonDetector<br/>classe person"]
    B --> C["🎯 ByteTrackTracker + TrackStore<br/>identifiants stables"]
    C -->|"crop bbox, par personne"| D["🧍 MediaPipePoseEstimator<br/>toutes les N frames"]
    D --> E["📐 compute_metrics<br/>angles + vue face/profil"]
    E --> F["🎚️ TemporalPostureAnalyzer<br/>EMA + anti-rebond"]
    F --> G["🧩 SessionAnalyzer<br/>ActivityTracker → ErgonomicScorer<br/>→ RecommendationEngine → AlertManager"]
    G --> H["🖍️ annotate → JPEG → /api/stream (MJPEG)"]
    G --> I["📊 /api/analysis/status (polling 800 ms)"]
    G --> J["💾 finalize → SQLite"]
    J --> K["⚛️ Interface React + rapport PDF"]
```

### Pipeline, étape par étape

1. **Acquisition** — `VideoSource` lit la webcam ou un fichier et produit des frames horodatées
   (`index / fps`), redimensionnées à `video.max_width`.
2. **Détection** — `YoloPersonDetector` applique YOLOv8 restreint à la classe `person`.
3. **Suivi** — `ByteTrackTracker` attribue des identifiants stables ; `TrackStore` conserve les trajectoires.
4. **Pose** — `MediaPipePoseEstimator` est exécuté sur le **crop de la bbox** de chaque track (MediaPipe
   n'attribue pas d'identifiants stables), toutes les *N* frames, décalé par ID.
5. **Métriques** — `compute_metrics` calcule les angles et détecte la vue ; une métrique non fiable vaut `None`.
6. **Analyse temporelle** — `TemporalPostureAnalyzer` lisse (EMA) et applique l'anti-rebond → `PostureAssessment`.
7. **Intelligence** — `SessionAnalyzer` enchaîne `ActivityTracker` → `ErgonomicScorer` →
   `RecommendationEngine` → `AlertManager`, et accumule les statistiques de session.
8. **Restitution** — annotation des frames, flux MJPEG, état live par *polling*, puis persistance SQLite et PDF.

### Packages

| Package | Icône | Rôle |
|---|---|---|
| `common` | 🧱 | Types partagés, configuration Pydantic, exceptions |
| `video_processing` | 🎥 | Lecture webcam/fichier (timestamps déterministes), annotation |
| `person_detection` | 🧠 | YOLO restreint à la classe `person` |
| `person_tracking` | 🎯 | ByteTrack + trajectoires |
| `pose_estimation` | 🧍 | MediaPipe PoseLandmarker appliqué au crop de chaque track |
| `posture_analysis` | 📐 | Angles, vue, classification, lissage |
| `activity_monitoring` | 🚶 | Mouvement (étendue sur fenêtre glissante), assis/debout, faible mouvement, pauses |
| `ergonomic_scoring` | 🧮 | Score /100 par composantes |
| `recommendation_engine` | 💬 | Règles + catalogue français (`catalog_fr.yaml`) |
| `alert_management` | 🔔 | Délai anti-répétition, historique |
| `pipeline` | 🔗 | `VisionPipeline` (CV) et `SessionAnalyzer` (intelligence, agrégats de session) |
| `backend_api` | 🌐 | API REST, flux MJPEG, SQLite, PDF |
| `frontend` | ⚛️ | Interface React |

### Modèle de données (SQLite)

| Table | Contenu |
|---|---|
| `sessions` | Métadonnées et agrégats d'une session (source, statut, durée, score moyen, temps assis/debout, alertes…) |
| `persons` | Agrégats par personne suivie (score moyen, répartition des labels, assise max continue…) |
| `samples` | Timeline persistée, échantillonnée à **1 Hz** (label, score, mouvement, état) |
| `events` | Changements d'état (posture / activité) horodatés |
| `alerts` | Alertes émises (règle, catégorie, sévérité, message) |

<details>
<summary><strong>Cycle de vie d'une analyse</strong> (cliquez pour déplier)</summary>

```
POST /api/analysis/start
  └─ AnalysisManager.start()   (une seule analyse à la fois)
       ├─ crée la session en base (statut "running")
       ├─ (optionnel) ouvre l'enregistrement vidéo si consentement
       └─ lance un thread dédié → _run()
             pour chaque frame :
               VisionPipeline.process()  → détection, suivi, pose, posture
               SessionAnalyzer.update()  → activité, score, conseils, alertes
               annotate() → JPEG → publication (flux + état)
             fin / arrêt / erreur :
               pipeline.close(), source.close()
               analyzer.finalize() → finalize_session() (statut completed | stopped | error)
               suppression de la vidéo importée si aucun consentement
```

</details>

<details>
<summary><strong>Choix de conception</strong> (cliquez pour déplier)</summary>

- **Pose par crop** : MediaPipe n'attribue pas d'identifiants stables ; la pose est exécutée sur la bbox de
  chaque track pour rattacher le squelette à la bonne personne.
- **Métriques dépendantes de la vue** : épaules et inclinaison de tête en vue de face, projection de la tête
  en vue de profil. Une métrique non fiable vaut `None`.
- **Mouvement** : étendue des trajectoires sur une fenêtre de 2 s divisée par la hauteur du corps — robuste au
  bruit des landmarks, indépendante du FPS et de la distance à la caméra.
- **Flux** : MJPEG pour la vidéo et *polling* JSON pour les métriques (plus simple et robuste qu'un WebSocket).
- **Une analyse à la fois**, dans un thread ; la session est toujours sauvegardée, même en cas d'erreur.

</details>

Détails : [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

## Technologies utilisées

### 🎨 Frontend

| Technologie | Version | Rôle |
|---|---|---|
| React | 18.3 | Interface SPA |
| TypeScript | 5.6 | Typage statique |
| Vite | 5.4 | Build et serveur de développement |
| React Router | 6.28 | Routage côté client |
| Recharts | 2.13 | Graphiques (score, posture, activité) |
| lucide-react | 0.462 | Icônes |

### ⚙️ Backend et API

| Technologie | Version | Rôle |
|---|---|---|
| Python | 3.10 – 3.12 (testé 3.14) | Langage |
| FastAPI | ≥ 0.110 | API REST + flux MJPEG |
| Uvicorn | ≥ 0.29 | Serveur ASGI |
| Pydantic | ≥ 2.5 | Validation config et schémas |
| PyYAML | ≥ 6.0 | Configuration YAML |
| python-multipart | ≥ 0.0.9 | Upload de fichiers |
| ReportLab | ≥ 4.0 | Génération des rapports PDF |
| `threading` / `sqlite3` | stdlib | Concurrence + persistance (zéro dépendance) |

### 👁️ Vision par ordinateur

| Technologie | Version | Rôle |
|---|---|---|
| OpenCV (`opencv-python`) | ≥ 4.9 | Acquisition, redimensionnement, encodage JPEG, écriture MP4 |
| Ultralytics YOLOv8 (`yolov8n`) | ≥ 8.3 | Détection de personnes |
| Supervision | ≥ 0.22, < 0.27 | Implémentation ByteTrack (retiré dans les versions ultérieures) |
| MediaPipe | ≥ 0.10.14 | Pose Landmarker (33 points) |
| NumPy | ≥ 1.26 | Calcul vectoriel |

### 🧪 Tests

| Technologie | Version | Rôle |
|---|---|---|
| pytest | ≥ 8.0 | Tests unitaires et d'intégration |
| httpx | ≥ 0.27 | Client de test FastAPI (`TestClient`) |

---

## Installation

### Prérequis

- **Python 3.10 à 3.12** recommandé (3.14 également testé)
- **Node.js 18+** — *uniquement pour modifier le frontend* (le frontend compilé est déjà inclus dans `frontend/dist`)

### Étapes

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1            # Windows PowerShell   |   source .venv/bin/activate (macOS/Linux)
python -m pip install -r requirements.txt
python scripts/download_models.py     # yolov8n.pt + pose_landmarker_lite.task dans models/
```

> [!TIP]
> `download_models.py` est idempotent : il ignore les modèles déjà présents et affiche l'URL de
> téléchargement manuel en cas d'échec réseau.

---

## Lancer l'application

### Option A — un seul serveur (recommandé)

Le frontend compilé est déjà inclus dans `frontend/dist`.

```bash
python scripts/run_backend.py
```

Ouvrir **http://127.0.0.1:8000**.

### Option B — développement (rechargement à chaud du frontend)

```bash
# terminal 1
python scripts/run_backend.py
# terminal 2
cd frontend
npm install
npm run dev          # http://localhost:5173 (proxy /api -> :8000)
```

Pour recompiler le frontend servi par l'option A : `npm run build`.

### Démo rapide des alertes

Les seuils par défaut sont réalistes (rappel de pause après 45 min). Pour une démonstration, ouvrir
**Réglages → « Préréglage démo »** puis *Enregistrer* : les alertes apparaissent après quelques secondes.
En ligne de commande :

```bash
python scripts/run_cli_demo.py --source 0 --show --config config/demo.yaml
```

> [!TIP]
> Variante pour le backend : définir la variable d'environnement `SMART_OFFICE_CONFIG=config/demo.yaml`.

---

## Utilisation

1. **Live Monitoring** → choisir *Webcam* ou *Vidéo importée* → *Lancer l'analyse*.
2. Observer la vidéo annotée (boîtes, ID, squelette, posture, score), les alertes et les métriques.
3. *Arrêter* : la session est sauvegardée automatiquement.
4. Consulter **Dashboard**, **Activity Analysis**, **Recommandations** et **Historique** (export PDF).

**Tester la posture :** de *face*, inclinez la tête ou levez une épaule ; de *profil*, avancez la tête vers
l'écran. Maintenez la position 3 secondes : un changement d'état doit persister ~2 s pour être accepté
(anti-rebond).

---

## Score ergonomique /100

`score = Σ wᵢ·sᵢ / Σ wᵢ` (poids renormalisés si une composante est indisponible) :

| Composante | Poids | Calcul |
|---|---|---|
| Qualité posturale | 0,40 | Part du temps en posture correcte sur la fenêtre glissante (Attention × 0,5, Mauvaise × 0) |
| Durée des écarts | 0,25 | Pénalité linéaire selon la mauvaise posture *continue* (tolérance 10 s → 0 à 300 s) |
| Sédentarité | 0,20 | Pénalité linéaire selon le temps assis continu (30 min → 0 à 90 min) |
| Mouvement | 0,15 | Pénalité linéaire selon la durée de faible mouvement (120 s → 0 à 600 s) |

Sans donnée posturale, **le score vaut `None`** : aucune valeur n'est inventée.

---

## API REST

Base : `http://127.0.0.1:8000`. Documentation interactive générée par FastAPI : **`/docs`**.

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

<details>
<summary><strong>Codes d'erreur</strong> (cliquez pour déplier)</summary>

Les erreurs renvoient `{"detail": "message"}` :

| Code | Signification |
|---|---|
| `400` | Source invalide / webcam indisponible / vidéo non lisible |
| `404` | Ressource introuvable (session, vidéo, flux) |
| `409` | Une analyse est déjà en cours |
| `422` | Configuration invalide (validation Pydantic, message par champ) |
| `503` | Modèle YOLO/MediaPipe absent ou paquet non installé |

</details>

Détails : [docs/API.md](docs/API.md).

---

## Configuration et seuils

Tous les paramètres (détection, suivi, pose, seuils posturaux, activité, score, recommandations, alertes)
sont définis dans [`config/default.yaml`](config/default.yaml) et modifiables depuis l'interface **Réglages**.
Un préréglage [`config/demo.yaml`](config/demo.yaml) raccourcit tous les délais pour une démonstration.

Priorité de chargement : **réglages sauvegardés** (`data/user_config.yaml`) → `SMART_OFFICE_CONFIG` → défaut.

> [!IMPORTANT]
> Les seuils par défaut sont des **repères ergonomiques courants, indicatifs** — non validés cliniquement.
> Ils doivent être calibrés sur vos vidéos. Méthode : [docs/THRESHOLDS.md](docs/THRESHOLDS.md).

---

## Tests

```bash
python -m pytest        # 73 tests
```

Couverture : angles, métriques, classification, lissage, ByteTrack, activité, score, recommandations,
alertes, agrégation de session, base SQLite, API (analyse, upload, erreurs, configuration) et PDF.

> [!NOTE]
> **Honnêteté des tests.** Les tests unitaires utilisent des entrées *géométriques* connues pour vérifier les
> formules. Les tests de l'API remplacent le pipeline CV par un double de test afin de valider la plomberie
> (threads, persistance, flux, suppression des vidéos). **La détection réelle** (YOLO + MediaPipe) se valide
> avec `scripts/run_cli_demo.py` ou l'interface, sur une vraie vidéo ou la webcam.

---

## Confidentialité

- 🔒 **Aucune vidéo n'est conservée par défaut.** Seules des mesures anonymes (angles, scores, durées) sont stockées.
- 🗑️ Une vidéo importée est **supprimée après l'analyse**, sauf si la case de consentement est cochée.
- ✅ Avec consentement, la vidéo *annotée* est enregistrée dans `data/recordings/` et supprimée avec la session.

---

## Limites connues

- **Caméra 2D :** les angles sont projetés, pas anatomiques ; résultats dépendants de l'angle de caméra.
- **Bureau masquant le bas du corps :** l'angle du tronc est alors absent et assis/debout est déduit de la forme de la boîte.
- **Assis/debout** est une heuristique ; une personne debout très près de la caméra peut être classée assise.
- **Seuils indicatifs**, non validés cliniquement : à calibrer sur vos propres vidéos ([docs/THRESHOLDS.md](docs/THRESHOLDS.md)).
- **Pas de ré-identification :** un identifiant perdu longtemps est réattribué.
- **Une seule analyse à la fois ;** la vidéo importée est jouée à vitesse réelle pour pouvoir être suivie.

---

## Documentation

| Document | Contenu |
|---|---|
| 📐 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Pipeline, packages, choix de conception |
| 📏 [docs/THRESHOLDS.md](docs/THRESHOLDS.md) | Seuils, calibration, détection de vue |
| 🔌 [docs/API.md](docs/API.md) | Référence des endpoints REST |
| 🎞️ [docs/TEST_DATA.md](docs/TEST_DATA.md) | Sources de vidéos et datasets de test |

---

## Structure du projet

```
smart-office-assistant/
├─ src/smart_office/            # cœur métier, indépendant de FastAPI
│  ├─ common/ video_processing/ person_detection/ person_tracking/
│  ├─ pose_estimation/ posture_analysis/ activity_monitoring/
│  ├─ ergonomic_scoring/ recommendation_engine/ alert_management/ pipeline/
├─ backend_api/app/             # FastAPI + SQLite (sqlite3) + rapport PDF
├─ frontend/                    # React + TypeScript + Vite + Recharts
├─ config/                      # default.yaml (seuils documentés), demo.yaml
├─ scripts/                     # run_backend.py, run_cli_demo.py, download_models.py
├─ tests/                       # 73 tests
└─ docs/                        # ARCHITECTURE, THRESHOLDS, API, TEST_DATA
```

**Base de données :** SQLite via le module standard `sqlite3` — aucun serveur ni dépendance. Le fichier est
`data/smart_office.db`. Toute la couche SQL est isolée dans [`backend_api/app/db.py`](backend_api/app/db.py)
(classe `Repository`) : migrer vers PostgreSQL revient à réécrire cette seule classe.

---

## Pistes d'amélioration

- 🧵 Analyse de plusieurs caméras / plusieurs sessions en parallèle.
- 🧠 Ré-identification (embedding d'apparence) pour conserver les identifiants au-delà des occlusions.
- 📱 Export CSV/JSON des sessions et notifications (bureau, e-mail).
- 🐳 Conteneurisation (Docker) et intégration continue (CI) avec exécution automatique des tests.
- 🗄️ Basculer `Repository` vers PostgreSQL pour un déploiement multi-utilisateurs.

---

## Licence et auteur

Projet réalisé par **<votre nom / pseudo GitHub>** — dans le cadre d'un portfolio.

<!-- Ajoutez un fichier LICENSE (par ex. MIT) et mettez à jour cette section si vous souhaitez préciser
     les conditions d'utilisation. -->
