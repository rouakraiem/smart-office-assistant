import { Area, AreaChart, CartesianGrid, Cell, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { POSTURE_COLORS, POSTURE_LABELS, fmtDuration } from "../format";
import type { PostureLabel, TimelinePoint } from "../types";

export const tooltipStyle = {
  background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 10, color: "var(--text)", fontSize: 12.5,
};
export const axis = { stroke: "var(--muted)", fontSize: 11, tickLine: false, axisLine: false } as const;
const grid = <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" vertical={false} />;
const tFmt = (t: number) => (t >= 120 ? `${Math.round(t / 60)} min` : `${Math.round(t)} s`);

export function ScoreTimeline({ timeline }: { timeline: TimelinePoint[] }) {
  const data = timeline.filter((p) => p.score !== null);
  if (data.length < 2) return <div className="muted small">Pas assez de données de score.</div>;
  return (
    <ResponsiveContainer width="100%" height={220}>
      <LineChart data={data} margin={{ left: -18, right: 8, top: 8 }}>
        {grid}
        <XAxis dataKey="t" tickFormatter={tFmt} {...axis} />
        <YAxis domain={[0, 100]} {...axis} />
        <Tooltip contentStyle={tooltipStyle} labelFormatter={(t) => fmtDuration(Number(t))} formatter={(v) => [`${v} / 100`, "Score"]} />
        <Line type="monotone" dataKey="score" stroke="var(--primary)" strokeWidth={2.5} dot={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}

const LEVEL: Record<string, number> = { bad: 1, warning: 2, correct: 3 };
const LEVEL_NAME: Record<number, PostureLabel> = { 1: "bad", 2: "warning", 3: "correct" };

export function PostureTimeline({ timeline }: { timeline: TimelinePoint[] }) {
  const data = timeline.filter((p) => LEVEL[p.label]).map((p) => ({ t: p.t, level: LEVEL[p.label] }));
  if (data.length < 2) return <div className="muted small">Pas assez de données de posture.</div>;
  return (
    <ResponsiveContainer width="100%" height={180}>
      <AreaChart data={data} margin={{ left: 10, right: 8, top: 8 }}>
        {grid}
        <XAxis dataKey="t" tickFormatter={tFmt} {...axis} />
        <YAxis domain={[0, 3.2]} ticks={[1, 2, 3]} tickFormatter={(v) => POSTURE_LABELS[LEVEL_NAME[v]] ?? ""} width={70} {...axis} />
        <Tooltip contentStyle={tooltipStyle} labelFormatter={(t) => fmtDuration(Number(t))}
          formatter={(v) => [POSTURE_LABELS[LEVEL_NAME[Number(v)]], "Posture"]} />
        <Area type="stepAfter" dataKey="level" stroke="var(--primary)" fill="var(--primary)" fillOpacity={0.18} strokeWidth={2} />
      </AreaChart>
    </ResponsiveContainer>
  );
}

export function MotionChart({ timeline }: { timeline: TimelinePoint[] }) {
  const data = timeline.filter((p) => p.motion !== null).map((p) => ({ t: p.t, motion: Math.round((p.motion as number) * 1000) / 10 }));
  if (data.length < 2) return <div className="muted small">Pas assez de données de mouvement.</div>;
  return (
    <ResponsiveContainer width="100%" height={180}>
      <AreaChart data={data} margin={{ left: -18, right: 8, top: 8 }}>
        {grid}
        <XAxis dataKey="t" tickFormatter={tFmt} {...axis} />
        <YAxis {...axis} unit=" %" />
        <Tooltip contentStyle={tooltipStyle} labelFormatter={(t) => fmtDuration(Number(t))}
          formatter={(v) => [`${v} % de la hauteur du corps`, "Amplitude de mouvement"]} />
        <Area type="monotone" dataKey="motion" stroke="var(--primary)" fill="var(--primary)" fillOpacity={0.15} strokeWidth={2} />
      </AreaChart>
    </ResponsiveContainer>
  );
}

export function PostureDonut({ seconds }: { seconds: Record<string, number> }) {
  const data = (["correct", "warning", "bad", "unknown"] as PostureLabel[])
    .map((k) => ({ key: k, name: POSTURE_LABELS[k], value: Math.round(seconds[k] || 0) }))
    .filter((d) => d.value > 0);
  if (!data.length) return <div className="muted small">Pas de données.</div>;
  return (
    <ResponsiveContainer width="100%" height={220}>
      <PieChart>
        <Pie data={data} dataKey="value" nameKey="name" innerRadius={55} outerRadius={85} paddingAngle={3} stroke="none">
          {data.map((d) => <Cell key={d.key} fill={POSTURE_COLORS[d.key]} />)}
        </Pie>
        <Tooltip contentStyle={tooltipStyle} formatter={(v) => fmtDuration(Number(v))} />
      </PieChart>
    </ResponsiveContainer>
  );
}
