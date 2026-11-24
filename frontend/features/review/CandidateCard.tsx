"use client";

import { useId, useState } from "react";
import Link from "next/link";
import { Heading, Paragraph, VisuallyHidden } from "@rijkshuisstijl-community/components-react";
import type { Candidate, Decision } from "@/api/types";
import { AiLabel } from "@/components/AiLabel";
import { AiText } from "@/components/AiText";
import { candidateHref } from "@/features/search-nav/links";
import { candidateDisplayName, candidateMeta } from "./candidate-text";
import { DecisionBadge } from "./DecisionBadge";
import { DecisionButtons } from "./DecisionButtons";
import { MailDraftDisclosure } from "./MailDraft";
import { MatchScore } from "./MatchScore";
import { ProfileFacts } from "./ProfileFacts";
import { RequirementList } from "./RequirementList";
import { hasAiAssessment, requirementSummary } from "./review-stats";
import type { DecisionState } from "./useDecision";

/** Id van de naam (h2) van een kaart. De lijst zet de focus hierop als een afgewezen kandidaat terugkomt. */
export function candidateHeadingId(candidateId: string) {
  return `kandidaat-${candidateId}`;
}

type CandidateCardProps = {
  searchId: string;
  candidate: Candidate;
  /** Stand van het laatste besluit (bezig, fout). */
  decisionState?: DecisionState;
  onDecide: (decision: Exclude<Decision, "open">) => void;
};

// Eén kandidaat op scherm 5, met alleen wat de recruiter nodig heeft om te beslissen (plan docs/plannen/joran-ux-kandidaatschermen.md):
// wie het is, wat de AI ervan vindt, de feiten van het profiel met de bron, en de knoppen. De rest staat op scherm 6.
// Naam, functie en plaats komen van de bron: React toont ze als platte tekst, nooit als HTML.
export function CandidateCard({ searchId, candidate, decisionState, onDecide }: CandidateCardProps) {
  const name = candidateDisplayName(candidate);
  const headingId = candidateHeadingId(candidate.id);
  const requirementsId = useId();
  const [mailOpen, setMailOpen] = useState(false);
  const summary = requirementSummary(candidate.requirements);
  const assessedByAi = hasAiAssessment(candidate);

  function decide(decision: Exclude<Decision, "open">) {
    // Na goedkeuren is de mail de volgende stap: dan klapt die meteen open.
    if (decision === "approved") setMailOpen(true);
    onDecide(decision);
  }

  return (
    <article className="candidate-card" aria-labelledby={headingId}>
      <div className="candidate-card__header">
        <Heading level={2} id={headingId} tabIndex={-1} className="candidate-card__name">
          {name}
        </Heading>
        <DecisionBadge decision={candidate.decision} />
      </div>
      <Paragraph className="candidate-card__meta">{candidateMeta(candidate)}</Paragraph>

      {assessedByAi ? (
        <>
          {candidate.score !== null && <MatchScore score={candidate.score} />}
          {candidate.explanation !== null && <AiText title="Waarom voorgesteld" text={candidate.explanation} />}
          {summary && (
            <section className="candidate-card__requirements" aria-labelledby={requirementsId}>
              <div className="ai-text__meta">
                <Heading level={3} id={requirementsId} appearanceLevel={5}>
                  Eisen uit de vacature: {summary.met} van {summary.total} voldaan
                </Heading>
                {/* Eén label voor het hele blok: de status per eis is ook een oordeel van de AI. */}
                <AiLabel />
              </div>
              <RequirementList compact requirements={candidate.requirements} sources={candidate.sources} />
            </section>
          )}
        </>
      ) : (
        <Paragraph className="candidate-card__no-ai">
          Nog niet beoordeeld door AI. Kijk zelf naar de gegevens en de bron van het profiel.
        </Paragraph>
      )}

      {/* Zonder uitleg van de AI is de tekst van het profiel het beste wat er is: dan staat die er ook bij. */}
      <ProfileFacts
        details={candidate.details}
        sources={candidate.sources}
        profileText={candidate.explanation === null ? candidate.profileText : undefined}
      />

      <div className="candidate-card__actions">
        <DecisionButtons candidateName={name} decision={candidate.decision} state={decisionState} onDecide={decide} />
        <Link href={candidateHref(searchId, candidate.id)} className="nl-link candidate-card__details-link">
          Bekijk het hele profiel<VisuallyHidden> van {name}</VisuallyHidden>
        </Link>
      </div>

      {candidate.decision === "approved" && (
        <MailDraftDisclosure
          searchId={searchId}
          candidateId={candidate.id}
          mailDraft={candidate.mailDraft}
          open={mailOpen}
          onOpenChange={setMailOpen}
        />
      )}
    </article>
  );
}
