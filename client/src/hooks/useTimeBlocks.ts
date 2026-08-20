import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { timeBlocksApi } from "../lib/api/time-blocks";
import type { ID, IsoDate, TimeBlock } from "../lib/types";

export const timeBlockKeys = {
  all: ["time-blocks"] as const,
  list: (date: IsoDate) => ["time-blocks", "list", date] as const,
};

export function useTimeBlocks(date: IsoDate) {
  return useQuery<TimeBlock[], Error>({
    queryKey: timeBlockKeys.list(date),
    queryFn: () => {
      const [y, m, d] = date.split("-").map(Number);
      const from = new Date(y, m - 1, d);
      const to = new Date(y, m - 1, d + 1);
      return timeBlocksApi.list(from.toISOString(), to.toISOString());
    },
  });
}

const invalidateAll = (qc: ReturnType<typeof useQueryClient>) =>
  qc.invalidateQueries({ queryKey: timeBlockKeys.all });

export function useCreateTimeBlock() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: timeBlocksApi.create, onSuccess: () => invalidateAll(qc) });
}

export function usePatchTimeBlock() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: ID; data: Parameters<typeof timeBlocksApi.patch>[1] }) =>
      timeBlocksApi.patch(id, data),
    onSuccess: () => invalidateAll(qc),
  });
}

export function useDeleteTimeBlock() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: (id: ID) => timeBlocksApi.delete(id), onSuccess: () => invalidateAll(qc) });
}
