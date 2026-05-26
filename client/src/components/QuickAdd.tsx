import { Command } from "cmdk";
import { useEffect, useState } from "react";
import { useCreateTask } from "../hooks/useTasks";
import { useChannels } from "../hooks/useChannels";

export function QuickAdd() {
  const [open, setOpen] = useState(false);
  const [value, setValue] = useState("");
  const create = useCreateTask();
  const channels = useChannels();

  useEffect(() => {
    function handler(e: KeyboardEvent) {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setOpen((o) => !o);
      } else if (e.key === "Escape") {
        setOpen(false);
      }
    }
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, []);

  const submit = (channelId: string | null) => {
    if (!value.trim()) return;
    create.mutate({ title: value.trim(), channel_id: channelId, planned_date: "today" });
    setValue("");
    setOpen(false);
  };

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-40 flex items-start justify-center bg-black/30 p-24" onClick={() => setOpen(false)}>
      <div
        className="w-full max-w-lg rounded-xl border border-border bg-surface shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <Command label="Quick add" className="overflow-hidden rounded-xl">
          <input
            autoFocus
            value={value}
            onChange={(e) => setValue(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") submit(null);
            }}
            placeholder="New task for today…"
            className="w-full border-b border-border bg-transparent px-4 py-3 text-base focus:outline-none"
          />
          <Command.List className="max-h-72 overflow-y-auto">
            <Command.Item
              value="add-no-channel"
              onSelect={() => submit(null)}
              className="cursor-pointer px-4 py-2 text-sm aria-selected:bg-bg"
            >
              <span className="text-muted">Add</span> "{value}" <span className="text-muted">(no channel)</span>
            </Command.Item>
            {(channels.data ?? []).map((c) => (
              <Command.Item
                key={c.id}
                value={`add-${c.id}`}
                onSelect={() => submit(c.id)}
                className="cursor-pointer px-4 py-2 text-sm aria-selected:bg-bg"
              >
                <span className="mr-2 inline-block h-2 w-2 rounded-full align-middle" style={{ backgroundColor: c.color }} />
                <span className="text-muted">Add to</span> {c.name}
              </Command.Item>
            ))}
          </Command.List>
        </Command>
      </div>
    </div>
  );
}
