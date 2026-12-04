import { Activity } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import SessionCharts from "../components/SessionCharts";
import { Card, EmptyState, ErrorBanner, Loading } from "../components/ui";
import { fmtDate, fmtDuration } from "../format";
import { useFetch } from "../hooks/useApi";

export default function ActivityAnalysis() {
  const sessions = useFetch(api.sessions, []);
  const [id, setId] = useState<number | null>(null);
  const list = (sessions.data ?? []).filter((s) => s.status !== "running");

  useEffect(() => { if (id === null && list.length) setId(list[0].id); }, [list, id]);
  const detail = useFetch(() => (id === null ? Promise.resolve(null) : api.session(id)), [id]);

  return (
    <>
      <div className="page-title"><h1>Activity Analysis</h1><p>Position, mouvement et changements de posture d'une session.</p></div>
      {sessions.loading ? <Loading /> : sessions.error ? <ErrorBanner message={sessions.error} /> : list.length === 0 ? (
        <Card><EmptyState icon={<Activity size={36} />} title="Aucune session analysée"
          text="L'analyse d'activité apparaît ici après une première session."
          action={<Link className="btn primary" to="/live">Démarrer une analyse</Link>} /></Card>
      ) : (
        <>
          <div className="row">
            <span className="muted">Session :</span>
            <select style={{ width: "auto", minWidth: 260 }} value={id ?? ""} onChange={(e) => setId(Number(e.target.value))}>
              {list.map((s) => <option key={s.id} value={s.id}>#{s.id} · {s.source_name} · {fmtDate(s.started_at)} · {fmtDuration(s.duration_s)}</option>)}
            </select>
          </div>
          {detail.error && <ErrorBanner message={detail.error} />}
          {detail.loading ? <Loading /> : detail.data && <SessionCharts detail={detail.data} />}
        </>
      )}
      <p className="disclaimer">Le faible mouvement prolongé est un indicateur à surveiller, pas une mesure de fatigue.</p>
    </>
  );
}
