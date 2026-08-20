import type { Task } from "../lib/types";

interface TaskRowProps {
  task: Task;
  channelColor: string | null;
  onComplete: (id: string) => void;
  onOpen: (id: string) => void;
  onFocus?: (id: string) => void;
  dragHandleProps?: Record<string, unknown>;
}

function formatEstimate(minutes: number | null): string {
  if (minutes == null) return "";
  if (minutes < 60) return `${minutes}m`;
  const hours = Math.floor(minutes / 60);
  const mins = minutes % 60;
  return mins ? `${hours}h ${mins}m` : `${hours}h`;
}

export function TaskRow({ task, channelColor, onComplete, onOpen, onFocus, dragHandleProps }: TaskRowProps) {
  const completed = task.completed_at !== null;
  return (
    <div className="group flex items-center gap-3 rounded-md border border-border bg-surface px-3 py-2 hover:border-ink/20">
      <button
        type="button"
        aria-label="drag handle"
        className="cursor-grab text-muted opacity-0 group-hover:opacity-100"
        {...dragHandleProps}
      >
        ⋮⋮
      </button>
      <input
        type="checkbox"
        checked={completed}
        onChange={() => onComplete(task.id)}
        className="h-4 w-4 cursor-pointer"
        aria-label="Toggle complete"
      />
      {channelColor && (
        <span
          aria-hidden
          className="h-3 w-3 shrink-0 rounded-full"
          style={{ backgroundColor: channelColor }}
        />
      )}
      <button
        type="button"
        onClick={() => onOpen(task.id)}
        className={`flex-1 truncate text-left ${completed ? "text-muted line-through" : "text-ink"}`}
      >
        {task.title}
      </button>
      {onFocus && (
        <button
          type="button"
          onClick={() => onFocus(task.id)}
          className="opacity-0 group-hover:opacity-100 text-muted hover:text-ink"
          aria-label="Start focus"
        >
          ▶
        </button>
      )}
      {task.estimated_minutes !== null && (
        <span className="font-mono text-xs text-muted">{formatEstimate(task.estimated_minutes)}</span>
      )}
    </div>
  );
}
