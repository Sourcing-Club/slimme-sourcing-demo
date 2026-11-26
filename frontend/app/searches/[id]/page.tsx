import type { Metadata } from "next";
import { SearchStatus } from "@/features/search-status/SearchStatus";

// Paginatitel (WCAG 2.4.2). Geen naam van een kandidaat of vacature: de titel komt in de geschiedenis van de browser.
export const metadata: Metadata = { title: "Zoekopdracht" };

// Scherm 4 · featurekaart: docs/ai-workflow/features/scherm-4-status.md (issue #159)
// De kop (h1) staat in SearchStatus, met de vacature erboven zodra die geladen is.
export default async function SearchStatusPage({ params }: PageProps<"/searches/[id]">) {
  const { id } = await params;

  return <SearchStatus searchId={id} />;
}
