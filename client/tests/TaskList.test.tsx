import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { TaskList } from "../src/components/TaskList";
import type { Task } from "../src/lib/types";

const t = (id: string, title: string): Task => ({
  id,
  channel_id: null,
  title,
  notes: "",
  estimated_minutes: null,
  planned_date: "2026-05-10",
  position: "1",
  completed_at: null,
  archived_at: null,
  created_at: "2026-05-10T00:00:00Z",
  updated_at: "2026-05-10T00:00:00Z",
});

describe("TaskList", () => {
  it("renders each task", () => {
    render(
      <TaskList
        tasks={[t("a", "Alpha"), t("b", "Beta")]}
        channelsById={{}}
        onComplete={() => {}}
        onOpen={() => {}}
        onReorder={() => {}}
      />,
    );
    expect(screen.getByText("Alpha")).toBeInTheDocument();
    expect(screen.getByText("Beta")).toBeInTheDocument();
  });

  it("renders empty state when no tasks", () => {
    render(
      <TaskList
        tasks={[]}
        channelsById={{}}
        onComplete={() => {}}
        onOpen={() => {}}
        onReorder={() => {}}
      />,
    );
    expect(screen.getByText(/no tasks/i)).toBeInTheDocument();
  });
});
