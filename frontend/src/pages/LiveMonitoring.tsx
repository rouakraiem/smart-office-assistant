import { Camera, CheckCircle2, FileVideo, Play, Radio, ScanEye, Square, TriangleAlert, Upload, Users } from "lucide-react";
import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { AlertList, Card, ErrorBanner, PostureBadge, ScoreRing } from "../components/ui";
import { COMPONENT_LABELS, ISSUE_LABELS, METRIC_LABELS, STATE_LABELS, fmtDuration } from "../format";
import { useFetch } from "../hooks/useApi";
import type { PersonLive, UploadResult } from "../types";

function PersonCard({ p }: { p: PersonLive }) {
  const metrics = Object.entries(p.metrics).filter(([, v]) => v !== null);
  return (
    <div className="person">
      <div className="person-head">
        <div className="stack" style={{ gap: 6 }}>
          <strong>Personne #{p.track_id}</strong>
          <PostureBadge label={p.posture} />
        </div>
        <ScoreRing score={p.score} />
      </div>
      {p.issues.length > 0 && <div className="row" style={{ gap: 6 }}>{p.issues.map((i) => <span key={i} className="chip">{ISSUE_LABELS[i] ?? i}</span>)}</div>}
      <div className="kv">
        <div><b>{STATE_LABELS[p.posture_state]}</b><span>Position</span></div>
        <div><b>{fmtDuration(p.continuous_sitting_seconds)}</b><span>Assis en continu</span></div>
        {metrics.map(([k, v]) => <div key={k}><b>{v}°</b><span>{METRIC_LABELS[k] ?? k}</span></div>)}
      </div>
      {p.is_idle && (
        <div className="banner warn small">Peu de mouvement depuis {fmtDuration(p.low_motion_seconds)} : indicateur à surveiller, un changement de position peut aider.</div>
      )}
      <div className="stack" style={{ gap: 6 }}>
        {Object.entries(p.score_components).map(([k, v]) => (
          <div className="comp" key={k}>
            <span className="muted">{COMPONENT_LABELS[k] ?? k}</span>
            <div className="bar"><i style={{ width: `${v ?? 0}%` }} /></div>
            <span>{v === null ? "–" : Math.round(v)}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function LiveMonitoring() {
  const health = useFetch(api.health, []);
  const status = useFetch(api.status, [], 800);
  const [source, setSource] = useState<"webcam" | "video">("webcam");
  const [webcamIndex, setWebcamIndex] = useState(0);
  const [video, setVideo] = useState<UploadResult | null>(null);
  const [uploading, setUploading] = useState(false);
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const st = status.data;
  const running = st?.state === "running";

  async function onFile(file: File | undefined) {
    if (!file) return;
    setError(null); setUploading(true); setVideo(null);
    try { setVideo(await api.upload(file)); }
    catch (e) { setError(e instanceof Error ? e.message : String(e)); }
    finally { setUploading(false); if (fileRef.current) fileRef.current.value = ""; }
  }

  async function start() {
    setError(null); setBusy(true);
    try {
      await api.start(source === "webcam"
        ? { source, webcam_index: webcamIndex, consent_recording: consent }
        : { source, video_id: video?.video_id, video_name: video?.filename, consent_recording: consent });
      await status.reload();
    } catch (e) { setError(e instanceof Error ? e.message : String(e)); }
    finally { setBusy(false); }
  }

  async function stop() {
    setBusy(true);
    try { await api.stop(); await status.reload(); }
    catch (e) { setError(e instanceof Error ? e.message : String(e)); }
    finally { setBusy(false); }
  }

  const canStart = !running && !busy && !uploading && (source === "webcam" || video !== null);

  return (
    <>
      <div className="page-title"><h1>Live Monitoring</h1><p>Détection, suivi et analyse de posture en temps réel.</p></div>

      {health.data && !health.data.ok && (
        <div className="banner warn" role="alert"><TriangleAlert size={18} /><div>
          <strong>Configuration incomplète</strong>
          <ul>{health.data.issues.map((i) => <li key={i}>{i}</li>)}</ul>
        </div></div>
      )}
      {error && <ErrorBanner message={error} />}
      {st?.state === "error" && st.error && <ErrorBanner message={`Analyse interrompue : ${st.error}`} />}
      {st?.state === "finished" && st.session_id && (
        <div className="banner ok"><CheckCircle2 size={18} /> Analyse terminée et sauvegardée.&nbsp;
          <Link to={`/history/${st.session_id}`}>Voir les résultats</Link></div>
      )}

      <div className="grid live">
        <div className="stack">
          <Card>
            <div className="cam-toolbar">
              <div className="cam-source" role="tablist">
                <button className={source === "webcam" ? "on" : ""} disabled={running} onClick={() => setSource("webcam")}><Camera size={16} /> Webcam</button>
                <button className={source === "video" ? "on" : ""} disabled={running} onClick={() => setSource("video")}><FileVideo size={16} /> Vidéo importée</button>
              </div>

              {source === "webcam" ? (
                <label className="field" style={{ margin: 0, maxWidth: 150 }}>
                  <span>Index webcam</span>
                  <input type="number" min={0} value={webcamIndex} disabled={running} onChange={(e) => setWebcamIndex(Math.max(0, Number(e.target.value)))} />
                </label>
              ) : (
                <div className="row" style={{ gap: 10 }}>
                  <input ref={fileRef} type="file" accept=".mp4,.avi,.mov,.mkv,.webm,video/*" hidden onChange={(e) => onFile(e.target.files?.[0])} />
                  <button className="btn ghost" disabled={running || uploading} onClick={() => fileRef.current?.click()}>
                    <Upload size={16} /> {uploading ? "Import…" : "Choisir une vidéo"}
                  </button>
                  {video && <span className="small muted">{video.filename} · {video.width}×{video.height} · {video.fps} FPS</span>}
                </div>
              )}

              <span className="grow" />

              <span className="pill-tag" title={running ? "Analyse en cours" : "En attente"}>
                <Radio size={14} style={{ color: running ? "var(--bad)" : "var(--muted)" }} />
                {running ? "En direct" : "En attente"}
              </span>

              <div className="row" style={{ gap: 10 }}>
                <button className="btn primary" disabled={!canStart} onClick={start}><Play size={16} /> {busy && !running ? "Démarrage…" : "Lancer l'analyse"}</button>
                <button className="btn danger" disabled={!running || busy} onClick={stop}><Square size={15} /> Arrêter</button>
              </div>
            </div>

            <label className="check small" style={{ marginBottom: 14 }}>
              <input type="checkbox" checked={consent} disabled={running} onChange={(e) => setConsent(e.target.checked)} />
              <span>J'autorise l'enregistrement de la vidéo annotée. <span className="muted">Désactivé par défaut : sans cette case, aucune image n'est conservée, seules des mesures anonymes sont sauvegardées.</span></span>
            </label>

            <div className="video-box">
              {running && st?.session_id ? (
                <><img src={api.streamUrl(st.session_id)} alt="Flux vidéo analysé" />
                  <span className="live-pill"><i /> EN DIRECT · {st.fps.toFixed(0)} FPS · {fmtDuration(st.elapsed_s)}</span></>
              ) : (
                <div className="video-placeholder"><ScanEye size={44} /><span>Choisissez une source puis lancez l'analyse.</span></div>
              )}
            </div>
            {running && st?.progress !== null && st?.progress !== undefined && (
              <div className="bar" style={{ marginTop: 12 }}><i style={{ width: `${Math.round(st.progress * 100)}%` }} /></div>
            )}
          </Card>
        </div>

        <div className="stack">
          {running && (
            <Card title="Personnes suivies"
              action={<span className="small muted"><Users size={13} style={{ verticalAlign: "-2px" }} /> {st?.persons.length ?? 0}</span>}>
              {st && st.persons.length > 0 ? (
                <div className="stack">{st.persons.map((p) => <PersonCard key={p.track_id} p={p} />)}</div>
              ) : (
                <div className="muted small">Aucune personne détectée pour l'instant. Placez-vous dans le champ de la caméra, haut du corps visible.</div>
              )}
            </Card>
          )}
          <Card title="Alertes">
            {st && st.alerts.length > 0 ? <AlertList alerts={[...st.alerts].reverse()} /> : <div className="muted small">{running ? "Aucune alerte pour le moment." : "Les alertes apparaissent pendant l'analyse."}</div>}
          </Card>
        </div>
      </div>
      <p className="disclaimer">Indicateurs ergonomiques uniquement : cet outil ne fournit pas de diagnostic médical.</p>
    </>
  );
}
