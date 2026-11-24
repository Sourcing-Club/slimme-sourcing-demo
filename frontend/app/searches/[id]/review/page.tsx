import { CandidateList } from "@/features/review/CandidateList";
import { reviewHref } from "@/features/search-nav/links";
import { SearchPageHeader } from "@/features/search-nav/SearchPageHeader";

// Scherm 5 · featurekaart: docs/ai-workflow/features/scherm-5-beoordelen.md (issue #160)
export default async function ReviewCandidatesPage({ params }: PageProps<"/searches/[id]/review">) {
  const { id } = await params;

  return (
    <>
      <SearchPageHeader
        searchId={id}
        trail={[{ label: "Kandidaten beoordelen", href: reviewHref(id) }]}
        title="Kandidaten beoordelen"
      />
      <CandidateList searchId={id} />
    </>
  );
}
