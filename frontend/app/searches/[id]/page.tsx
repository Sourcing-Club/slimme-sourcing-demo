import { SearchStatus } from "@/features/search-status/SearchStatus";

// Scherm 4 · featurekaart: docs/ai-workflow/features/scherm-4-status.md (issue #159)
// De kop (h1) staat in SearchStatus, met de vacature erboven zodra die geladen is.
export default async function SearchStatusPage({ params }: PageProps<"/searches/[id]">) {
  const { id } = await params;

  return <SearchStatus searchId={id} />;
}
