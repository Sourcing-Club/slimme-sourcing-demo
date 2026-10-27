// Links naar bronnen komen van buiten (profielen, zoekresultaten, het taalmodel).
// Alleen gewone https-adressen mogen klikbaar worden. Zo kan een link nooit
// `javascript:` of `data:` uitvoeren (XSS) of ongemerkt inloggegevens meesturen.

const MAX_URL_LENGTH = 2048;

/**
 * Geeft een veilige, genormaliseerde https-URL terug, of `null` als de URL niet veilig is.
 */
export function toSafeHttpsUrl(raw: unknown): string | null {
  if (typeof raw !== "string") return null;

  const trimmed = raw.trim();
  if (trimmed.length === 0 || trimmed.length > MAX_URL_LENGTH) return null;

  let url: URL;
  try {
    // Geen basis-URL: relatieve adressen ("/pad", "//host") worden zo geweigerd.
    url = new URL(trimmed);
  } catch {
    return null;
  }

  if (url.protocol !== "https:") return null;
  if (url.username !== "" || url.password !== "") return null;
  if (url.hostname === "") return null;

  return url.toString();
}
