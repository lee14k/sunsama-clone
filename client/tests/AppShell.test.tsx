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

  it("renders sidebar content when sidebar prop provided", () => {
    render(
      <AppShell sidebar={<span data-testid="side">side</span>}>
        <span>main</span>
      </AppShell>,
    );
    expect(screen.getByTestId("side")).toBeInTheDocument();
  });

  it("renders right slot when provided", () => {
    render(
      <AppShell right={<span data-testid="right">right</span>}>
        <span>main</span>
      </AppShell>,
    );
    expect(screen.getByTestId("right")).toBeInTheDocument();
  });
});
