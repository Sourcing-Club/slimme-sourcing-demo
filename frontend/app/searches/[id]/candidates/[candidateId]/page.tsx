import { CandidateDetail } from "@/features/candidate/CandidateDetail";

// Scherm 6 · featurekaart: docs/ai-workflow/features/scherm-6-kandidaat.md (issue #161)
// De kop (h1) staat in CandidateDetail: dat is de naam van de kandidaat zodra die geladen is.
export default async function CandidateDetailPage({ params }: PageProps<"/searches/[id]/candidates/[candidateId]">) {
  const { id, candidateId } = await params;

  return <CandidateDetail searchId={id} candidateId={candidateId} />;
}
