import type { ModelQualityWeek } from "@/api/types";

// Vaste tijdzone: zo is de tijd voor iedereen (en in de pipeline) hetzelfde.
const dateTimeFormat = new Intl.DateTimeFormat("nl-NL", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  timeZone: "Europe/Amsterdam",
});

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
