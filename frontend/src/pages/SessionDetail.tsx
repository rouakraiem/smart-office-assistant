import { AlertTriangle, ArrowLeft, Download, Gauge, Timer, Trash2, Users } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api/client";
import SessionCharts from "../components/SessionCharts";
import { AlertList, Card, ErrorBanner, Loading, PostureDistribution, StatCard } from "../components/ui";
import { fmtDate, fmtDuration } from "../format";
import { useFetch } from "../hooks/useApi";
import { STATUS_LABELS } from "./History";

export default function SessionDetailPage() {
  const id = Number(useParams().id);
  const nav = useNavigate();
  const { data, error, loading } = useFetch(() => api.session(id), [id]);
  const [actionError, setActionError] = useState<string | null>(null);

  async function remove() {
    if (!window.confirm(`Supprimer définitivement la session #${id} ?`)) return;
    try { await api.deleteSession(id); nav("/history"); }
    catch (e) { setActionError(e instanceof Error ? e.message : String(e)); }
  }

  if (loading) return <Loading />;
  if (error) return <ErrorBanner message={error} />;
  if (!data) return null;

  return (
    <>
      <div><Link to="/history" className="row small" style={{ gap: 6 }}><ArrowLeft size={14} /> Retour à l'historique</Link></div>
      <div className="row" style={{ justifyContent: "space-between" }}>
        <div className="page-title">
          <h1>Session #{data.id} · {data.source_name}</h1>
          <p>{fmtDate(data.started_at)} · {STATUS_LABELS[data.status] ?? data.status}</p>
        </div>
        <div className="row">
          <a className="btn primary" href={api.reportUrl(id)} download><Download size={16} /> Exporter en PDF</a>
          <button className="btn danger" onClick={remove}><Trash2 size={15} /> Supprimer</button>
        </div>
      </div>
      {actionError && <ErrorBanner message={actionError} />}
      {data.error && <ErrorBanner message={`Erreur pendant l'analyse : ${data.error}`} />}

      <div className="grid stats">
        <StatCard icon={<Gauge size={21} />} label="Score moyen" value={data.avg_score === null ? "–" : `${data.avg_score} / 100`} />
        <StatCard icon={<Timer size={21} />} label="Durée" value={fmtDuration(data.duration_s)} />
        <StatCard icon={<Users size={21} />} label="Personnes suivies" value={String(data.person_count)} />
        <StatCard icon={<AlertTriangle size={21} />} label="Alertes" value={String(data.alert_count)} />
      </div>
      <div className="grid two">
        <Card title="Répartition des postures"><PostureDistribution seconds={data.label_seconds} /></Card>
        <Card title="Confidentialité">
          <div className="small">{data.has_recording
            ? <>Enregistrement de la vidéo annotée conservé avec votre consentement. <a href={api.recordingUrl(id)} target="_blank" rel="noreferrer">Voir la vidéo</a></>
            : "Aucune vidéo conservée : seules des mesures anonymes sont enregistrées."}</div>
        </Card>
      </div>
      <Card title="Alertes de la session">
        {data.alerts.length ? <AlertList alerts={data.alerts} /> : <div className="muted small">Aucune alerte pendant cette session.</div>}
      </Card>
      <SessionCharts detail={data} />
    </>
  );
}
