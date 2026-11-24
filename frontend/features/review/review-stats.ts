import type { Candidate, Requirement } from "@/api/types";
import { candidateDisplayName } from "./candidate-text";

// Rekenwerk voor de flow van scherm 4 t/m 7: hoe ver is de recruiter, wat heeft de AI al beoordeeld, wie is de volgende.
// Afgewezen kandidaten zijn verwijderd (AOE §5.3): die staan niet meer in de lijst en tellen dus niet mee.

export type ReviewCounts = {
  /** Nog geen besluit. */
  open: number;
  approved: number;
  /** Alle kandidaten die er nog zijn (open + goedgekeurd). */
  total: number;
};

export function reviewCounts(candidates: Pick<Candidate, "decision">[]): ReviewCounts {
  const open = candidates.filter((candidate) => candidate.decision === "open").length;
  const approved = candidates.filter((candidate) => candidate.decision === "approved").length;
  return { open, approved, total: open + approved };
}

/** Hoeveel eisen de AI als "Voldaan" zag. `null` als de AI de eisen nog niet beoordeelde. */
export function requirementSummary(requirements: Requirement[] | null): { met: number; total: number } | null {
  if (!requirements || requirements.length === 0) return null;
  return { met: requirements.filter((requirement) => requirement.status === "met").length, total: requirements.length };
}

/** Heeft de AI deze kandidaat al beoordeeld? De zoekbackend laat deze velden voorlopig leeg (plan Issam, besluit 1). */
export function hasAiAssessment(candidate: Pick<Candidate, "score" | "explanation" | "requirements">): boolean {
  return candidate.score !== null || candidate.explanation !== null || Boolean(candidate.requirements?.length);
}

export type Neighbour = { id: string; name: string };

/**
 * De kandidaat vóór en na deze in de lijst van scherm 5 (zelfde volgorde: hoogste score eerst), voor "Vorige" en
 * "Volgende" op scherm 6. `position` telt vanaf 1. `null` als de kandidaat niet (meer) in de lijst staat.
 */
export function neighbours(
  sorted: Pick<Candidate, "id" | "name">[],
  candidateId: string,
): { previous: Neighbour | null; next: Neighbour | null; position: number; total: number } | null {
  const index = sorted.findIndex((candidate) => candidate.id === candidateId);
  if (index === -1) return null;
  const toNeighbour = (candidate: Pick<Candidate, "id" | "name"> | undefined): Neighbour | null =>
    candidate ? { id: candidate.id, name: candidateDisplayName(candidate) } : null;
  return {
    previous: toNeighbour(sorted[index - 1]),
    next: toNeighbour(sorted[index + 1]),
    position: index + 1,
    total: sorted.length,
  };
}
