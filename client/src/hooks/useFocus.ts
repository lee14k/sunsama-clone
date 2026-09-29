import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { focusApi } from "../lib/api/focus";
import type { FocusSession, ID } from "../lib/types";
import { taskKeys } from "./useTasks";

export const focusKeys = {
  active: ["focus", "active"] as const,
  forTask: (id: ID) => ["focus", "task", id] as const,
};

export function useActiveFocus() {
  return useQuery<FocusSession | null, Error>({
    queryKey: focusKeys.active,
    queryFn: focusApi.active,
    refetchInterval: 30_000,  // tick every 30s so cross-tab/server changes show up
  });
}

const invalidate = (qc: ReturnType<typeof useQueryClient>) => {
  qc.invalidateQueries({ queryKey: focusKeys.active });
  qc.invalidateQueries({ queryKey: taskKeys.all });  // focus stats may affect task views
};

export function useStartFocus() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ task_id, target_minutes }: { task_id: ID; target_minutes?: number }) =>
      focusApi.start(task_id, target_minutes),
    onSuccess: () => invalidate(qc),
  });
}

export function useStopFocus() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: focusApi.stop, onSuccess: () => invalidate(qc) });
}

export function usePauseFocus() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: focusApi.pause, onSuccess: () => invalidate(qc) });
}

export function useDiscardFocus() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: ID) => focusApi.discard(id),
    onSuccess: () => invalidate(qc),
  });
}
