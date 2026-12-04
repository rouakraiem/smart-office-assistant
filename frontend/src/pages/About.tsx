import {
  Activity, Bell, Camera, CheckCircle2, Eye, Gauge, GraduationCap, HeartPulse,
  LayoutDashboard, Lightbulb, Play, ShieldCheck, SlidersHorizontal, Sparkles, TrendingUp, TriangleAlert, Users,
} from "lucide-react";
import { Link } from "react-router-dom";
import Logo from "../components/Logo";
import { Card } from "../components/ui";

const PIPELINE = ["Détection (YOLO)", "Suivi (ByteTrack)", "Pose (MediaPipe)", "Posture", "Activité", "Score /100", "Recommandations", "Alertes"];

const FEATURES = [
  { icon: Camera, title: "Analyse vidéo", text: "Webcam en direct ou vidéo importée : chaque personne est détectée et suivie avec un identifiant stable." },
  { icon: Activity, title: "Posture & mouvement", text: "Angles du buste, du cou et des épaules, position assise/debout et amplitude de mouvement." },
  { icon: Gauge, title: "Score ergonomique", text: "Un score /100 calculé à partir de 4 composantes pondérées pour suivre votre progression." },
  { icon: Lightbulb, title: "Recommandations", text: "Conseils ergonomiques en français et rappels de pause quand un problème persiste." },
  { icon: Bell, title: "Alertes", text: "Notifications avec délai anti-répétition pour éviter le spam pendant une session." },
  { icon: TrendingUp, title: "Historique & rapports", text: "Dashboard, analyse d'activité, session détaillée et export PDF de chaque analyse." },
];

const STEPS = [
  { title: "Choisir une source", text: "Ouvrez Live Monitoring, puis sélectionnez Webcam ou importez une vidéo (.mp4, .avi…)." },
  { title: "Lancer l'analyse", text: "Cliquez sur « Lancer l'analyse » et placez-vous face à la caméra, haut du corps visible." },
  { title: "Observer", text: "La vidéo annotée, les personnes suivies, le score et les alertes s'affichent en temps réel." },
  { title: "Arrêter & sauvegarder", text: "« Arrêter » clôt la session et l'enregistre automatiquement dans l'historique." },
  { title: "Exploiter les résultats", text: "Consultez Dashboard, Activity Analysis, Recommandations et exportez un rapport PDF." },
];

const PRACTICES = [
  "Cadrez la personne de face ou de profil, à environ 1,5–2 m, avec le haut du corps entièrement visible.",
  "Gardez un éclairage régulier : les contre-jours et les zones trop sombres dégradent la détection de pose.",
  "Évitez de masquer le buste avec un bureau : l'angle du tronc devient alors indisponible.",
  "Laissez le temps aux changements : une posture doit se maintenir ~2 s pour être prise en compte (anti-rebond).",
  "Ajustez les seuils dans Réglages selon votre morphologie et votre poste de travail.",
  "Pour une démonstration rapide, utilisez « Préréglage démo » dans Réglages (délais courts).",
];

export default function About() {
  return (
    <>
      <div className="page-title">
        <h1>À propos</h1>
        <p>Comprendre le projet, savoir s'en servir et appliquer les bonnes pratiques.</p>
      </div>

      <Card>
        <div className="about-hero" style={{ display: "flex", gap: 18, alignItems: "center", flexWrap: "wrap", padding: 18, borderRadius: 14 }}>
          <Logo size={64} />
          <div style={{ flex: 1, minWidth: 240 }}>
            <div className="row" style={{ gap: 8, marginBottom: 6 }}>
              <span className="pill-tag"><Sparkles size={14} /> Assistant ergonomique</span>
              <span className="pill-tag"><ShieldCheck size={14} /> Données anonymes</span>
            </div>
            <h2 style={{ fontSize: 18 }}>Smart Office Assistant</h2>
            <p className="small muted" style={{ marginTop: 4 }}>
              Une surveillance intelligente de la posture et de l'activité en environnement de bureau, à partir
              d'une simple caméra 2D : détection des personnes, suivi, estimation de pose, score ergonomique,
              recommandations, alertes et rapports.
            </p>
          </div>
        </div>
      </Card>

      <Card title="Comment ça marche">
        <div className="row" style={{ gap: 8 }}>
          {PIPELINE.map((step, i) => (
            <span key={step} className="pill-tag" style={{ background: i % 2 ? "var(--primary-soft)" : "var(--surface-2)", color: i % 2 ? "var(--primary-text)" : "var(--text)" }}>
              {i + 1}. {step}
            </span>
          ))}
        </div>
        <p className="small muted" style={{ marginTop: 12 }}>
          Chaque brique est indépendante : le cœur métier (dans <code>src/smart_office</code>) est séparé de l'API
          FastAPI et de l'interface React, ce qui facilite les tests et l'évolution.
        </p>
      </Card>

      <Card title="Fonctionnalités">
        <div className="grid two">
          {FEATURES.map(({ icon: Icon, title, text }) => (
            <div key={title} className="feature">
              <Icon size={22} />
              <div>
                <strong>{title}</strong>
                <div className="small muted" style={{ marginTop: 2 }}>{text}</div>
              </div>
            </div>
          ))}
        </div>
      </Card>

      <div className="grid two">
        <Card title="Bien démarrer">
          <div className="about-steps">
            {STEPS.map((s) => (
              <div key={s.title} className="about-step">
                <span className="num" />
                <div>
                  <h4>{s.title}</h4>
                  <div className="small muted">{s.text}</div>
                </div>
              </div>
            ))}
          </div>
          <div className="row" style={{ marginTop: 16 }}>
            <Link className="btn primary" to="/live"><Play size={16} /> Démarrer une analyse</Link>
            <Link className="btn ghost" to="/settings"><SlidersHorizontal size={16} /> Régler les seuils</Link>
          </div>
        </Card>

        <div className="stack">
          <Card title="Bonnes pratiques d'utilisation">
            <div className="stack">
              {PRACTICES.map((p) => (
                <div key={p} className="row" style={{ gap: 10, alignItems: "flex-start", flexWrap: "nowrap" }}>
                  <CheckCircle2 size={17} color="var(--ok)" style={{ flex: "none", marginTop: 2 }} />
                  <span className="small">{p}</span>
                </div>
              ))}
            </div>
          </Card>

          <Card title="Confidentialité">
            <div className="stack small">
              <div className="row" style={{ gap: 10, flexWrap: "nowrap", alignItems: "flex-start" }}>
                <Eye size={17} color="var(--primary)" style={{ flex: "none", marginTop: 2 }} />
                <span>Aucune vidéo n'est conservée par défaut : seules des mesures anonymes (angles, scores, durées) sont enregistrées.</span>
              </div>
              <div className="row" style={{ gap: 10, flexWrap: "nowrap", alignItems: "flex-start" }}>
                <ShieldCheck size={17} color="var(--primary)" style={{ flex: "none", marginTop: 2 }} />
                <span>L'enregistrement de la vidéo annotée est optionnel et nécessite votre consentement explicite.</span>
              </div>
            </div>
          </Card>
        </div>
      </div>

      <Card title="Limites à connaître">
        <div className="stack">
          <div className="row" style={{ gap: 10, flexWrap: "nowrap", alignItems: "flex-start" }}>
            <TriangleAlert size={18} color="var(--warn)" style={{ flex: "none", marginTop: 2 }} />
            <span className="small">Caméra 2D : les angles sont projetés, pas anatomiques ; les résultats dépendent de l'angle de vue. Sans ré-identification, un identifiant perdu est réattribué. Une seule analyse à la fois.</span>
          </div>
          <div className="row" style={{ gap: 10, flexWrap: "nowrap", alignItems: "flex-start" }}>
            <HeartPulse size={18} color="var(--bad)" style={{ flex: "none", marginTop: 2 }} />
            <span className="small">Cet outil fournit des <b>indicateurs ergonomiques</b> : il ne constitue en aucun cas un diagnostic médical. Les seuils sont indicatifs et à calibrer.</span>
          </div>
        </div>
      </Card>

      <Card title="Pour aller plus loin">
        <div className="grid two">
          <Link to="/" className="feature"><LayoutDashboard size={22} /><div><strong>Dashboard</strong><div className="small muted">Vue d'ensemble des sessions et tendances.</div></div></Link>
          <Link to="/activity" className="feature"><Activity size={22} /><div><strong>Activity Analysis</strong><div className="small muted">Position, mouvement et changements de posture.</div></div></Link>
          <Link to="/recommendations" className="feature"><Lightbulb size={22} /><div><strong>Recommandations</strong><div className="small muted">Conseils et rappels de pause issus de vos sessions.</div></div></Link>
          <Link to="/history" className="feature"><GraduationCap size={22} /><div><strong>Historique & rapports</strong><div className="small muted">Sessions passées et export PDF.</div></div></Link>
        </div>
      </Card>

      <p className="disclaimer"><Users size={13} style={{ verticalAlign: "-2px" }} /> Smart Office Assistant — indicateurs ergonomiques uniquement, aucun diagnostic médical.</p>
    </>
  );
}
