import type { FocusSession } from "../lib/types";

interface OrphanPromptProps {
  session: FocusSession;
  taskTitle: string | null;
  onSave: () => void;
  onDiscard: () => void;
}

/**
 * Determines if a session is orphaned at the moment of first observation.
 * A session is considered orphaned if it was started more than 5 minutes ago.
 * @param startedAt ISO string of session start time
 * @param observedAtMs Millisecond timestamp of first observation
 * @returns true if session started > 5 minutes before observation
 */
export function isOrphanedAtObservation(startedAt: string, observedAtMs: number): boolean {
  const startMs = new Date(startedAt).getTime();
  return observedAtMs - startMs > 5 * 60 * 1000;
}

function formatMinutes(seconds: number): string {
  const mins = Math.round(seconds / 60);
  if (mins < 60) return `${mins}m`;
  return `${Math.floor(mins / 60)}h ${mins % 60}m`;
}

export function OrphanPrompt({ session, taskTitle, onSave, onDiscard }: OrphanPromptProps) {
  const ageSeconds = Math.max(0, Math.floor((Date.now() - new Date(session.started_at).getTime()) / 1000));
  return (
    <div className="fixed bottom-4 left-4 z-40 max-w-md rounded-lg border border-border bg-surface p-4 shadow-xl">
      <p className="text-sm font-semibold">
        You had a focus session running on "{taskTitle ?? "a task"}".
      </p>
      <p className="mt-1 text-xs text-muted">
        Started {formatMinutes(ageSeconds)} ago.
      </p>
      <div className="mt-3 flex gap-2">
        <button
          type="button"
          onClick={onSave}
          className="rounded bg-ink px-3 py-1 text-sm font-medium text-bg"
        >
          Save session
        </button>
        <button
          type="button"
          onClick={onDiscard}
          className="rounded border border-border px-3 py-1 text-sm hover:bg-bg"
        >
          Discard
        </button>
      </div>
    </div>
  );
}
