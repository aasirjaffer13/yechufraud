import { describe, expect, it } from "vitest";
import { PCA_ABS_MAX, TIME_AMOUNT_MAX, validateField } from "./validation";

describe("transaction feature validation", () => {
  it("accepts valid time, amount, and PCA values", () => {
    expect(validateField("time", "0")).toBeNull();
    expect(validateField("amount", "149.62")).toBeNull();
    expect(validateField("v14", "-4.289")).toBeNull();
  });

  it("rejects empty and non-finite values", () => {
    expect(validateField("v1", "  ")).toBe("Enter a finite number.");
    expect(validateField("v1", "not-a-number")).toBe("Enter a finite number.");
    expect(validateField("amount", "Infinity")).toBe("Enter a finite number.");
  });

  it("rejects negative or oversized time and amount", () => {
    expect(validateField("time", "-0.1")).toBe("Value cannot be negative.");
    expect(validateField("amount", "-1")).toBe("Value cannot be negative.");
    expect(validateField("amount", String(TIME_AMOUNT_MAX + 1))).toBe(
      "Value exceeds the supported maximum.",
    );
  });

  it("enforces PCA magnitude limits", () => {
    expect(validateField("v28", String(PCA_ABS_MAX + 0.01))).toBe(
      "Magnitude exceeds the supported range.",
    );
    expect(validateField("v28", String(-PCA_ABS_MAX))).toBeNull();
  });
});