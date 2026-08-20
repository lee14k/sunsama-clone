import { useEffect, useState } from "react";
import type { FocusSession, ID } from "../lib/types";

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

  useEffect(() => {
    if (!active) {
      document.title = "sunsama-clone";
      return;
    }
    const startedAt = new Date(active.started_at).getTime();
    const elapsedSec = Math.max(0, Math.floor((now - startedAt) / 1000));
    document.title = `${format(elapsedSec)} · ${taskTitle ?? "Focusing"}`;
  }, [active, now, taskTitle]);

  if (!active) return null;

  const startedAt = new Date(active.started_at).getTime();
  const elapsedSec = Math.max(0, Math.floor((now - startedAt) / 1000));
  const targetSec = active.target_minutes ? active.target_minutes * 60 : null;
  const display = targetSec != null ? format(Math.max(0, targetSec - elapsedSec)) : format(elapsedSec);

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
