import type { Search, SourceProgress } from "@/api/types";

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
