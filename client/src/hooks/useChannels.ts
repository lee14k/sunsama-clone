import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { channelsApi } from "../lib/api/channels";
import type { Channel, ID } from "../lib/types";

export const channelKeys = {
  all: ["channels"] as const,
};

export function useChannels() {
  return useQuery<Channel[], Error>({
    queryKey: channelKeys.all,
    queryFn: channelsApi.list,
  });
}

export function useCreateChannel() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { name: string; color: string }) => channelsApi.create(data),
    onSuccess: () => qc.invalidateQueries({ queryKey: channelKeys.all }),
  });
}

export function useUpdateChannel() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: ID; data: Partial<{ name: string; color: string; archived: boolean }> }) =>
      channelsApi.update(id, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: channelKeys.all }),
  });
}

export function useReorderChannels() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (ids: ID[]) => channelsApi.reorder(ids),
    onSuccess: () => qc.invalidateQueries({ queryKey: channelKeys.all }),
  });
}
