import { Clock } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { Card, EmptyState, ErrorBanner, Loading, PostureDistribution } from "../components/ui";
import { fmtDate, fmtDuration, scoreColor } from "../format";
import { useFetch } from "../hooks/useApi";

export const STATUS_LABELS: Record<string, string> = {
  completed: "Terminée", stopped: "Arrêtée", running: "En cours", error: "Erreur", interrupted: "Interrompue",
};

export default function History() {
  const { data, error, loading } = useFetch(api.sessions, []);
  const nav = useNavigate();
  return (
    <>
      <div className="page-title"><h1>History & Reports</h1><p>Sessions précédentes, statistiques et rapports PDF.</p></div>
      {loading ? <Loading /> : error ? <ErrorBanner message={error} /> : !data || data.length === 0 ? (
        <Card><EmptyState icon={<Clock size={36} />} title="Aucune session enregistrée"
          text="Chaque analyse terminée est sauvegardée ici."
          action={<Link className="btn primary" to="/live">Démarrer une analyse</Link>} /></Card>
      ) : (
        <Card>
          <div className="table-wrap"><table>
            <thead><tr><th>#</th><th>Date</th><th>Source</th><th>Durée</th><th>Score</th><th>Postures</th><th>Alertes</th><th>Statut</th></tr></thead>
            <tbody>
              {data.map((s) => (
                <tr key={s.id} className="click" onClick={() => nav(`/history/${s.id}`)}>
                  <td>{s.id}</td><td>{fmtDate(s.started_at)}</td><td>{s.source_name}</td><td>{fmtDuration(s.duration_s)}</td>
                  <td><b style={{ color: scoreColor(s.avg_score) }}>{s.avg_score === null ? "–" : Math.round(s.avg_score)}</b></td>
                  <td style={{ minWidth: 160 }}><PostureDistribution seconds={s.label_seconds} /></td>
                  <td>{s.alert_count}</td><td>{STATUS_LABELS[s.status] ?? s.status}</td>
                </tr>
              ))}
            </tbody>
          </table></div>
        </Card>
      )}
    </>
  );
}
