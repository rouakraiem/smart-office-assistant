import type { PostureLabel, Severity } from "./types";

export function fmtDuration(seconds: number | null | undefined): string {
  const s = Math.round(seconds ?? 0);
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  if (h) return `${h} h ${String(m).padStart(2, "0")} min`;
  if (m) return `${m} min ${String(sec).padStart(2, "0")} s`;
  return `${sec} s`;
}

export function fmtDate(iso: string | null | undefined): string {
  if (!iso) return "-";
  const d = new Date(iso);
  return isNaN(d.getTime()) ? iso : d.toLocaleString("fr-FR", { dateStyle: "short", timeStyle: "short" });
}

export const POSTURE_LABELS: Record<PostureLabel, string> = {
  correct: "Correcte", warning: "Attention", bad: "Mauvaise", unknown: "Non mesurée",
};
export const POSTURE_COLORS: Record<PostureLabel, string> = {
  correct: "#06B6D4", warning: "#D946EF", bad: "#F43F5E", unknown: "#94A3B8",
};
export const SEVERITY_LABELS: Record<Severity, string> = { info: "Info", warning: "Attention", critical: "Critique" };
export const ISSUE_LABELS: Record<string, string> = {
  trunk_angle: "Buste incliné", head_forward_angle: "Tête avancée",
  shoulder_tilt: "Épaules inégales", head_tilt: "Tête inclinée",
};
export const METRIC_LABELS: Record<string, string> = {
  trunk_angle: "Buste", head_forward_angle: "Tête / cou", shoulder_tilt: "Épaules", head_tilt: "Inclinaison tête",
};
export const COMPONENT_LABELS: Record<string, string> = {
  posture_quality: "Qualité posturale", bad_duration: "Durée des écarts", sedentary: "Sédentarité", movement: "Mouvement",
};
export const CATEGORY_LABELS: Record<string, string> = {
  posture: "Posture", break: "Pause", activity: "Activité", score: "Score",
};
export const STATE_LABELS: Record<string, string> = { sitting: "Assis", standing: "Debout", unknown: "Inconnu" };

export const scoreColor = (s: number | null) =>
  s === null ? "var(--muted)" : s >= 75 ? "#06B6D4" : s >= 50 ? "#D946EF" : "#F43F5E";
