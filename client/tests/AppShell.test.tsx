import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { AppShell } from "../src/components/AppShell";

describe("AppShell", () => {
  it("renders children inside the main pane", () => {
    render(
      <AppShell>
        <div data-testid="child">hi</div>
      </AppShell>,
    );
    expect(screen.getByTestId("child")).toBeInTheDocument();
  });

  it("renders sidebar landmarks on desktop", () => {
    render(
      <AppShell>
        <span>main</span>
      </AppShell>,
    );
    // AppShell has two complementary panes: channels sidebar (left) and timeline (right).
    expect(screen.getAllByRole("complementary").length).toBeGreaterThan(0);
  });
});
