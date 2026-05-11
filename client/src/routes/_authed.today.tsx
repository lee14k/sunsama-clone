import { createFileRoute } from "@tanstack/react-router";

export const Route = createFileRoute("/_authed/today")({
  component: TodayPage,
});

function TodayPage() {
  return (
    <main className="min-h-screen p-8">
      <h1 className="text-2xl font-semibold">Today</h1>
      <p className="mt-4 text-muted">No tasks yet.</p>
    </main>
  );
}
