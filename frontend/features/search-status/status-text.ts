import type { Search, SearchRegion, SourceProgress } from "@/api/types";
import { daysLeft, formatDate } from "@/features/search-overview/format";

const REGION_LABELS: Record<SearchRegion, string> = {
  nl: "Nederland",
  eu: "hele EU",
};

/**
 * Eén regel onder de kop van scherm 4: wanneer gestart, waar gezocht en hoe lang nog bewaard.
 * Bijv. "Gestart op 22-11-2026 · Zoekgebied: hele EU · Nog 28 dagen bewaard".
 */
export function searchMetaText(search: Pick<Search, "createdAt" | "expiresAt" | "region">, now = new Date()): string {
  const days = daysLeft(search.expiresAt, now);
  const retention = days === 0 ? "Wordt vandaag verwijderd" : `Nog ${days} ${days === 1 ? "dag" : "dagen"} bewaard`;
  const region = search.region ? REGION_LABELS[search.region] : undefined;
  return [`Gestart op ${formatDate(search.createdAt)}`, region && `Zoekgebied: ${region}`, retention].filter(Boolean).join(" · ");
}

/** "1 kandidaat" of "3 kandidaten". */
export function candidateCountText(count: number): string {
  return `${count} ${count === 1 ? "kandidaat" : "kandidaten"}`;
}

/** De bronnen die een fout gaven. */
export function failedSources(sources: SourceProgress[]): SourceProgress[] {
  return sources.filter((source) => source.status === "failed");
}

/**
 * Eén zin over de voortgang, voor in beeld en voor een schermlezer (aria-live).
 * De zin verandert alleen als er echt iets verandert (een bron klaar, de zoekopdracht klaar). Een poll zonder
 * nieuws geeft dezelfde zin, en dan leest een schermlezer niets opnieuw voor.
 */
export function progressText(search: Pick<Search, "status" | "candidateCount" | "sources">): string {
  if (search.status === "failed") return "De zoekopdracht is mislukt.";
  if (search.status === "done") {
    return search.candidateCount === 0
      ? "De zoekopdracht is klaar. Er zijn geen kandidaten gevonden."
      : `De zoekopdracht is klaar. Er ${search.candidateCount === 1 ? "is" : "zijn"} ${candidateCountText(search.candidateCount)} gevonden.`;
  }
  const total = search.sources.length;
  // Bij geen of één bron valt er niets te tellen.
  if (total <= 1) return "De zoekopdracht is bezig.";
  const finished = search.sources.filter((source) => source.status !== "running").length;
  return `De zoekopdracht is bezig. ${finished} van de ${total} bronnen ${finished === 1 ? "is" : "zijn"} klaar.`;
}
