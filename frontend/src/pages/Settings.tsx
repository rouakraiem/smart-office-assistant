import { Info, RotateCcw, Save, Zap } from "lucide-react";
import { useEffect, useState } from "react";
import { api } from "../api/client";
import { Card, ErrorBanner, Loading } from "../components/ui";
import { METRIC_LABELS } from "../format";
import { useFetch } from "../hooks/useApi";
import type { AppConfig } from "../types";

type Path = (string | number)[];

function setIn(obj: any, path: Path, value: number): any {
  const copy = Array.isArray(obj) ? [...obj] : { ...obj };
  const [head, ...rest] = path;
  copy[head] = rest.length ? setIn(obj[head], rest, value) : value;
  return copy;
}
const getIn = (obj: any, path: Path) => path.reduce((o, k) => o?.[k], obj);

const DEMO_PRESET: [Path, number][] = [
  [["activity", "idle_min_seconds"], 10], [["activity", "break_min_seconds"], 10],
  [["scoring", "window_seconds"], 30], [["scoring", "bad_grace_seconds"], 3], [["scoring", "bad_max_seconds"], 30],
  [["scoring", "sitting_soft_minutes"], 1], [["scoring", "sitting_hard_minutes"], 3],
  [["scoring", "idle_soft_seconds"], 10], [["scoring", "idle_hard_seconds"], 60],
  [["recommendations", "issue_min_seconds"], 5], [["recommendations", "pause_after_minutes"], 1],
  [["recommendations", "low_score_min_seconds"], 10],
  [["alerts", "cooldown_seconds"], 30], [["alerts", "break_cooldown_seconds"], 60],
];

export default function SettingsPage() {
  const { data, error, loading } = useFetch(api.getConfig, []);
  const [cfg, setCfg] = useState<AppConfig | null>(null);
  const [customized, setCustomized] = useState(false);
  const [msg, setMsg] = useState<{ kind: "ok" | "error"; text: string } | null>(null);

  useEffect(() => { if (data) { setCfg(data.config); setCustomized(data.customized); } }, [data]);
  if (loading) return <Loading />;
  if (error) return <ErrorBanner message={error} />;
  if (!cfg) return null;

  const num = (label: string, path: Path, tip: string) => {
    const v = getIn(cfg, path);
    return (
      <label className="field" key={path.join(".")}>
        <span className="label-row">
          {label}
          <span className="tip" tabIndex={0} aria-label={tip}>
            <Info size={14} />
            <span className="tip-text">{tip}</span>
          </span>
        </span>
        <input type="number" step="any" value={Number.isFinite(v) ? v : ""}
          onChange={(e) => setCfg(setIn(cfg, path, e.target.value === "" ? NaN : Number(e.target.value)))} />
      </label>
    );
  };

  async function save() {
    setMsg(null);
    try {
      const r = await api.putConfig(cfg);
      setCfg(r.config); setCustomized(r.customized);
      setMsg({ kind: "ok", text: "Réglages enregistrés. Ils s'appliqueront à la prochaine analyse." });
    } catch (e) { setMsg({ kind: "error", text: e instanceof Error ? e.message : String(e) }); }
  }
  async function reset() {
    try {
      const r = await api.resetConfig();
      setCfg(r.config); setCustomized(false);
      setMsg({ kind: "ok", text: "Valeurs par défaut restaurées." });
    } catch (e) { setMsg({ kind: "error", text: e instanceof Error ? e.message : String(e) }); }
  }
  function demo() {
    setCfg(DEMO_PRESET.reduce((acc, [p, v]) => setIn(acc, p, v), cfg));
    setMsg({ kind: "ok", text: "Préréglage de démonstration chargé (délais courts). Cliquez sur Enregistrer pour l'appliquer." });
  }

  return (
    <>
      <div className="page-title"><h1>Réglages</h1><p>Seuils et règles de l'analyse. {customized ? "Valeurs personnalisées." : "Valeurs par défaut."}</p></div>
      {msg && (msg.kind === "ok" ? <div className="banner ok">{msg.text}</div> : <ErrorBanner message={msg.text} />)}

      <Card title="Seuils posturaux (degrés)">
        <p className="small muted" style={{ marginBottom: 12 }}>Une valeur ≤ « Correcte » est correcte, ≤ « Attention » déclenche un avertissement, au-delà la posture est mauvaise. Seuils indicatifs : à calibrer sur vos vidéos.</p>
        <div className="grid two">
          {Object.keys(cfg.posture_thresholds).map((k) => (
            <div key={k} className="stack" style={{ gap: 6 }}>
              <strong>{METRIC_LABELS[k] ?? k}</strong>
              <div className="row" style={{ flexWrap: "nowrap" }}>
                {num("Correcte jusqu'à", ["posture_thresholds", k, "ok"],
                  `Angle « ${METRIC_LABELS[k] ?? k} » (en degrés) en dessous duquel la posture est considérée comme correcte.`)}
                {num("Attention jusqu'à", ["posture_thresholds", k, "warning"],
                  `Entre « Correcte » et cette valeur (degrés), la posture passe en « Attention » ; au-delà elle est jugée mauvaise.`)}
              </div>
            </div>
          ))}
        </div>
      </Card>

      <div className="grid two">
        <Card title="Activité">
          <div className="stack">
            {num("Immobilité signalée après (s)", ["activity", "idle_min_seconds"],
              "Durée d'immobilité (secondes) à partir de laquelle l'absence de mouvement est signalée comme indicateur à surveiller (jamais présenté comme de la fatigue).")}
            {num("Seuil de mouvement (fraction de la hauteur)", ["activity", "motion_threshold"],
              "Amplitude minimale de mouvement, en fraction de la hauteur du corps. En dessous de ce seuil, la personne est considérée comme immobile.")}
            {num("Durée hors position assise comptant comme pause (s)", ["activity", "break_min_seconds"],
              "Durée minimale hors position assise (secondes) pour qu'un épisode soit comptabilisé comme une vraie pause.")}
          </div>
        </Card>
        <Card title="Recommandations et alertes">
          <div className="stack">
            {num("Un problème doit durer (s) avant conseil", ["recommendations", "issue_min_seconds"],
              "Un problème postural doit persister pendant cette durée (secondes) avant qu'un conseil soit affiché.")}
            {num("Rappel de pause après (min assis)", ["recommendations", "pause_after_minutes"],
              "Après ce nombre de minutes passées assis sans interruption, un rappel de pause est recommandé.")}
            {num("Score considéré comme faible sous", ["recommendations", "low_score_threshold"],
              "Seuil du score ergonomique (sur 100). En dessous, le score est considéré comme faible et un conseil est émis.")}
            {num("Délai entre deux alertes identiques (s)", ["alerts", "cooldown_seconds"],
              "Délai minimum (secondes) avant de renvoyer la même alerte, pour éviter de notifier en boucle.")}
            {num("Délai entre deux rappels de pause (s)", ["alerts", "break_cooldown_seconds"],
              "Délai minimum (secondes) entre deux rappels de pause successifs.")}
          </div>
        </Card>
        <Card title="Poids du score ergonomique">
          <div className="stack">
            {num("Qualité posturale", ["scoring", "weights", "posture_quality"],
              "Poids relatif de la qualité posturale dans le score global. Plus il est élevé, plus une bonne posture pèse sur le score.")}
            {num("Durée des mauvaises postures", ["scoring", "weights", "bad_duration"],
              "Poids relatif du temps passé en mauvaise posture dans le score global.")}
            {num("Sédentarité", ["scoring", "weights", "sedentary"],
              "Poids relatif de la sédentarité (temps assis continu) dans le score global.")}
            {num("Mouvement", ["scoring", "weights", "movement"],
              "Poids relatif du niveau de mouvement / d'activité dans le score global.")}
            <span className="small muted">Les poids sont renormalisés automatiquement.</span>
          </div>
        </Card>
        <Card title="Pénalités du score">
          <div className="stack">
            {num("Assis continu sans pénalité (min)", ["scoring", "sitting_soft_minutes"],
              "Durée d'assise continue (minutes) tolérée avant que la composante sédentarité ne commence à baisser.")}
            {num("Assis continu donnant 0 (min)", ["scoring", "sitting_hard_minutes"],
              "Durée d'assise continue (minutes) au-delà de laquelle la composante sédentarité tombe à 0.")}
            {num("Mauvaise posture tolérée (s)", ["scoring", "bad_grace_seconds"],
              "Durée de mauvaise posture (secondes) tolérée sans aucune pénalité sur le score.")}
            {num("Mauvaise posture donnant 0 (s)", ["scoring", "bad_max_seconds"],
              "Durée de mauvaise posture continue (secondes) au-delà de laquelle la composante qualité posturale tombe à 0.")}
          </div>
        </Card>
      </div>

      <div className="row">
        <button className="btn primary" onClick={save}><Save size={16} /> Enregistrer</button>
        <button className="btn ghost" onClick={demo}><Zap size={16} /> Préréglage démo (délais courts)</button>
        <button className="btn ghost" onClick={reset}><RotateCcw size={16} /> Valeurs par défaut</button>
      </div>
    </>
  );
}
