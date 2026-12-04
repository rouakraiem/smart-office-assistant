import { AlertTriangle, BarChart3, Clock, Gauge, ScanEye } from "lucide-react";
import { Link } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis, Area, AreaChart } from "recharts";
import { api } from "../api/client";
import { PostureDonut, axis, tooltipStyle } from "../components/charts";
import { Card, EmptyState, ErrorBanner, Loading, StatCard } from "../components/ui";
import { fmtDate, fmtDuration } from "../format";
import { useFetch } from "../hooks/useApi";

export default function Dashboard() {
  const { data, error, loading } = useFetch(api.overview, []);
  if (loading) return <Loading />;
  if (error) return <ErrorBanner message={error} />;
  if (!data) return null;

  const dateLabel = (iso: string) => fmtDate(iso).split(" ")[0];
  const trend = data.score_trend.map((s) => ({ ...s, label: `#${s.session_id}` }));
  const posture = data.posture_trend.map((s) => ({ ...s, label: `#${s.session_id}` }));

  return (
    <>
      <div className="page-title"><h1>Dashboard</h1><p>Vue d'ensemble de toutes les sessions analysées.</p></div>
      <div className="grid stats">
        <StatCard icon={<BarChart3 size={21} />} label="Sessions analysées" value={String(data.sessions_count)} />
        <StatCard icon={<Gauge size={21} />} label="Score ergonomique moyen" value={data.avg_score === null ? "–" : `${data.avg_score} / 100`} />
        <StatCard icon={<Clock size={21} />} label="Temps total d'activité" value={fmtDuration(data.total_active_s)} />
        <StatCard icon={<AlertTriangle size={21} />} label="Alertes" value={String(data.total_alerts)} />
      </div>

      {data.sessions_count === 0 ? (
        <Card>
          <EmptyState icon={<ScanEye size={36} />} title="Aucune session pour le moment"
            text="Lancez une analyse depuis une webcam ou une vidéo pour alimenter le tableau de bord."
            action={<Link className="btn primary" to="/live">Démarrer une analyse</Link>} />
        </Card>
      ) : (
        <div className="grid two">
          <Card title="Évolution du score ergonomique">
            <ResponsiveContainer width="100%" height={240}>
              <AreaChart data={trend} margin={{ left: -18, right: 8, top: 8 }}>
                <defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="var(--primary)" stopOpacity={0.35} /><stop offset="100%" stopColor="var(--primary)" stopOpacity={0} />
                </linearGradient></defs>
                <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="label" {...axis} /><YAxis domain={[0, 100]} {...axis} />
                <Tooltip contentStyle={tooltipStyle} labelFormatter={(_, p) => `Session ${p?.[0]?.payload?.label ?? ""} · ${dateLabel(p?.[0]?.payload?.started_at ?? "")}`}
                  formatter={(v) => [`${v} / 100`, "Score moyen"]} />
                <Area type="monotone" dataKey="avg_score" stroke="var(--primary)" strokeWidth={2.5} fill="url(#g)" />
              </AreaChart>
            </ResponsiveContainer>
          </Card>
          <Card title="Répartition globale des postures"><PostureDonut seconds={data.posture_distribution} /></Card>
          <Card title="Évolution des postures par session">
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={posture} margin={{ left: -18, right: 8, top: 8 }}>
                <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="label" {...axis} /><YAxis unit=" %" domain={[0, 100]} ticks={[0, 25, 50, 75, 100]} allowDataOverflow {...axis} />
                <Tooltip contentStyle={tooltipStyle} formatter={(v) => `${v} %`} />
                <Legend iconType="circle" wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="correct_pct" name="Correcte" stackId="p" fill="#06B6D4" />
                <Bar dataKey="warning_pct" name="Attention" stackId="p" fill="#D946EF" />
                <Bar dataKey="bad_pct" name="Mauvaise" stackId="p" fill="#F43F5E" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </Card>
        </div>
      )}
      <p className="disclaimer">Indicateurs ergonomiques issus d'une caméra 2D : ils ne constituent pas un diagnostic médical.</p>
    </>
  );
}
