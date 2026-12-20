import type { SourceLabel } from "./types";

export function fmt(value: unknown, digits = 2): string {
  if (value === null || value === undefined || value === "") return "not provided";
  const number = typeof value === "number" ? value : Number(value);
  if (Number.isNaN(number)) return String(value);
  return number.toLocaleString("en-US", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

export function fmtDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  const date = new Date(iso.includes("Z") ? iso : `${iso}Z`);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleDateString("en-US", { day: "numeric", month: "short", year: "numeric" });
}

export function sourceTone(source: string): "brand" | "success" | "warning" | "neutral" {
  switch (source) {
    case "user-provided":
      return "brand";
    case "measured":
      return "success";
    case "reference dataset":
      return "neutral";
    default:
      return "warning";
  }
}

export function friendlyKey(key: string): string {
  return key
    .replace(/_m2$/, " (m²)")
    .replace(/_pct$/, " (%)")
    .replace(/_c$/, " (°C)")
    .replace(/_w$/, " (W)")
    .replace(/_lps_per_person$/, " (L/s per person)")
    .replace(/_ach$/, " (ACH)")
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}
