import { api } from "../api";
import type { ID, IsoTimestamp, TimeBlock } from "../types";

export const timeBlocksApi = {
  list: (fromIso: IsoTimestamp, toIso: IsoTimestamp) =>
    api<TimeBlock[]>(`/api/v1/time-blocks?from=${encodeURIComponent(fromIso)}&to=${encodeURIComponent(toIso)}`),
  create: (data: { task_id?: ID | null; title?: string | null; start_at: IsoTimestamp; end_at: IsoTimestamp }) =>
    api<TimeBlock>("/api/v1/time-blocks", { method: "POST", body: JSON.stringify(data) }),
  patch: (id: ID, data: Partial<{ task_id: ID | null; title: string | null; start_at: IsoTimestamp; end_at: IsoTimestamp }>) =>
    api<TimeBlock>(`/api/v1/time-blocks/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  delete: (id: ID) => api<void>(`/api/v1/time-blocks/${id}`, { method: "DELETE" }),
};
