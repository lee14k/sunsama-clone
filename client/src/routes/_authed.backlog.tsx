import {
  DndContext,
  PointerSensor,
  closestCenter,
  useSensor,
  useSensors,
  type DragEndEvent,
} from "@dnd-kit/core";
import { arrayMove } from "@dnd-kit/sortable";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useMemo } from "react";
import { AppShell } from "../components/AppShell";
import { Sidebar } from "../components/Sidebar";
import { TaskList } from "../components/TaskList";
import { TaskDetail } from "../components/TaskDetail";
import { useChannels } from "../hooks/useChannels";
import { useCompleteTask, useReorderTasks, useTasks } from "../hooks/useTasks";
import type { Channel, ID } from "../lib/types";

interface BacklogSearch {
  task?: string;
  channel?: string;
}

export const Route = createFileRoute("/_authed/backlog")({
  validateSearch: (search): BacklogSearch => ({
    task: typeof search.task === "string" ? search.task : undefined,
    channel: typeof search.channel === "string" ? search.channel : undefined,
  }),
  component: BacklogPage,
});

function BacklogPage() {
  const navigate = useNavigate({ from: "/backlog" });
  const search = Route.useSearch();
  const tasksQuery = useTasks({ kind: "backlog", channelId: search.channel });
  const channelsQuery = useChannels();
  const complete = useCompleteTask();
  const reorder = useReorderTasks();
  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 5 } }));

  const channelsById = useMemo<Record<ID, Channel>>(() => {
    const map: Record<ID, Channel> = {};
    for (const c of channelsQuery.data ?? []) map[c.id] = c;
    return map;
  }, [channelsQuery.data]);

  const tasks = tasksQuery.data ?? [];
  const channels = channelsQuery.data ?? [];

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    if (!over || active.id === over.id) return;
    const ids = tasks.map((t) => t.id);
    const oldIndex = ids.indexOf(String(active.id));
    const newIndex = ids.indexOf(String(over.id));
    if (oldIndex >= 0 && newIndex >= 0) {
      reorder.mutate({ ids: arrayMove(ids, oldIndex, newIndex), context: "backlog" });
    }
  };

  return (
    <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
      <AppShell sidebar={<Sidebar channels={channels} backlogCount={tasks.length} />}>
        <header className="mb-6 flex items-baseline justify-between">
          <h1 className="text-2xl font-semibold">Backlog</h1>
          <select
            value={search.channel ?? ""}
            onChange={(e) => navigate({ search: { channel: e.target.value || undefined, task: search.task } })}
            className="rounded border border-border bg-bg px-2 py-1 text-sm"
          >
            <option value="">All channels</option>
            {channels.map((c) => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </select>
        </header>
        <TaskList
          tasks={tasks}
          channelsById={channelsById}
          onComplete={(id) => complete.mutate(id)}
          onOpen={(id) => navigate({ search: { ...search, task: id } })}
        />
      </AppShell>
      {search.task && (
        <TaskDetail
          taskId={search.task}
          onClose={() => navigate({ search: { channel: search.channel } })}
        />
      )}
    </DndContext>
  );
}
