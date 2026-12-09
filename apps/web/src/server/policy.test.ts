import { describe, expect, it } from "vitest";
import { AGENTS, DEFAULT_MATRIX, RISKS, TOOL_META } from "./policy";

describe("agent autonomy policy defaults", () => {
  it("denies R3 and R4 autonomy to every bundled agent", () => {
    for (const agentId of Object.keys(AGENTS)) {
      expect(DEFAULT_MATRIX[agentId].R3).toBe("deny");
      expect(DEFAULT_MATRIX[agentId].R4).toBe("deny");
    }
  });

  it("provides an explicit policy level for every risk class", () => {
    for (const agentId of Object.keys(AGENTS)) {
      for (const risk of RISKS) {
        expect(DEFAULT_MATRIX[agentId][risk]).toBeDefined();
      }
    }
  });

  it("classifies plant writes as R4 and human-only work-order approval as R4", () => {
    expect(TOOL_META["ot.write"]?.risk).toBe("R4");
    expect(TOOL_META["workorder.approve"]?.risk).toBe("R4");
  });
});
