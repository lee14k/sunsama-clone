import { api } from "../api";
import type { FocusSession, ID } from "../types";

export const focusApi = {
  active: () => api<FocusSession | null>("/api/v1/focus/active"),
  start: (task_id: ID, target_minutes?: number) =>
    api<FocusSession>("/api/v1/focus/start", { method: "POST", body: JSON.stringify({ task_id, target_minutes }) }),
  stop: () => api<FocusSession | null>("/api/v1/focus/stop", { method: "POST" }),
  pause: () => api<FocusSession | null>("/api/v1/focus/pause", { method: "POST" }),
  sessionsForTask: (task_id: ID) => api<FocusSession[]>(`/api/v1/focus/sessions?task_id=${task_id}`),
  discard: (id: ID) => api<void>(`/api/v1/focus/sessions/${id}`, { method: "DELETE" }),
};
