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

/** Functie en plaats op één regel, of een melding als er bijna niets bekend is. */
export function candidateMeta(candidate: Pick<Candidate, "headline" | "country"> & Partial<Pick<Candidate, "location">>): string {
  return [candidate.headline.trim(), candidatePlace(candidate)].filter(Boolean).join(" · ") || "Weinig gegevens bekend.";
}

/** Hoogste score eerst. Kandidaten zonder score (AI-dienst nog niet klaar) komen achteraan, in hun eigen volgorde. */
export function sortByScore<T extends Pick<Candidate, "score">>(candidates: T[]): T[] {
  return candidates.toSorted((a, b) => (b.score ?? -1) - (a.score ?? -1));
}
