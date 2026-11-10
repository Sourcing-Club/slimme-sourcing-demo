import type { Candidate } from "@/api/types";

/** Naam voor in de interface. Een privéprofiel heeft soms geen naam. */
export function candidateDisplayName(candidate: Pick<Candidate, "name">): string {
  return candidate.name.trim() || "Onbekend profiel";
}

/** Functie en land op één regel, of een melding als er bijna niets bekend is. */
export function candidateMeta(candidate: Pick<Candidate, "headline" | "country">): string {
  return [candidate.headline, candidate.country].map((part) => part.trim()).filter(Boolean).join(" · ") || "Weinig gegevens bekend.";
}

/** Hoogste score eerst. Kandidaten zonder score (AI-dienst nog niet klaar) komen achteraan, in hun eigen volgorde. */
export function sortByScore<T extends Pick<Candidate, "score">>(candidates: T[]): T[] {
  return candidates.toSorted((a, b) => (b.score ?? -1) - (a.score ?? -1));
}
