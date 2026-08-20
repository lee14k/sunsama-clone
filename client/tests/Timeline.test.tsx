import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Timeline } from "../src/components/Timeline";
import type { TimeBlock, Task } from "../src/lib/types";

const baseTask: Task = {
  id: "t1",
  channel_id: null,
  title: "Draft Q3 plan",
  notes: "",
  estimated_minutes: 30,
  planned_date: "2026-06-18",
  position: "1",
  completed_at: null,
  archived_at: null,
  created_at: "2026-06-18T00:00:00Z",
  updated_at: "2026-06-18T00:00:00Z",
};

describe("Timeline", () => {
  it("renders hour labels in the working range", () => {
    render(
      <Timeline
        date="2026-06-18"
        workingHoursStart="09:00:00"
        workingHoursEnd="17:00:00"
        blocks={[]}
        tasksById={{}}
        channelsById={{}}
        onCreateAdHoc={() => {}}
        onDeleteBlock={() => {}}
      />,
    );
    expect(screen.getByText("9:00")).toBeInTheDocument();
    expect(screen.getByText("12:00")).toBeInTheDocument();
    expect(screen.getByText("17:00")).toBeInTheDocument();
  });

  it("renders a block with its task title", () => {
    const block: TimeBlock = {
      id: "b1",
      task_id: "t1",
      title: null,
      start_at: "2026-06-18T10:00:00Z",
      end_at: "2026-06-18T10:30:00Z",
      created_at: "2026-06-18T00:00:00Z",
    };
    render(
      <Timeline
        date="2026-06-18"
        workingHoursStart="09:00:00"
        workingHoursEnd="17:00:00"
        blocks={[block]}
        tasksById={{ t1: baseTask }}
        channelsById={{}}
        onCreateAdHoc={() => {}}
        onDeleteBlock={() => {}}
      />,
    );
    expect(screen.getByText("Draft Q3 plan")).toBeInTheDocument();
  });

  it("renders ad-hoc block title when task_id is null", () => {
    const block: TimeBlock = {
      id: "b2",
      task_id: null,
      title: "Lunch",
      start_at: "2026-06-18T12:00:00Z",
      end_at: "2026-06-18T13:00:00Z",
      created_at: "2026-06-18T00:00:00Z",
    };
    render(
      <Timeline
        date="2026-06-18"
        workingHoursStart="09:00:00"
        workingHoursEnd="17:00:00"
        blocks={[block]}
        tasksById={{}}
        channelsById={{}}
        onCreateAdHoc={() => {}}
        onDeleteBlock={() => {}}
      />,
    );
    expect(screen.getByText("Lunch")).toBeInTheDocument();
  });
});
