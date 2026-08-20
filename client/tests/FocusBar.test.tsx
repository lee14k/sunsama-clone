import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { FocusBar } from "../src/components/FocusBar";
import type { FocusSession, Task } from "../src/lib/types";

const wrap = (children: React.ReactNode) => {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={qc}>{children}</QueryClientProvider>);
};

const task: Task = {
  id: "t1",
  channel_id: null,
  title: "Deep work",
  notes: "",
  estimated_minutes: 25,
  planned_date: "2026-06-18",
  position: "1",
  completed_at: null,
  archived_at: null,
  created_at: "2026-06-18T00:00:00Z",
  updated_at: "2026-06-18T00:00:00Z",
};

const session: FocusSession = {
  id: "s1",
  task_id: "t1",
  started_at: new Date(Date.now() - 60000).toISOString(),  // 1 minute ago
  ended_at: null,
  duration_seconds: null,
  target_minutes: 25,
  reason: null,
};

describe("FocusBar", () => {
  it("renders nothing when no active session", () => {
    const { container } = wrap(
      <FocusBar active={null} taskTitle={null} onStop={() => {}} onPause={() => {}} onOpenTask={() => {}} />
    );
    expect(container.firstChild).toBeNull();
  });

  it("renders the task title and countdown timer with matching tab title", () => {
    wrap(
      <FocusBar active={session} taskTitle={task.title} onStop={() => {}} onPause={() => {}} onOpenTask={() => {}} />
    );
    expect(screen.getByText("Deep work")).toBeInTheDocument();
    // Controller correction: display is countdown of remaining time (mm:ss format)
    // With target_minutes: 25 and started 1 minute ago, remaining is ~24 minutes
    expect(screen.getByText(/23:5\d|24:00/)).toBeInTheDocument();
    // Document title should also show the countdown timer
    expect(document.title).toMatch(/23:5\d|24:00/);
    expect(document.title).toContain("Deep work");
  });

  it("calls onStop when Stop clicked", () => {
    const onStop = vi.fn();
    wrap(
      <FocusBar active={session} taskTitle={task.title} onStop={onStop} onPause={() => {}} onOpenTask={() => {}} />
    );
    fireEvent.click(screen.getByRole("button", { name: /stop/i }));
    expect(onStop).toHaveBeenCalled();
  });
});
