const inrFormatter = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  minimumFractionDigits: 0,
  maximumFractionDigits: 2,
});

export function parseNumericString(value: string | number | null | undefined): number | null {
  if (value === null || value === undefined || value === "") {
    return null;
  }
  const parsed = typeof value === "number" ? value : Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

export function formatINR(value: string | number | null | undefined): string {
  const num = parseNumericString(value);
  if (num === null) {
    return "Price unavailable";
  }
  return inrFormatter.format(num);
}

export function calculateDiscountPercent(
  mrp: string | number | null | undefined,
  sellingPrice: string | number | null | undefined
): number | null {
  const mrpNum = parseNumericString(mrp);
  const sellingNum = parseNumericString(sellingPrice);
  if (
    mrpNum === null ||
    sellingNum === null ||
    mrpNum <= 0 ||
    sellingNum >= mrpNum
  ) {
    return null;
  }
  return Math.round(((mrpNum - sellingNum) / mrpNum) * 100);
}

export function formatSpecKey(key: string): string {
  return key
    .replace(/[_-]+/g, " ")
    .replace(/\b\w/g, (char) => char.toUpperCase());
}

export function formatSpecValue(value: unknown): string {
  if (value === null || value === undefined) {
    return "—";
  }
  if (typeof value === "boolean") {
    return value ? "Yes" : "No";
  }
  if (Array.isArray(value)) {
    return value.map((item) => String(item)).join(", ");
  }
  if (typeof value === "object") {
    return JSON.stringify(value);
  }
  return String(value);
}
