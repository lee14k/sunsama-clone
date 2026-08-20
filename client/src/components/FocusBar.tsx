import { useEffect, useState, useRef } from "react";
import type { FocusSession, ID } from "../lib/types";
import { useActiveFocus, useStopFocus, usePauseFocus } from "../hooks/useFocus";
import { useTaskDetail } from "../hooks/useTasks";
import { OrphanPrompt, isOrphanedAtObservation } from "./OrphanPrompt";

interface FocusBarProps {
  active: FocusSession | null;
  taskTitle: string | null;
  onStop: () => void;
  onPause: () => void;
  onOpenTask: (taskId: ID) => void;
}

function format(seconds: number): string {
  const mm = Math.floor(seconds / 60).toString().padStart(2, "0");
  const ss = (seconds % 60).toString().padStart(2, "0");
  return `${mm}:${ss}`;
}

export function FocusBar({ active, taskTitle, onStop, onPause, onOpenTask }: FocusBarProps) {
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    if (!active) return;
    const id = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, [active]);

  // Hoist display calculation to ensure title and bar use the same value
  const startedAt = active ? new Date(active.started_at).getTime() : 0;
  const elapsedSec = active ? Math.max(0, Math.floor((now - startedAt) / 1000)) : 0;
  const targetSec = active?.target_minutes ? active.target_minutes * 60 : null;
  const display = active && targetSec != null ? format(Math.max(0, targetSec - elapsedSec)) : active ? format(elapsedSec) : "";

  useEffect(() => {
    if (!active) {
      document.title = "sunsama-clone";
      return;
    }
    document.title = `${display} · ${taskTitle ?? "Focusing"}`;
  }, [active, display, taskTitle]);

  if (!active) return null;

  return (
    <div className="fixed bottom-0 left-0 right-0 z-30 flex items-center gap-4 border-t border-border bg-ink px-6 py-3 text-bg">
      <button
        type="button"
        onClick={() => onOpenTask(active.task_id)}
        className="flex-1 truncate text-left font-medium"
      >
        {taskTitle ?? "Focusing"}
      </button>
      <span className="font-mono text-lg tabular-nums">{display}</span>
      <button type="button" onClick={onPause} className="rounded px-3 py-1 text-sm hover:bg-bg/10">
        Pause
      </button>
      <button type="button" onClick={onStop} className="rounded px-3 py-1 text-sm hover:bg-bg/10">
        Stop
      </button>
    </div>
  );
}

export function FocusBarContainer() {
  const active = useActiveFocus();
  const stop = useStopFocus();
  const pause = usePauseFocus();
  const taskQuery = useTaskDetail(active.data?.task_id ?? null);

  // Track which sessions were orphaned at observation time (first render with that session id).
  // Once a verdict is recorded for a session id, it never changes for that page load.
  const orphanVerdictRef = useRef<Map<string, boolean>>(new Map());

  // Orphan status: only prompt if orphaned at first observation, and not yet dismissed by user.
  const [dismissedOrphan, setDismissedOrphan] = useState<string | null>(null);
  const session = active.data ?? null;

  let isOrphanCandidate = false;
  if (session !== null && dismissedOrphan !== session.id) {
    // First time seeing this session id?
    if (!orphanVerdictRef.current.has(session.id)) {
      // Evaluate at observation time
      orphanVerdictRef.current.set(session.id, isOrphanedAtObservation(session.started_at, Date.now()));
    }
    // Use the stored verdict
    isOrphanCandidate = orphanVerdictRef.current.get(session.id) ?? false;
  }

  const onOpenTask = (taskId: string) => {
    window.location.search = `?task=${taskId}`;
  };

  return (
    <>
      {!isOrphanCandidate && (
        <FocusBar
          active={session}
          taskTitle={taskQuery.data?.title ?? null}
          onStop={() => stop.mutate()}
          onPause={() => pause.mutate()}
          onOpenTask={onOpenTask}
        />
      )}
      {isOrphanCandidate && session && (
        <OrphanPrompt
          session={session}
          taskTitle={taskQuery.data?.title ?? null}
          onSave={() => {
            stop.mutate();
            setDismissedOrphan(session.id);
          }}
          onDiscard={() => {
            stop.mutate();  // server doesn't have a discard endpoint — stop and let the user delete the row manually if desired
            setDismissedOrphan(session.id);
          }}
        />
      )}
    </>
  );
}
