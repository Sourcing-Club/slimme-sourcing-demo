const DAY_MS = 24 * 60 * 60 * 1000;

// Vaste tijdzone: zo is de datum voor iedereen (en in de pipeline) hetzelfde.
const dateFormat = new Intl.DateTimeFormat("nl-NL", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  timeZone: "Europe/Amsterdam",
});

/** Datum zoals in de wireframe, bijv. 01-10-2026. */
export function formatDate(iso: string): string {
  return dateFormat.format(new Date(iso));
}

/** Hoeveel dagen de zoekopdracht nog bewaard wordt. Een begonnen dag telt mee; nooit minder dan 0. */
export function daysLeft(expiresAt: string, now = new Date()): number {
  return Math.max(0, Math.ceil((new Date(expiresAt).getTime() - now.getTime()) / DAY_MS));
}

/** Tekst voor de kolom "Bewaard" (B1). */
export function retentionText(expiresAt: string, now = new Date()): string {
  const days = daysLeft(expiresAt, now);
  if (days === 0) return "Wordt vandaag verwijderd";
  return days === 1 ? "Nog 1 dag" : `Nog ${days} dagen`;
}
