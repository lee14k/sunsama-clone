import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useMemo } from "react";
import { AppShell } from "../components/AppShell";
import { Sidebar } from "../components/Sidebar";
import { TaskDetail } from "../components/TaskDetail";
import { TaskList } from "../components/TaskList";
import { useChannels } from "../hooks/useChannels";
import { useCompleteTask, useReorderTasks, useTasks } from "../hooks/useTasks";
import type { Channel, ID } from "../lib/types";

interface TodaySearch {
  task?: string;
}

export const Route = createFileRoute("/_authed/today")({
  validateSearch: (search): TodaySearch => ({
    task: typeof search.task === "string" ? search.task : undefined,
  }),
  component: TodayPage,
});

function todayISO(): string {
  // toISOString() returns UTC, which causes off-by-one near midnight in non-UTC
  // timezones. en-CA's local-date format is "YYYY-MM-DD" which we can use directly.
  return new Date().toLocaleDateString("en-CA");
}

function TodayPage() {
  const navigate = useNavigate({ from: "/today" });
  const date = todayISO();
  const tasksQuery = useTasks({ kind: "date", date });
  const backlogQuery = useTasks({ kind: "backlog" });
  const channelsQuery = useChannels();
  const complete = useCompleteTask();
  const reorder = useReorderTasks();

  const channelsById = useMemo<Record<ID, Channel>>(() => {
    const map: Record<ID, Channel> = {};
    for (const c of channelsQuery.data ?? []) map[c.id] = c;
    return map;
  }, [channelsQuery.data]);

  const tasks = tasksQuery.data ?? [];
  const backlogCount = backlogQuery.data?.length ?? 0;
  const channels = channelsQuery.data ?? [];

  const search = Route.useSearch();

  return (
    <>
      <AppShell sidebar={<Sidebar channels={channels} backlogCount={backlogCount} />}>
        <header className="mb-6 flex items-baseline justify-between">
          <h1 className="text-2xl font-semibold">Today</h1>
          <p className="text-sm text-muted">{date}</p>
        </header>
        <TaskList
          tasks={tasks}
          channelsById={channelsById}
          onComplete={(id) => complete.mutate(id)}
          onOpen={(id) => navigate({ search: { task: id } })}
          onReorder={(ids) => reorder.mutate({ ids, context: date })}
        />
      </AppShell>
      {search.task && (
        <TaskDetail taskId={search.task} onClose={() => navigate({ search: {} })} />
      )}
    </>
  );
}
