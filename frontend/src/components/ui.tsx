import type { ReactNode } from "react";
import { POSTURE_LABELS, SEVERITY_LABELS, fmtDuration, scoreColor } from "../format";
import type { AlertItem, PostureLabel, Severity } from "../types";

export function Card({ title, action, children }: { title?: string; action?: ReactNode; children: ReactNode }) {
  return (
    <section className="card">
      {(title || action) && (
        <div className="card-head">
          {title && <h2>{title}</h2>}
          {action}
        </div>
      )}
      {children}
    </section>
  );
}

export function StatCard({ icon, label, value, hint }: { icon: ReactNode; label: string; value: string; hint?: string }) {
  return (
    <div className="card stat">
      <div className="stat-icon">{icon}</div>
      <div>
        <div className="stat-value">{value}</div>
        <div className="stat-label">{label}</div>
        {hint && <div className="stat-label">{hint}</div>}
      </div>
    </div>
  );
}

export function PostureBadge({ label }: { label: PostureLabel }) {
  return <span className={`badge ${label}`}>{POSTURE_LABELS[label]}</span>;
}

export function SeverityBadge({ severity }: { severity: Severity }) {
  return <span className={`badge ${severity}`}>{SEVERITY_LABELS[severity]}</span>;
}

export function ScoreRing({ score }: { score: number | null }) {
  const r = 31, c = 2 * Math.PI * r;
  const pct = score === null ? 0 : Math.max(0, Math.min(100, score));
  return (
    <div className="ring" title="Score ergonomique /100">
      <svg width="74" height="74" viewBox="0 0 74 74">
        <circle cx="37" cy="37" r={r} fill="none" stroke="var(--surface-2)" strokeWidth="7" />
        <circle cx="37" cy="37" r={r} fill="none" stroke={scoreColor(score)} strokeWidth="7" strokeLinecap="round"
          strokeDasharray={c} strokeDashoffset={c * (1 - pct / 100)} transform="rotate(-90 37 37)"
          style={{ transition: "stroke-dashoffset .5s" }} />
      </svg>
      <b style={{ color: scoreColor(score) }}>{score === null ? "–" : Math.round(score)}</b>
    </div>
  );
}

export function EmptyState({ icon, title, text, action }: { icon: ReactNode; title: string; text?: string; action?: ReactNode }) {
  return (
    <div className="empty">
      {icon}
      <strong style={{ color: "var(--text)" }}>{title}</strong>
      {text && <span>{text}</span>}
      {action}
    </div>
  );
}

export function ErrorBanner({ message }: { message: string }) {
  return <div className="banner error" role="alert">{message}</div>;
}

export function PyramidLoader() {
  return (
    <div className="pyramid-loader">
      <div className="wrapper">
        <span className="side side1" />
        <span className="side side2" />
        <span className="side side3" />
        <span className="side side4" />
        <span className="shadow" />
      </div>
    </div>
  );
}

export function LoaderOverlay({ label }: { label?: string }) {
  return (
    <div className="loader-overlay" role="status" aria-live="polite">
      <div className="stack" style={{ alignItems: "center" }}>
        <PyramidLoader />
        {label && <span className="loader-label">{label}</span>}
      </div>
    </div>
  );
}

export function Loading({ label }: { label?: string }) {
  return (
    <div className="loader-box">
      <PyramidLoader />
      {label && <span className="loader-label">{label}</span>}
    </div>
  );
}

export function AlertList({ alerts, showTime = true }: { alerts: AlertItem[]; showTime?: boolean }) {
  return (
    <div className="stack scroll">
      {alerts.map((a, i) => (
        <div key={`${a.id}-${i}`} className={`alert-item ${a.severity}`}>
          <div style={{ flex: 1 }}>
            <h4>{a.title}</h4>
            <div className="small muted">{a.message}</div>
            <div className="small muted" style={{ marginTop: 4 }}>
              Personne #{a.track_id}{showTime ? ` · à ${fmtDuration(a.t)}` : ""}
            </div>
          </div>
          <SeverityBadge severity={a.severity} />
        </div>
      ))}
    </div>
  );
}

export function PostureDistribution({ seconds }: { seconds: Record<string, number> }) {
  const keys: PostureLabel[] = ["correct", "warning", "bad", "unknown"];
  const total = keys.reduce((s, k) => s + (seconds[k] || 0), 0);
  const colors: Record<string, string> = { correct: "var(--ok)", warning: "var(--warn)", bad: "var(--bad)", unknown: "var(--border)" };
  if (total <= 0) return <div className="muted small">Pas de données</div>;
  return (
    <div className="stack" style={{ gap: 8 }}>
      <div className="dist">
        {keys.map((k) => <i key={k} style={{ width: `${(100 * (seconds[k] || 0)) / total}%`, background: colors[k] }} />)}
      </div>
      <div className="row small muted">
        {keys.filter((k) => (seconds[k] || 0) > 0).map((k) => (
          <span key={k}>{POSTURE_LABELS[k]} {Math.round((100 * seconds[k]) / total)} %</span>
        ))}
      </div>
    </div>
  );
}
