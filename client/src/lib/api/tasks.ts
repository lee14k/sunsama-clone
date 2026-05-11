import { api } from "../api";
import type { ID, IsoDate, Task, TaskDetail, TaskListContext } from "../types";

export const tasksApi = {
  list: (ctx: TaskListContext) => {
    if (ctx.kind === "backlog") {
      const params = new URLSearchParams({ backlog: "1" });
      if (ctx.channelId) params.set("channel_id", ctx.channelId);
      return api<Task[]>(`/api/v1/tasks?${params}`);
    }
    return api<Task[]>(`/api/v1/tasks?date=${ctx.date}`);
  },
  get: (id: ID) => api<TaskDetail>(`/api/v1/tasks/${id}`),
  create: (data: { title: string; notes?: string; channel_id?: ID | null; estimated_minutes?: number | null; planned_date?: IsoDate | "today" | "backlog" | null }) =>
    api<Task>("/api/v1/tasks", { method: "POST", body: JSON.stringify(data) }),
  patch: (id: ID, data: Partial<{ title: string; notes: string; channel_id: ID | null; estimated_minutes: number | null }>) =>
    api<Task>(`/api/v1/tasks/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  complete: (id: ID) =>
    api<Task>(`/api/v1/tasks/${id}/complete`, { method: "POST" }),
  archive: (id: ID) =>
    api<Task>(`/api/v1/tasks/${id}/archive`, { method: "POST" }),
  move: (id: ID, data: { planned_date: IsoDate | "backlog" | null; position?: string }) =>
    api<Task>(`/api/v1/tasks/${id}/move`, { method: "POST", body: JSON.stringify(data) }),
  reorder: (ids: ID[], context: IsoDate | "backlog") =>
    api<void>(`/api/v1/tasks/reorder`, { method: "POST", body: JSON.stringify({ ids, context_date: context }) }),
};
