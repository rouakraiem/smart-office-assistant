# Seuils et calibration

Les seuils par defaut sont des **reperes ergonomiques courants, indicatifs**. Ils n'ont pas
ete valides cliniquement et doivent etre calibres sur vos videos de test.

| Metrique | Vue | Correcte | Attention | Mauvaise |
|---|---|---|---|---|
| `trunk_angle` (epaules-hanches vs verticale) | toutes | <= 10 deg | <= 20 deg | > 20 deg |
| `head_forward_angle` (oreille-epaule vs verticale) | profil | <= 20 deg | <= 30 deg | > 30 deg |
| `shoulder_tilt` (droite epaule G-D vs horizontale) | face | <= 3 deg | <= 6 deg | > 6 deg |
| `head_tilt` (droite oreille G-D vs horizontale) | face | <= 5 deg | <= 10 deg | > 10 deg |

Le label global est le **pire niveau** parmi les metriques disponibles. Sans aucune
metrique mesurable, le label est `UNKNOWN`.

## Lissage

- `ema_alpha` : moyenne mobile exponentielle (0,3 par defaut).
- `metric_hold_seconds` : une mesure manquante est conservee ce temps puis abandonnee.
- `min_state_seconds` : duree minimale pour accepter un changement d'etat.

## Calibration conseillee

1. Filmer 2-3 personnes assises, de face puis de profil, en posture volontairement
   correcte puis degradee.
2. Lancer `run_cli_demo.py` et relever la repartition des labels.
3. Ajuster `config/default.yaml` et documenter l'ecart dans le rapport.

## Detection de vue

Rapport largeur d'epaules / longueur du tronc : >= 0,60 face, <= 0,35 profil, entre les
deux ambigu. Si les hanches sont masquees, rapport largeur d'epaules / hauteur de bbox
(>= 0,40 face, <= 0,25 profil). Valeurs de depart a ajuster selon le cadrage.

## Activité, score, recommandations et alertes (Phase 3)

Tous ces paramètres sont dans `config/default.yaml` et modifiables depuis l'interface (**Réglages**).

| Paramètre | Défaut | Signification |
|---|---|---|
| `activity.motion_window_seconds` | 2 s | fenêtre d'analyse du mouvement |
| `activity.motion_threshold` | 0,04 | étendue du mouvement (fraction de la hauteur du corps) sous laquelle la personne est considérée immobile |
| `activity.idle_min_seconds` | 120 s | durée de faible mouvement avant signalement (**indicateur à surveiller**, pas une mesure de fatigue) |
| `activity.sitting_thigh_ratio` | 0,5 | (genou_y − hanche_y) / tronc ; en dessous → assis |
| `activity.sitting_bbox_aspect` | 1,5 | repli sans hanches/genoux : hauteur/largeur de la bbox ; en dessous → assis |
| `activity.break_min_seconds` | 60 s | durée hors position assise comptant comme une pause |
| `scoring.weights` | 0,40 / 0,25 / 0,20 / 0,15 | qualité posturale / durée des écarts / sédentarité / mouvement |
| `scoring.sitting_soft/hard_minutes` | 30 / 90 | assis continu : 100 → 0 |
| `scoring.bad_grace/max_seconds` | 10 / 300 | mauvaise posture continue : 100 → 0 |
| `recommendations.issue_min_seconds` | 60 s | un problème postural doit persister avant conseil |
| `recommendations.pause_after_minutes` | 45 | rappel de pause (critique à `sitting_hard_minutes`) |
| `recommendations.low_score_threshold` | 50 | score faible si en dessous pendant `low_score_min_seconds` |
| `alerts.cooldown_seconds` | 300 s | délai avant de re-notifier la même règle |
| `alerts.break_cooldown_seconds` | 900 s | idem pour les rappels de pause |

Ces valeurs sont des **repères de départ**. `motion_threshold` en particulier dépend du bruit des landmarks et du
cadrage : si l'immobilité est détectée trop souvent ou jamais, ajustez-le après quelques essais.
`config/demo.yaml` raccourcit tous les délais pour une démonstration.
