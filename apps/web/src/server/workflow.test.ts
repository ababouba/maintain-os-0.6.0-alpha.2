import { describe, expect, it } from "vitest";
import { availableActions, findTransition } from "./workflow";

describe("work-order state machine", () => {
  it("does not allow approval directly from draft", () => {
    expect(findTransition("draft", "approve")).toBeUndefined();
  });

  it("allows the emergency fast path only for emergency work orders", () => {
    expect(availableActions("draft", "corrective").some((x) => x.action === "emergency_start")).toBe(false);
    expect(availableActions("draft", "emergency").some((x) => x.action === "emergency_start")).toBe(true);
  });

  it("requires completion before closure", () => {
    expect(findTransition("in_progress", "close")).toBeUndefined();
    expect(findTransition("completed", "close")?.to).toBe("closed");
  });
});
