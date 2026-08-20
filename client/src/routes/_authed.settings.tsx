import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useRef, useState } from "react";
import { AppShell } from "../components/AppShell";
import { Sidebar } from "../components/Sidebar";
import { useChannels } from "../hooks/useChannels";
import { useTasks } from "../hooks/useTasks";
import { useMe, usePatchMe } from "../hooks/useMe";

export const Route = createFileRoute("/_authed/settings")({
  component: SettingsPage,
});

function SettingsPage() {
  const channels = useChannels();
  const backlog = useTasks({ kind: "backlog" });
  const me = useMe();
  const patch = usePatchMe();

  const [start, setStart] = useState("09:00");
  const [end, setEnd] = useState("17:00");
  const [theme, setTheme] = useState<"light" | "dark">("light");
  const initialized = useRef(false);

  useEffect(() => {
    if (!me.data || initialized.current) return;
    initialized.current = true;
    setStart(me.data.working_hours_start.slice(0, 5));
    setEnd(me.data.working_hours_end.slice(0, 5));
    setTheme(me.data.theme);
  }, [me.data]);

  useEffect(() => {
    if (!initialized.current) return;
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  const save = () => {
    patch.mutate({
      working_hours_start: `${start}:00`,
      working_hours_end: `${end}:00`,
    });
  };

  return (
    <AppShell sidebar={<Sidebar channels={channels.data ?? []} backlogCount={backlog.data?.length ?? 0} />}>
      <h1 className="mb-6 text-2xl font-semibold">Settings</h1>

      <section className="mb-8">
        <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-muted">Working hours</h2>
        <div className="flex items-center gap-3">
          <label className="text-sm">
            Start
            <input
              type="time"
              value={start}
              onChange={(e) => setStart(e.target.value)}
              onBlur={save}
              className="ml-2 rounded border border-border bg-bg px-2 py-1 text-sm"
            />
          </label>
          <label className="text-sm">
            End
            <input
              type="time"
              value={end}
              onChange={(e) => setEnd(e.target.value)}
              onBlur={save}
              className="ml-2 rounded border border-border bg-bg px-2 py-1 text-sm"
            />
          </label>
        </div>
      </section>

      <section className="mb-8">
        <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-muted">Theme</h2>
        <div className="flex gap-2">
          {(["light", "dark"] as const).map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => { setTheme(t); patch.mutate({ theme: t }); }}
              className={`rounded border px-3 py-1 text-sm ${
                theme === t ? "border-ink bg-ink text-bg" : "border-border hover:bg-bg"
              }`}
            >
              {t.charAt(0).toUpperCase() + t.slice(1)}
            </button>
          ))}
        </div>
      </section>
    </AppShell>
  );
}
