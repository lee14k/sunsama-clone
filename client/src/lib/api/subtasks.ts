import { api } from "../api";
import type { ID, Subtask } from "../types";

export const subtasksApi = {
  create: (taskId: ID, title: string) =>
    api<Subtask>(`/api/v1/tasks/${taskId}/subtasks`, { method: "POST", body: JSON.stringify({ title }) }),
  patch: (id: ID, data: Partial<{ title: string; completed: boolean; position: string }>) =>
    api<Subtask>(`/api/v1/subtasks/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  delete: (id: ID) =>
    api<void>(`/api/v1/subtasks/${id}`, { method: "DELETE" }),
  reorder: (taskId: ID, ids: ID[]) =>
    api<void>(`/api/v1/tasks/${taskId}/subtasks/reorder`, { method: "POST", body: JSON.stringify({ ids }) }),
};
