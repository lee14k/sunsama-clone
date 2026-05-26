import { useEffect, useState } from "react";
import { useArchiveTask, usePatchTask, useTaskDetail, taskKeys } from "../hooks/useTasks";
import { useChannels } from "../hooks/useChannels";
import { subtasksApi } from "../lib/api/subtasks";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import type { ID } from "../lib/types";

interface TaskDetailProps {
  taskId: ID;
  onClose: () => void;
}

export function TaskDetail({ taskId, onClose }: TaskDetailProps) {
  const qc = useQueryClient();
  const { data, isLoading } = useTaskDetail(taskId);
  const channels = useChannels();
  const patchTask = usePatchTask();
  const archive = useArchiveTask();

  const [title, setTitle] = useState("");
  const [notes, setNotes] = useState("");
  const [estimate, setEstimate] = useState<string>("");
  const [channelId, setChannelId] = useState<string>("");

  useEffect(() => {
    if (!data) return;
    setTitle(data.title);
    setNotes(data.notes);
    setEstimate(data.estimated_minutes?.toString() ?? "");
    setChannelId(data.channel_id ?? "");
  }, [data]);

  const createSubtask = useMutation({
    mutationFn: (t: string) => subtasksApi.create(taskId, t),
    onSuccess: () => qc.invalidateQueries({ queryKey: taskKeys.detail(taskId) }),
  });
  const patchSubtask = useMutation({
    mutationFn: ({ id, data }: { id: ID; data: Parameters<typeof subtasksApi.patch>[1] }) => subtasksApi.patch(id, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: taskKeys.detail(taskId) }),
  });
  const deleteSubtask = useMutation({
    mutationFn: (id: ID) => subtasksApi.delete(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: taskKeys.detail(taskId) }),
  });

  const save = () => {
    patchTask.mutate({
      id: taskId,
      data: {
        title,
        notes,
        estimated_minutes: estimate === "" ? null : Number(estimate),
        channel_id: channelId === "" ? null : channelId,
      },
    });
  };

  return (
    <aside className="fixed right-0 top-0 z-30 flex h-full w-full max-w-md flex-col gap-4 overflow-y-auto border-l border-border bg-surface p-6 shadow-xl">
      <div className="flex items-center justify-between">
        <button onClick={onClose} className="text-sm text-muted hover:text-ink">Close</button>
        <button
          onClick={() => { archive.mutate(taskId); onClose(); }}
          className="text-sm text-muted hover:text-red-600"
        >
          Archive
        </button>
      </div>

      {isLoading || !data ? (
        <p className="text-sm text-muted">Loading…</p>
      ) : (
        <>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            onBlur={save}
            className="w-full border-b border-border bg-transparent pb-2 text-xl font-semibold focus:outline-none"
            placeholder="Title"
          />

          <div className="flex items-center gap-3 text-sm">
            <label className="text-muted">Channel</label>
            <select
              value={channelId}
              onChange={(e) => setChannelId(e.target.value)}
              onBlur={save}
              className="rounded border border-border bg-bg px-2 py-1"
            >
              <option value="">(none)</option>
              {channels.data?.map((c) => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </select>
            <label className="ml-auto text-muted">Estimate (min)</label>
            <input
              type="number"
              min="0"
              value={estimate}
              onChange={(e) => setEstimate(e.target.value)}
              onBlur={save}
              className="w-20 rounded border border-border bg-bg px-2 py-1"
            />
          </div>

          <div>
            <label className="text-xs font-semibold uppercase tracking-wide text-muted">Notes</label>
            <textarea
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              onBlur={save}
              className="mt-1 h-32 w-full rounded border border-border bg-bg p-2 text-sm"
              placeholder="Markdown supported"
            />
          </div>

          <div>
            <div className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">Subtasks</div>
            <ul className="flex flex-col gap-1">
              {data.subtasks.map((s) => (
                <li key={s.id} className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={s.completed}
                    onChange={() => patchSubtask.mutate({ id: s.id, data: { completed: !s.completed } })}
                  />
                  <span className={s.completed ? "flex-1 text-muted line-through" : "flex-1"}>{s.title}</span>
                  <button
                    type="button"
                    onClick={() => deleteSubtask.mutate(s.id)}
                    className="text-xs text-muted hover:text-red-600"
                  >
                    ×
                  </button>
                </li>
              ))}
            </ul>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const input = e.currentTarget.elements.namedItem("title") as HTMLInputElement;
                if (input.value.trim()) {
                  createSubtask.mutate(input.value.trim());
                  input.value = "";
                }
              }}
              className="mt-2"
            >
              <input name="title" placeholder="Add subtask" className="w-full rounded border border-border bg-bg px-2 py-1 text-sm" />
            </form>
          </div>
        </>
      )}
    </aside>
  );
}
