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
import { TaskDetail } from "../components/TaskDetail";
import { TaskList } from "../components/TaskList";
import { Timeline } from "../components/Timeline";
import { useChannels } from "../hooks/useChannels";
import { useStartFocus } from "../hooks/useFocus";
import { useMe } from "../hooks/useMe";
import { useCompleteTask, useReorderTasks, useTasks } from "../hooks/useTasks";
import { useCreateTimeBlock, useDeleteTimeBlock, useTimeBlocks } from "../hooks/useTimeBlocks";
import type { Channel, ID, Task } from "../lib/types";

interface TodaySearch {
  task?: string;
  focus?: string;
}

export const Route = createFileRoute("/_authed/today")({
  validateSearch: (search): TodaySearch => ({
    task: typeof search.task === "string" ? search.task : undefined,
    focus: typeof search.focus === "string" ? search.focus : undefined,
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
  const startFocus = useStartFocus();
  const me = useMe();
  const blocksQuery = useTimeBlocks(date);
  const createBlock = useCreateTimeBlock();
  const deleteBlock = useDeleteTimeBlock();

  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 5 } }));

  const channelsById = useMemo<Record<ID, Channel>>(() => {
    const map: Record<ID, Channel> = {};
    for (const c of channelsQuery.data ?? []) map[c.id] = c;
    return map;
  }, [channelsQuery.data]);

  const tasks = tasksQuery.data ?? [];
  const backlogCount = backlogQuery.data?.length ?? 0;
  const channels = channelsQuery.data ?? [];

  const tasksById = useMemo<Record<ID, Task>>(() => {
    return Object.fromEntries(tasks.map((t) => [t.id, t]));
  }, [tasks]);

  const search = Route.useSearch();

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    if (!over) return;

    const overData = over.data.current as { kind?: string; slotStart?: Date } | undefined;
    if (overData?.kind === "timeline-slot" && overData.slotStart) {
      const start = overData.slotStart;
      const task = tasks.find((t) => t.id === String(active.id));
      const durationMinutes = task?.estimated_minutes ?? 30;
      const end = new Date(start.getTime() + durationMinutes * 60000);
      createBlock.mutate({
        task_id: String(active.id),
        start_at: start.toISOString(),
        end_at: end.toISOString(),
      });
      return;
    }

    // Otherwise it's a task-list reorder.
    if (active.id === over.id) return;
    const ids = tasks.map((t) => t.id);
    const oldIndex = ids.indexOf(String(active.id));
    const newIndex = ids.indexOf(String(over.id));
    if (oldIndex >= 0 && newIndex >= 0) {
      reorder.mutate({ ids: arrayMove(ids, oldIndex, newIndex), context: date });
    }
  };

  return (
    <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
      <AppShell
        sidebar={<Sidebar channels={channels} backlogCount={backlogCount} />}
        right={
          <Timeline
            date={date}
            workingHoursStart={me.data?.working_hours_start ?? "09:00:00"}
            workingHoursEnd={me.data?.working_hours_end ?? "17:00:00"}
            blocks={blocksQuery.data ?? []}
            tasksById={tasksById}
            channelsById={channelsById}
            onCreateAdHoc={(start) => {
              const title = window.prompt("Block name");
              if (!title) return;
              const end = new Date(start.getTime() + 30 * 60000);
              createBlock.mutate({ title, start_at: start.toISOString(), end_at: end.toISOString() });
            }}
            onDeleteBlock={(id) => deleteBlock.mutate(id)}
          />
        }
      >
        <header className="mb-6 flex items-baseline justify-between">
          <h1 className="text-2xl font-semibold">Today</h1>
          <p className="text-sm text-muted">{date}</p>
        </header>
        <TaskList
          tasks={tasks}
          channelsById={channelsById}
          onComplete={(id) => complete.mutate(id)}
          onOpen={(id) => navigate({ search: { ...search, task: id } })}
          onFocus={(id) => {
            startFocus.mutate({ task_id: id });
            navigate({ search: { ...search, focus: id } });
          }}
        />
      </AppShell>
      {search.task && (
        <TaskDetail taskId={search.task} onClose={() => navigate({ search: {} })} />
      )}
    </DndContext>
  );
}
