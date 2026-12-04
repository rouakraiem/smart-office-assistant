export type PostureLabel = "correct" | "warning" | "bad" | "unknown";
export type Severity = "info" | "warning" | "critical";

export interface PersonLive {
  track_id: number;
  posture: PostureLabel;
  view: string | null;
  issues: string[];
  metrics: Record<string, number | null>;
  score: number | null;
  score_components: Record<string, number | null>;
  posture_state: "sitting" | "standing" | "unknown";
  motion: number | null;
  is_idle: boolean;
  low_motion_seconds: number;
  continuous_sitting_seconds: number;
}

export interface AlertItem {
  id: number;
  track_id: number;
  t: number;
  rule_id: string;
  category: string;
  severity: Severity;
  title: string;
  message: string;
  session_id?: number;
  created_at?: string;
}

export interface AnalysisStatus {
  state: "idle" | "running" | "finished" | "error";
  session_id: number | null;
  source: string;
  elapsed_s: number;
  fps: number;
  progress: number | null;
  error: string | null;
  persons: PersonLive[];
  alerts: AlertItem[];
}

export interface Health { ok: boolean; issues: string[] }

export interface SessionSummary {
  id: number;
  started_at: string;
  ended_at: string | null;
  source_type: string;
  source_name: string;
  status: string;
  error: string | null;
  duration_s: number;
  avg_score: number | null;
  person_count: number;
  alert_count: number;
  sitting_s: number;
  standing_s: number;
  idle_s: number;
  active_s: number;
  label_seconds: Record<string, number>;
  consent_recording: boolean;
  has_recording: boolean;
}

export interface PersonSummary {
  track_id: number;
  avg_score: number | null;
  label_seconds: Record<string, number>;
  sitting_s: number;
  standing_s: number;
  idle_s: number;
  active_s: number;
  tracked_s: number;
  max_continuous_sitting_s: number;
  alert_count: number;
}

export interface TimelinePoint {
  track_id: number;
  t: number;
  label: PostureLabel;
  score: number | null;
  motion: number | null;
  posture_state: string;
}

export interface SessionEvent {
  track_id: number;
  t: number;
  kind: "posture" | "activity";
  from_value: string;
  to_value: string;
}

export interface SessionDetail extends SessionSummary {
  persons: PersonSummary[];
  timeline: TimelinePoint[];
  events: SessionEvent[];
  alerts: AlertItem[];
}

export interface Overview {
  sessions_count: number;
  avg_score: number | null;
  total_active_s: number;
  total_alerts: number;
  posture_distribution: Record<string, number>;
  score_trend: { session_id: number; started_at: string; avg_score: number }[];
  posture_trend: { session_id: number; started_at: string; correct_pct: number; warning_pct: number; bad_pct: number }[];
}

export interface RuleStat {
  rule_id: string;
  category: string;
  title: string;
  message: string;
  count: number;
  last_at: string;
  severity: Severity;
}

export interface Recommendations { by_rule: RuleStat[]; history: AlertItem[] }

export interface Threshold { ok: number; warning: number }
export interface AppConfig {
  posture_thresholds: Record<string, Threshold>;
  activity: Record<string, number>;
  scoring: Record<string, any>;
  recommendations: Record<string, number>;
  alerts: Record<string, number>;
  [key: string]: any;
}
export interface ConfigResponse { config: AppConfig; customized: boolean }

export interface UploadResult { video_id: string; filename: string; fps: number; frames: number; width: number; height: number }
