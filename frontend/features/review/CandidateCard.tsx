import { Heading, Paragraph } from "@rijkshuisstijl-community/components-react";
import type { Candidate } from "@/api/types";
import { AiText } from "@/components/AiText";
import { DecisionButtons } from "./DecisionButtons";
import { MailDraft } from "./MailDraft";
import { RequirementList } from "./RequirementList";

type CandidateCardProps = {
  searchId: string;
  candidate: Candidate;
};

// Eén kandidaat, met alles wat de recruiter nodig heeft om in max. 2 klikken te beslissen
// (featurekaart scherm-5). Wordt ook hergebruikt op scherm 6 (kandidaatdetails, #161).
export function CandidateCard({ searchId, candidate }: CandidateCardProps) {
  return (
    <article className="candidate-card" aria-label={candidate.name || "Onbekend profiel"}>
      <Heading level={2}>{candidate.name || "Onbekend profiel"}</Heading>
      <Paragraph className="candidate-card__meta">
        {[candidate.headline, candidate.country].filter(Boolean).join(" · ") || "Weinig gegevens bekend."}
      </Paragraph>
      <Paragraph className="candidate-card__score">Matchscore: {candidate.score}/100</Paragraph>
      {candidate.decision === "approved" && (
        <Paragraph className="candidate-card__decision">Status: Goedgekeurd</Paragraph>
      )}

      <AiText title="Waarom voorgesteld" text={candidate.explanation} />

      <Heading level={3}>Eisen uit de vacature</Heading>
      <RequirementList requirements={candidate.requirements} sources={candidate.sources} />

      <DecisionButtons searchId={searchId} candidateId={candidate.id} />

      <Heading level={3}>Benaderingsmail</Heading>
      <MailDraft searchId={searchId} candidateId={candidate.id} mailDraft={candidate.mailDraft} />
    </article>
  );
}
