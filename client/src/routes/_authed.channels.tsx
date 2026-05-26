import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { AppShell } from "../components/AppShell";
import { Sidebar } from "../components/Sidebar";
import { useChannels, useCreateChannel, useUpdateChannel } from "../hooks/useChannels";
import { useTasks } from "../hooks/useTasks";

export const Route = createFileRoute("/_authed/channels")({
  component: ChannelsPage,
});

const DEFAULT_PALETTE = ["#d8c8a8", "#a8c8d8", "#c8a8d8", "#a8d8c8", "#d8a8a8", "#a8a8d8"];

function ChannelsPage() {
  const channels = useChannels();
  const backlog = useTasks({ kind: "backlog" });
  const create = useCreateChannel();
  const update = useUpdateChannel();

  const [name, setName] = useState("");
  const [color, setColor] = useState(DEFAULT_PALETTE[0]);

  return (
    <AppShell sidebar={<Sidebar channels={channels.data ?? []} backlogCount={backlog.data?.length ?? 0} />}>
      <h1 className="mb-6 text-2xl font-semibold">Channels</h1>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (!name.trim()) return;
          create.mutate({ name: name.trim(), color });
          setName("");
        }}
        className="mb-8 flex items-center gap-2"
      >
        <input
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="New channel name"
          className="flex-1 rounded border border-border bg-bg px-3 py-2 text-sm"
        />
        <div className="flex gap-1">
          {DEFAULT_PALETTE.map((c) => (
            <button
              key={c}
              type="button"
              aria-label={`Select color ${c}`}
              onClick={() => setColor(c)}
              className={`h-6 w-6 rounded-full ${c === color ? "ring-2 ring-ink" : ""}`}
              style={{ backgroundColor: c }}
            />
          ))}
        </div>
        <button type="submit" className="rounded bg-ink px-3 py-2 text-sm font-medium text-bg">Add</button>
      </form>

      <ul className="flex flex-col gap-2">
        {(channels.data ?? []).map((c) => (
          <li key={c.id} className="flex items-center gap-3 rounded border border-border bg-surface px-3 py-2">
            <span className="h-3 w-3 rounded-full" style={{ backgroundColor: c.color }} />
            <span className="flex-1">{c.name}</span>
            <button
              type="button"
              onClick={() => update.mutate({ id: c.id, data: { archived: true } })}
              className="text-xs text-muted hover:text-red-600"
            >
              Archive
            </button>
          </li>
        ))}
        {channels.data?.length === 0 && (
          <li className="px-1 py-8 text-center text-sm text-muted">No channels yet.</li>
        )}
      </ul>
    </AppShell>
  );
}
