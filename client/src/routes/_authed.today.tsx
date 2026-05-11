import { createFileRoute } from "@tanstack/react-router";
import { AppShell } from "../components/AppShell";

export const Route = createFileRoute("/_authed/today")({
  component: TodayPage,
});

function TodayPage() {
  return (
    <AppShell>
      <h1 className="text-2xl font-semibold">Today</h1>
      <p className="mt-4 text-muted">No tasks yet.</p>
    </AppShell>
  );
}
