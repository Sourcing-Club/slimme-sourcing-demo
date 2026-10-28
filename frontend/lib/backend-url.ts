/**
 * Bouwt de URL van de backend voor het doorgeefluik in app/api/v1/[...path]/route.ts.
 * Geeft `null` als er geen backend is ingesteld of als het pad niet klopt
 * (lege delen, "." of "..", of een slash in een deel), zodat je nooit buiten /api/v1 uitkomt.
 */
export function backendUrl(segments: string[], search: string, base = process.env.BACKEND_URL): URL | null {
  if (!base) return null;
  if (segments.length === 0) return null;
  if (segments.some((s) => s === "" || s === "." || s === ".." || s.includes("/") || s.includes("\\"))) return null;
  const path = segments.map(encodeURIComponent).join("/");
  return new URL(`/api/v1/${path}${search}`, base);
}
