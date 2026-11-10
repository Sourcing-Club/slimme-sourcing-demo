import { Heading } from "@rijkshuisstijl-community/components-react";
import { CandidateList } from "@/features/review/CandidateList";

// Scherm 5 · featurekaart: docs/ai-workflow/features/scherm-5-beoordelen.md (issue #160)
export default async function ReviewCandidatesPage({ params }: PageProps<"/searches/[id]/review">) {
  const { id } = await params;

  return (
    <>
      <Heading level={1}>Kandidaten beoordelen</Heading>
      <CandidateList searchId={id} />
    </>
  );
}
