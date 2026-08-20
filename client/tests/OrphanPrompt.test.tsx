import { describe, it, expect } from "vitest";
import { isOrphanedAtObservation } from "../src/components/OrphanPrompt";

describe("isOrphanedAtObservation", () => {
  it("returns true for sessions started more than 5 minutes ago", () => {
    const twoHoursAgo = new Date(Date.now() - 2 * 60 * 60 * 1000).toISOString();
    const result = isOrphanedAtObservation(twoHoursAgo, Date.now());
    expect(result).toBe(true);
  });

  it("returns false for sessions started less than 5 minutes ago", () => {
    const oneMinuteAgo = new Date(Date.now() - 1 * 60 * 1000).toISOString();
    const result = isOrphanedAtObservation(oneMinuteAgo, Date.now());
    expect(result).toBe(false);
  });

  it("returns false at exactly 5 minutes (boundary condition)", () => {
    const exactly5MinutesAgo = new Date(Date.now() - 5 * 60 * 1000).toISOString();
    const result = isOrphanedAtObservation(exactly5MinutesAgo, Date.now());
    expect(result).toBe(false);
  });

  it("returns true just over 5 minutes (boundary condition)", () => {
    const just5m1sAgo = new Date(Date.now() - (5 * 60 * 1000 + 1000)).toISOString();
    const result = isOrphanedAtObservation(just5m1sAgo, Date.now());
    expect(result).toBe(true);
  });

  it("returns false for sessions started in the future (clock skew)", () => {
    const futureStart = new Date(Date.now() + 60 * 1000).toISOString();
    const result = isOrphanedAtObservation(futureStart, Date.now());
    expect(result).toBe(false);
  });
});
