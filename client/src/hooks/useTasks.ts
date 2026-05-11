import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { tasksApi } from "../lib/api/tasks";
import type { ID, IsoDate, Task, TaskDetail, TaskListContext } from "../lib/types";

export const taskKeys = {
  all: ["tasks"] as const,
  list: (ctx: TaskListContext) => ["tasks", "list", ctx] as const,
  detail: (id: ID) => ["tasks", "detail", id] as const,
};

export function useTasks(ctx: TaskListContext) {
  return useQuery<Task[], Error>({
    queryKey: taskKeys.list(ctx),
    queryFn: () => tasksApi.list(ctx),
  });
}

export function useTaskDetail(id: ID | null) {
  return useQuery<TaskDetail, Error>({
    queryKey: id ? taskKeys.detail(id) : ["tasks", "detail", null],
    queryFn: () => tasksApi.get(id!),
    enabled: id !== null,
  });
}

const invalidateAll = (qc: ReturnType<typeof useQueryClient>) => qc.invalidateQueries({ queryKey: taskKeys.all });

export function useCreateTask() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: tasksApi.create, onSuccess: () => invalidateAll(qc) });
}

export function usePatchTask() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: ID; data: Parameters<typeof tasksApi.patch>[1] }) => tasksApi.patch(id, data),
    onSuccess: () => invalidateAll(qc),
  });
}

export function useCompleteTask() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: (id: ID) => tasksApi.complete(id), onSuccess: () => invalidateAll(qc) });
}

export function useArchiveTask() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: (id: ID) => tasksApi.archive(id), onSuccess: () => invalidateAll(qc) });
}

export function useMoveTask() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, planned_date, position }: { id: ID; planned_date: IsoDate | "backlog" | null; position?: string }) =>
      tasksApi.move(id, { planned_date, position }),
    onSuccess: () => invalidateAll(qc),
  });
}

export function useReorderTasks() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ ids, context }: { ids: ID[]; context: IsoDate | "backlog" }) => tasksApi.reorder(ids, context),
    onSuccess: () => invalidateAll(qc),
  });
}
