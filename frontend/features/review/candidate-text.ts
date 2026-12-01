import type { Candidate } from "@/api/types";

/** Naam voor in de interface. Een privéprofiel heeft soms geen naam. */
export function candidateDisplayName(candidate: Pick<Candidate, "name">): string {
  return candidate.name.trim() || "Onbekend profiel";
}

/**
 * Plaats en land in één keer, zonder het land dubbel: "Gent, België" (locatie noemt het land al) of "Gent, België" uit
 * locatie "Gent" en land "België". `location` kan ontbreken bij een oudere backend; dan alleen het land.
 */
export function candidatePlace(candidate: Pick<Candidate, "country"> & Partial<Pick<Candidate, "location">>): string {
  const location = (candidate.location ?? "").trim();
  const country = candidate.country.trim();
  if (!location) return country;
  if (!country || location.toLocaleLowerCase("nl").includes(country.toLocaleLowerCase("nl"))) return location;
  return `${location}, ${country}`;
}

/**
 * Functie zonder rommel aan het begin. Een titel als "Lejla - Data analist" komt bij de bron soms als
 * "- Data analist" binnen (de naam staat al in de kop): het streepje ervoor halen we weg.
 */
export function cleanHeadline(headline: string): string {
  return headline.replace(/^[\s\-–—|·:]+/, "").trim();
}

/** Functie en plaats op één regel, of een melding als er bijna niets bekend is. */
export function candidateMeta(candidate: Pick<Candidate, "headline" | "country"> & Partial<Pick<Candidate, "location">>): string {
  return [cleanHeadline(candidate.headline), candidatePlace(candidate)].filter(Boolean).join(" · ") || "Weinig gegevens bekend.";
}

// Standaardzinnen die een zoekmachine aan een LinkedIn-fragment plakt. Ze zeggen niets over de kandidaat.
const SNIPPET_NOISE = [
  /\s*·?\s*\d+\+?\s*connecties( op LinkedIn)?\.?/gi,
  /\s*Bekijk het profiel van [^.…]*?op LinkedIn[^.…]*[.…]*/gi,
  /\s*View [^.…]*?profile on LinkedIn[^.…]*[.…]*/gi,
];

/**
 * Tekst van de bron voor op de kaart (scherm 5), zonder de standaardzinnen van LinkedIn ("28 connecties op LinkedIn",
 * "Bekijk het profiel van … op LinkedIn, een professionele…"). Scherm 6 toont de tekst zoals de bron hem gaf.
 */
export function profileSnippet(candidate: Pick<Candidate, "profileText">): string {
  return SNIPPET_NOISE.reduce((text, pattern) => text.replace(pattern, ""), candidate.profileText)
    .replace(/\s*·\s*$/, "")
    .trim();
}

/** "LinkedIn" in plaats van "LinkedIn-profiel": dat het een profiel is, zie je al. */
export function sourceName(label: string): string {
  return label.replace(/[-\s]?profiel$/i, "").trim() || label;
}

/** Hoogste score eerst. Kandidaten zonder score (AI-dienst nog niet klaar) komen achteraan, in hun eigen volgorde. */
export function sortByScore<T extends Pick<Candidate, "score">>(candidates: T[]): T[] {
  return candidates.toSorted((a, b) => (b.score ?? -1) - (a.score ?? -1));
}
