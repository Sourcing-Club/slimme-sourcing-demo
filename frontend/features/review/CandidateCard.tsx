import Link from "next/link";
import { Heading, Paragraph } from "@rijkshuisstijl-community/components-react";
import type { Candidate } from "@/api/types";
import { AiText } from "@/components/AiText";
import { SafeText } from "@/components/SafeText";
import { candidateDisplayName, candidateMeta } from "./candidate-text";
import { DecisionButtons } from "./DecisionButtons";
import { MailDraft } from "./MailDraft";
import { MatchScore } from "./MatchScore";
import { RequirementList } from "./RequirementList";

type CandidateCardProps = {
  searchId: string;
  candidate: Candidate;
};

// Eén kandidaat, met alles wat de recruiter nodig heeft om te beslissen (featurekaart scherm 5).
// Naam, functie en land komen van de bron: React toont ze als platte tekst, nooit als HTML.
export function CandidateCard({ searchId, candidate }: CandidateCardProps) {
  const name = candidateDisplayName(candidate);
  const detailHref = `/searches/${encodeURIComponent(searchId)}/candidates/${encodeURIComponent(candidate.id)}`;

  return (
    <article className="candidate-card" aria-label={name}>
      <Heading level={2}>{name}</Heading>
      <Paragraph className="candidate-card__meta">{candidateMeta(candidate)}</Paragraph>
      <MatchScore score={candidate.score} />
      {candidate.decision === "approved" && <Paragraph className="candidate-card__decision">Status: Goedgekeurd</Paragraph>}

      {candidate.explanation === null ? (
        <SafeText text={null} emptyText="Er is nog geen uitleg waarom deze kandidaat is voorgesteld." />
      ) : (
        <AiText title="Waarom voorgesteld" text={candidate.explanation} />
      )}

      <Heading level={3}>Eisen uit de vacature</Heading>
      <RequirementList requirements={candidate.requirements} sources={candidate.sources} />

      <DecisionButtons searchId={searchId} candidateId={candidate.id} candidateName={name} />
      <Paragraph>
        <Link href={detailHref} className="nl-link">
          Alle details<span className="rhc-visually-hidden"> van {name}</span>
        </Link>
      </Paragraph>

      <Heading level={3}>Benaderingsmail</Heading>
      <MailDraft searchId={searchId} candidateId={candidate.id} mailDraft={candidate.mailDraft} />
    </article>
  );
}
