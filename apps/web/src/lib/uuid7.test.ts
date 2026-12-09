import { describe, expect, it } from "vitest";
import { uuidv7 } from "./uuid7";

describe("uuidv7", () => {
  it("generates RFC 9562 version 7 UUIDs", () => {
    const value = uuidv7();
    expect(value).toMatch(/^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i);
  });

  it("is strictly lexicographically increasing within one process", () => {
    const values = Array.from({ length: 100 }, () => uuidv7());
    for (let i = 1; i < values.length; i += 1) {
      expect(values[i] > values[i - 1]).toBe(true);
    }
  });
});
