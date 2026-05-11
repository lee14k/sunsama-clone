import { api } from "../api";
import type { Channel, ID } from "../types";

export const channelsApi = {
  list: () => api<Channel[]>("/api/v1/channels"),
  create: (data: { name: string; color: string }) =>
    api<Channel>("/api/v1/channels", { method: "POST", body: JSON.stringify(data) }),
  update: (id: ID, data: Partial<{ name: string; color: string; archived: boolean }>) =>
    api<Channel>(`/api/v1/channels/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  reorder: (ids: ID[]) =>
    api<void>("/api/v1/channels/reorder", { method: "POST", body: JSON.stringify({ ids }) }),
};
