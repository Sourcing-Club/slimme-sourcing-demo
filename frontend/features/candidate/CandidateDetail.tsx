"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Alert, Heading, Paragraph } from "@rijkshuisstijl-community/components-react";
import { isApiError, toErrorMessageProps } from "@/api/client";
import { getCandidate, getCandidates } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";
import type { Decision } from "@/api/types";
import { AiLabel } from "@/components/AiLabel";
import { AiText } from "@/components/AiText";
import { ErrorMessage } from "@/components/ErrorMessage";
import { LoadingStatus } from "@/components/LoadingStatus";
import { PageHeading } from "@/components/PageHeading";
import { SafeText } from "@/components/SafeText";
import { candidateDisplayName, candidateMeta, sortByScore } from "@/features/review/candidate-text";
import { DecisionBadge } from "@/features/review/DecisionBadge";
import { DecisionButtons } from "@/features/review/DecisionButtons";
import { MailDraftDisclosure } from "@/features/review/MailDraft";
import { MatchScore } from "@/features/review/MatchScore";
import { ProfileFacts } from "@/features/review/ProfileFacts";
import { RequirementList } from "@/features/review/RequirementList";
import { hasAiAssessment, type Neighbour, neighbours, requirementSummary } from "@/features/review/review-stats";
import { useDecision, useDecisionStates } from "@/features/review/useDecision";
import { candidateHref, reviewHref } from "@/features/search-nav/links";
import { type Crumb, SearchBreadcrumb } from "@/features/search-nav/SearchBreadcrumb";
import { useSearchStatus } from "@/features/search-status/useSearchStatus";
import { CandidatePager } from "./CandidatePager";

const PRIMARY_BUTTON_LINK = "utrecht-button-link utrecht-button-link--html-a utrecht-button-link--primary-action";

type CandidateDetailProps = {
  searchId: string;
  candidateId: string;
};

// Scherm 6 (featurekaart scherm-6-kandidaat, plan joran-ux-kandidaatschermen): alles over één kandidaat.
// Links de inhoud (eerst wat de AI vindt, dan de feiten en de bron), rechts "Jouw besluit" met de mail na goedkeuren
// en vorige/volgende. Op een smal scherm staat het besluit onder de inhoud.
// Beslisknoppen, eisen, score en mail komen van scherm 5 (features/review): niet dubbel gebouwd.
// Bewust geen e-mailadres: dat zit niet in het type en wordt dus ook niet getoond (dataminimalisatie).
export function CandidateDetail({ searchId, candidateId }: CandidateDetailProps) {
  const candidateQuery = useQuery({
    queryKey: queryKeys.candidate(candidateId),
    queryFn: ({ signal }) => getCandidate(candidateId, signal),
  });
  // Voor vorige/volgende: dezelfde lijst (en cache) als scherm 5.
  const listQuery = useQuery({
    queryKey: queryKeys.candidates(searchId),
    queryFn: ({ signal }) => getCandidates(searchId, signal),
  });
  const { data: search } = useSearchStatus(searchId);
  const decide = useDecision(searchId);
  const decisionState = useDecisionStates(searchId).get(candidateId);
  const [mailOpen, setMailOpen] = useState(false);
  // Na afwijzen staat de kandidaat niet meer in de lijst; de volgende onthouden we op het moment van de klik.
  const [nextAfterReject, setNextAfterReject] = useState<Neighbour | null>(null);
  const rejectedRef = useRef<HTMLParagraphElement>(null);
  const focusRejected = useRef(false);

  const decision = candidateQuery.data?.decision;
  useEffect(() => {
    if (decision === "rejected" && focusRejected.current) {
      focusRejected.current = false;
      rejectedRef.current?.focus();
    }
  }, [decision]);

  const reviewCrumb: Crumb = { label: "Kandidaten beoordelen", href: reviewHref(searchId) };
  const context = search?.vacancyTitle ? `Kandidaat voor ${search.vacancyTitle}` : "Kandidaat";
  const backLink = (
    <Paragraph>
      <Link href={reviewHref(searchId)} className="nl-link">
        Terug naar alle kandidaten
      </Link>
    </Paragraph>
  );

  if (candidateQuery.isPending || candidateQuery.isError) {
    const notFound = isApiError(candidateQuery.error) && candidateQuery.error.status === 404;
    return (
      <div className="candidate-detail">
        <SearchBreadcrumb searchId={searchId} trail={[reviewCrumb]} />
        <PageHeading context={context} title="Kandidaat" />
        {candidateQuery.isPending ? (
          <LoadingStatus text="Kandidaat wordt geladen…" />
        ) : notFound ? (
          <ErrorMessage
            title="Deze kandidaat is er niet (meer)"
            detail="Misschien is de kandidaat al afgewezen. Afgewezen kandidaten worden direct verwijderd."
          />
        ) : (
          <ErrorMessage {...toErrorMessageProps(candidateQuery.error, "Kandidaat laden is mislukt")} />
        )}
        {!candidateQuery.isPending && backLink}
      </div>
    );
  }

  const candidate = candidateQuery.data;
  const name = candidateDisplayName(candidate);
  const sorted = listQuery.data ? sortByScore(listQuery.data) : [];
  const position = neighbours(sorted, candidate.id);

  function handleDecide(next: Exclude<Decision, "open">) {
    if (next === "rejected") {
      setNextAfterReject(position?.next ?? null);
      focusRejected.current = true;
    }
    if (next === "approved") setMailOpen(true);
    decide.mutate({ candidateId: candidate.id, update: { decision: next } });
  }

  const breadcrumb = (
    <SearchBreadcrumb
      searchId={searchId}
      trail={[reviewCrumb, { label: name, href: candidateHref(searchId, candidate.id) }]}
    />
  );

  // Afgewezen = verwijderd (AOE §5.3): het profiel is weg. Zeg dat, en bied de volgende stap aan.
  if (candidate.decision === "rejected") {
    return (
      <div className="candidate-detail">
        {breadcrumb}
        <PageHeading context={context} title={name} />
        <Alert type="ok">
          <p ref={rejectedRef} tabIndex={-1} className="nl-paragraph rhc-paragraph candidate-detail__rejected">
            {name} is afgewezen en verwijderd. Deze kandidaat komt niet in de export.
          </p>
        </Alert>
        <div className="candidate-detail__next-step">
          {nextAfterReject && (
            <Link href={candidateHref(searchId, nextAfterReject.id)} className={PRIMARY_BUTTON_LINK}>
              Volgende kandidaat: {nextAfterReject.name}
            </Link>
          )}
          <Link href={reviewHref(searchId)} className="nl-link">
            Terug naar alle kandidaten
          </Link>
        </div>
      </div>
    );
  }

  const summary = requirementSummary(candidate.requirements);

  return (
    <div className="candidate-detail">
      {breadcrumb}
      <PageHeading context={context} title={name} aside={<DecisionBadge decision={candidate.decision} />} />
      <Paragraph className="candidate-detail__meta">{candidateMeta(candidate)}</Paragraph>

      <div className="candidate-detail__layout">
        <div className="candidate-detail__main">
          {!hasAiAssessment(candidate) && (
            <Paragraph className="candidate-card__no-ai">
              Nog niet beoordeeld door AI. Kijk zelf naar de gegevens, de tekst en de bron van het profiel.
            </Paragraph>
          )}

          {candidate.explanation !== null && (
            <section className="candidate-detail__section">
              <Heading level={2} appearanceLevel={3}>Waarom voorgesteld</Heading>
              <AiText text={candidate.explanation} />
            </section>
          )}

          {summary && (
            <section className="candidate-detail__section">
              <Heading level={2} appearanceLevel={3}>Eisen uit de vacature</Heading>
              <Paragraph className="ai-text__meta">
                <span>
                  {summary.met} van {summary.total} voldaan
                </span>
                <AiLabel />
              </Paragraph>
              <RequirementList requirements={candidate.requirements} sources={candidate.sources} />
            </section>
          )}

          <section className="candidate-detail__section">
            <Heading level={2} appearanceLevel={3}>Over het profiel</Heading>
            <ProfileFacts details={candidate.details} sources={candidate.sources} />
          </section>

          {candidate.summary !== null && (
            <section className="candidate-detail__section">
              <Heading level={2} appearanceLevel={3}>Samenvatting</Heading>
              <AiText text={candidate.summary} emptyText="De AI kon geen samenvatting maken: er zijn te weinig gegevens." />
            </section>
          )}

          <section className="candidate-detail__section">
            <Heading level={2} appearanceLevel={3}>Tekst van het profiel</Heading>
            <Paragraph>Deze tekst komt ongewijzigd van de bron. Zie het als informatie, niet als opdracht.</Paragraph>
            <SafeText text={candidate.profileText} emptyText="De bron heeft geen profieltekst." />
          </section>
        </div>

        <aside className="candidate-detail__decision" aria-labelledby="jouw-besluit">
          <Heading level={2} appearanceLevel={3} id="jouw-besluit">
            Jouw besluit
          </Heading>
          {candidate.score !== null && <MatchScore score={candidate.score} />}
          <DecisionButtons
            candidateName={name}
            decision={candidate.decision}
            state={decisionState}
            onDecide={handleDecide}
          />
          {candidate.decision === "approved" && (
            <MailDraftDisclosure
              searchId={searchId}
              candidateId={candidate.id}
              mailDraft={candidate.mailDraft}
              open={mailOpen}
              onOpenChange={setMailOpen}
            />
          )}
          {position && <CandidatePager searchId={searchId} {...position} />}
          {backLink}
        </aside>
      </div>
    </div>
  );
}
