// Alle links binnen één zoekopdracht op één plek (scherm 4 t/m 7), zodat elk scherm dezelfde routes gebruikt.
// Id's komen van de backend: altijd encoderen.

/** Scherm 2: Mijn zoekopdrachten. */
export const SEARCHES_HREF = "/searches";

/** Scherm 4: status en resultaten van één zoekopdracht. */
export function searchHref(searchId: string): string {
  return `${SEARCHES_HREF}/${encodeURIComponent(searchId)}`;
}

/** Scherm 5: kandidaten beoordelen. */
export function reviewHref(searchId: string): string {
  return `${searchHref(searchId)}/review`;
}

/** Scherm 6: één kandidaat. */
export function candidateHref(searchId: string, candidateId: string): string {
  return `${searchHref(searchId)}/candidates/${encodeURIComponent(candidateId)}`;
}

/** Scherm 7: exporteren naar Word. */
export function exportHref(searchId: string): string {
  return `${searchHref(searchId)}/export`;
}
