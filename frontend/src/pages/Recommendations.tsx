import { Coffee, Lightbulb } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { Card, EmptyState, ErrorBanner, Loading, SeverityBadge } from "../components/ui";
import { CATEGORY_LABELS, fmtDate, fmtDuration } from "../format";
import { useFetch } from "../hooks/useApi";

export default function Recommendations() {
  const { data, error, loading } = useFetch(api.recommendations, []);
  const [cat, setCat] = useState("all");
  if (loading) return <Loading />;
  if (error) return <ErrorBanner message={error} />;
  if (!data) return null;

  const problems = data.by_rule.filter((r) => r.category !== "break");
  const breaks = data.by_rule.filter((r) => r.category === "break");
  const history = data.history.filter((h) => cat === "all" || h.category === cat);

  return (
    <>
      <div className="page-title"><h1>Smart Recommendations</h1><p>Problèmes détectés, conseils ergonomiques et rappels de pause.</p></div>
      {data.by_rule.length === 0 ? (
        <Card><EmptyState icon={<Lightbulb size={36} />} title="Aucune recommandation pour le moment"
          text="Les conseils apparaissent quand un problème persiste pendant une analyse."
          action={<Link className="btn primary" to="/live">Démarrer une analyse</Link>} /></Card>
      ) : (
        <>
          <Card title="Problèmes détectés et conseils">
            <div className="grid two">
              {problems.map((r) => (
                <div key={r.rule_id} className="alert-item" style={{ borderLeftColor: "var(--primary)" }}>
                  <div style={{ flex: 1 }}>
                    <h4>{r.title}</h4>
                    <div className="small muted">{r.message}</div>
                    <div className="small muted" style={{ marginTop: 4 }}>{r.count} fois · dernière : {fmtDate(r.last_at)}</div>
                  </div>
                  <span className="chip">{CATEGORY_LABELS[r.category] ?? r.category}</span>
                </div>
              ))}
              {problems.length === 0 && <div className="muted small">Aucun problème de posture ou d'activité.</div>}
            </div>
          </Card>
          <Card title="Rappels de pause">
            {breaks.length === 0 ? <div className="muted small">Aucun rappel de pause déclenché.</div> : breaks.map((r) => (
              <div key={r.rule_id} className="alert-item info">
                <Coffee size={20} color="var(--primary)" />
                <div style={{ flex: 1 }}><h4>{r.title}</h4><div className="small muted">{r.message}</div>
                  <div className="small muted" style={{ marginTop: 4 }}>{r.count} rappel(s) · dernier : {fmtDate(r.last_at)}</div></div>
              </div>
            ))}
          </Card>
          <Card title="Historique" action={
            <select style={{ width: "auto" }} value={cat} onChange={(e) => setCat(e.target.value)}>
              <option value="all">Toutes les catégories</option>
              {Object.entries(CATEGORY_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>}>
            <div className="table-wrap scroll"><table>
              <thead><tr><th>Date</th><th>Session</th><th>Moment</th><th>Personne</th><th>Recommandation</th><th>Gravité</th></tr></thead>
              <tbody>
                {history.map((h) => (
                  <tr key={h.id}>
                    <td>{fmtDate(h.created_at)}</td>
                    <td><Link to={`/history/${h.session_id}`}>#{h.session_id}</Link></td>
                    <td>{fmtDuration(h.t)}</td><td>#{h.track_id}</td><td>{h.title}</td>
                    <td><SeverityBadge severity={h.severity} /></td>
                  </tr>
                ))}
              </tbody>
            </table></div>
          </Card>
        </>
      )}
      <p className="disclaimer">Ces conseils relèvent de l'ergonomie générale et ne remplacent pas l'avis d'un professionnel de santé.</p>
    </>
  );
}
