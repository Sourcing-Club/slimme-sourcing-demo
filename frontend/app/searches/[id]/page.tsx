import { Heading } from "@rijkshuisstijl-community/components-react";
import { SearchStatus } from "@/features/search-status/SearchStatus";

// Scherm 4 · featurekaart: docs/ai-workflow/features/scherm-4-status.md (issue #159)
export default async function SearchStatusPage({ params }: PageProps<"/searches/[id]">) {
  const { id } = await params;

  return (
    <>
      <Heading level={1}>Status en resultaten</Heading>
      <SearchStatus searchId={id} />
    </>
  );
}
