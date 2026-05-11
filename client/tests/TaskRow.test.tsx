import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { TaskRow } from "../src/components/TaskRow";
import type { Task } from "../src/lib/types";

const baseTask: Task = {
  id: "t1",
  channel_id: null,
  title: "Reply to email",
  notes: "",
  estimated_minutes: 30,
  planned_date: "2026-05-10",
  position: "1",
  completed_at: null,
  archived_at: null,
  created_at: "2026-05-10T00:00:00Z",
  updated_at: "2026-05-10T00:00:00Z",
};

describe("TaskRow", () => {
  it("renders task title", () => {
    render(<TaskRow task={baseTask} channelColor={null} onComplete={() => {}} onOpen={() => {}} />);
    expect(screen.getByText("Reply to email")).toBeInTheDocument();
  });

  it("renders estimate when present", () => {
    render(<TaskRow task={baseTask} channelColor={null} onComplete={() => {}} onOpen={() => {}} />);
    expect(screen.getByText(/30m/)).toBeInTheDocument();
  });

  it("calls onComplete when checkbox clicked", () => {
    const onComplete = vi.fn();
    render(<TaskRow task={baseTask} channelColor={null} onComplete={onComplete} onOpen={() => {}} />);
    fireEvent.click(screen.getByRole("checkbox"));
    expect(onComplete).toHaveBeenCalledWith("t1");
  });

  it("calls onOpen when title clicked", () => {
    const onOpen = vi.fn();
    render(<TaskRow task={baseTask} channelColor={null} onComplete={() => {}} onOpen={onOpen} />);
    fireEvent.click(screen.getByText("Reply to email"));
    expect(onOpen).toHaveBeenCalledWith("t1");
  });

  it("shows completed state visually when completed_at set", () => {
    const completed = { ...baseTask, completed_at: "2026-05-10T01:00:00Z" };
    render(<TaskRow task={completed} channelColor={null} onComplete={() => {}} onOpen={() => {}} />);
    const checkbox = screen.getByRole("checkbox") as HTMLInputElement;
    expect(checkbox.checked).toBe(true);
  });
});
