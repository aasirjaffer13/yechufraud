import { describe, expect, it } from "vitest";
import {
  cn,
  compactId,
  featureLabel,
  formatDateTime,
  formatNumber,
  formatPercent,
  formatScore,
  riskBarColors,
  riskStyles,
} from "./format";

describe("format helpers", () => {
  it("formats numeric values for the dashboard", () => {
    expect(formatNumber(284_807)).toBe("284,807");
    expect(formatPercent(0.7849, 2)).toBe("78.49%");
    expect(formatScore(0.910613, 4)).toBe("0.9106");
  });

  it("creates stable transaction identifiers", () => {
    expect(compactId(13)).toBe("TXN-00013");
  });

  it("maps canonical model features to understandable labels", () => {
    expect(featureLabel("Time")).toBe("Elapsed time");
    expect(featureLabel("Amount")).toBe("Transaction amount");
    expect(featureLabel("V14")).toBe("PCA V14");
    expect(featureLabel("other")).toBe("other");
  });

  it("joins conditional class names", () => {
    expect(cn("panel", false, null, "active")).toBe("panel active");
  });

  it("returns a safe fallback for invalid timestamps", () => {
    expect(formatDateTime("not-a-date")).toBe("not-a-date");
  });

  it("uses the blue/cyan semantic palette for risk bands", () => {
    expect(riskStyles.low).toContain("signal");
    expect(riskBarColors.low).toBe("#21B8CC");
    expect(riskBarColors.high).toBe("#D96B6B");
  });
});