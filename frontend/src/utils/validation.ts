export const TIME_AMOUNT_MAX = 1_000_000_000;
export const PCA_ABS_MAX = 1_000_000;

/** Validate one transaction feature before sending it to the API. */
export function validateField(key: string, rawValue: string): string | null {
  const raw = rawValue.trim();
  const parsed = Number(raw);
  if (raw === "" || !Number.isFinite(parsed)) return "Enter a finite number.";
  if (key === "time" || key === "amount") {
    if (parsed < 0) return "Value cannot be negative.";
    if (parsed > TIME_AMOUNT_MAX) return "Value exceeds the supported maximum.";
  } else if (Math.abs(parsed) > PCA_ABS_MAX) {
    return "Magnitude exceeds the supported range.";
  }
  return null;
}