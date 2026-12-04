import type {
  AnalysisStatus, ConfigResponse, Health, Overview, Recommendations, SessionDetail,
  SessionSummary, UploadResult,
} from "../types";

export class ApiError extends Error {}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, init);
  } catch {
    throw new ApiError("Impossible de joindre le serveur. Le backend est-il lancé (python scripts/run_backend.py) ?");
  }
  if (!res.ok) {
    let detail = `Erreur ${res.status}`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") detail = body.detail;
      else if (Array.isArray(body.detail)) {
        detail = body.detail.map((e: any) => `${(e.loc || []).slice(1).join(".")} : ${e.msg}`).join(" ; ");
      }
    } catch { /* corps non JSON */ }
    throw new ApiError(detail);
  }
  return res.json() as Promise<T>;
}

const json = (method: string, body?: unknown): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: body === undefined ? undefined : JSON.stringify(body),
});

export const api = {
  health: () => request<Health>("/api/health"),
  status: () => request<AnalysisStatus>("/api/analysis/status"),
  start: (body: { source: "webcam" | "video"; webcam_index?: number; video_id?: string; video_name?: string; consent_recording: boolean }) =>
    request<{ session_id: number }>("/api/analysis/start", json("POST", body)),
  stop: () => request<{ session_id: number | null }>("/api/analysis/stop", json("POST")),
  upload: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<UploadResult>("/api/videos/upload", { method: "POST", body: form });
  },
  overview: () => request<Overview>("/api/stats/overview"),
  sessions: () => request<SessionSummary[]>("/api/sessions"),
  session: (id: number) => request<SessionDetail>(`/api/sessions/${id}`),
  deleteSession: (id: number) => request<{ deleted: number }>(`/api/sessions/${id}`, json("DELETE")),
  recommendations: () => request<Recommendations>("/api/recommendations"),
  getConfig: () => request<ConfigResponse>("/api/config"),
  putConfig: (config: unknown) => request<ConfigResponse>("/api/config", json("PUT", config)),
  resetConfig: () => request<ConfigResponse>("/api/config", json("DELETE")),
  reportUrl: (id: number) => `/api/sessions/${id}/report.pdf`,
  recordingUrl: (id: number) => `/api/sessions/${id}/recording`,
  streamUrl: (nonce: number) => `/api/stream?n=${nonce}`,
};
