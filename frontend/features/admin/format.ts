import type { ModelQualityWeek } from "@/api/types";

/** Norm uit de projectcontext (§8): meer dan 70% van de voorgestelde kandidaten is relevant volgens de recruiter. */
export const APPROVAL_NORM = 70;

// Vaste tijdzone: zo is de tijd voor iedereen (en in de pipeline) hetzelfde.
const dateTimeFormat = new Intl.DateTimeFormat("nl-NL", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  timeZone: "Europe/Amsterdam",
});

const DAY_MS = 24 * 60 * 60 * 1000;

/** Valt dit moment binnen de laatste `days` dagen? Precies `days` dagen geleden telt nog mee. */
export function isWithinLastDays(iso: string, days: number, now = Date.now()): boolean {
  return now - new Date(iso).getTime() <= days * DAY_MS;
}

/** Datum en tijd, bijv. 04-11-2026, 09:10. */
export function formatDateTime(iso: string): string {
  return dateTimeFormat.format(new Date(iso));
}

/** "2026-W45" → "wk 45", zoals in de wireframe. Onbekende vorm: zoals de backend hem stuurt. */
export function weekLabel(isoWeek: string): string {
  const match = /^\d{4}-W(\d{2})$/.exec(isoWeek);
  return match ? `wk ${Number(match[1])}` : isoWeek;
}

/** Percentage goedgekeurd, afgerond. Null als er die week niets is beoordeeld. */
export function approvalPercentage(week: ModelQualityWeek): number | null {
  if (week.reviewedCount === 0) return null;
  return Math.round((week.approvedCount / week.reviewedCount) * 100);
}

/** Haalt de week de norm (méér dan 70%) niet? Op het afgeronde getal, zodat het klopt met wat je ziet. */
export function missesNorm(percentage: number | null): boolean {
  return percentage !== null && percentage <= APPROVAL_NORM;
}
