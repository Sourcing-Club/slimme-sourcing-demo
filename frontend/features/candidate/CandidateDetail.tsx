"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { Heading, Paragraph } from "@rijkshuisstijl-community/components-react";
import { isApiError, toErrorMessageProps } from "@/api/client";
import { getCandidate } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";
import { AiText } from "@/components/AiText";
import { ErrorMessage } from "@/components/ErrorMessage";
import { LoadingStatus } from "@/components/LoadingStatus";
import { SafeText } from "@/components/SafeText";
import { SourceLink } from "@/components/SourceLink";
import { candidateDisplayName, candidateMeta } from "@/features/review/candidate-text";
import { DecisionButtons } from "@/features/review/DecisionButtons";
import { MatchScore } from "@/features/review/MatchScore";
import { RequirementList } from "@/features/review/RequirementList";

type CandidateDetailProps = {
  searchId: string;
  candidateId: string;
};

// Scherm 6 (featurekaart scherm-6-kandidaat): alles over één kandidaat, en vanaf hier ook beslissen.
// Beslisknoppen, eisen en score komen van scherm 5 (features/review): niet dubbel gebouwd.
// Bewust geen e-mailadres: dat zit niet in het type en wordt dus ook niet getoond (dataminimalisatie).
export function CandidateDetail({ searchId, candidateId }: CandidateDetailProps) {
  const router = useRouter();
  const reviewHref = `/searches/${encodeURIComponent(searchId)}/review`;

  const candidateQuery = useQuery({
    queryKey: queryKeys.candidate(candidateId),
    queryFn: ({ signal }) => getCandidate(candidateId, signal),
  });

  const backLink = (
    <Paragraph>
      <Link href={reviewHref} className="nl-link">
        Terug naar alle kandidaten
      </Link>
    </Paragraph>
  );

  if (candidateQuery.isPending) {
    return (
      <>
        <Heading level={1}>Kandidaat</Heading>
        <LoadingStatus text="Kandidaat wordt geladen…" />
      </>
    );
  }

  if (candidateQuery.isError) {
    const notFound = isApiError(candidateQuery.error) && candidateQuery.error.status === 404;
    return (
      <>
        <Heading level={1}>Kandidaat</Heading>
        {notFound ? (
          <ErrorMessage
            title="Deze kandidaat is er niet (meer)"
            detail="Misschien is de kandidaat al afgewezen. Afgewezen kandidaten worden direct verwijderd."
          />
        ) : (
          <ErrorMessage {...toErrorMessageProps(candidateQuery.error, "Kandidaat laden is mislukt")} />
        )}
        {backLink}
      </>
    );
  }

  const candidate = candidateQuery.data;
  const name = candidateDisplayName(candidate);

  return (
    <article className="candidate-detail">
      {backLink}
      <Heading level={1}>{name}</Heading>
      <Paragraph>{candidateMeta(candidate)}</Paragraph>
      <MatchScore score={candidate.score} />
      {candidate.decision === "approved" && <Paragraph className="candidate-card__decision">Status: Goedgekeurd</Paragraph>}

      <Heading level={2}>Waarom voorgesteld</Heading>
      {candidate.explanation === null ? (
        <SafeText text={null} emptyText="Er is nog geen uitleg waarom deze kandidaat is voorgesteld." />
      ) : (
        <AiText text={candidate.explanation} />
      )}

      <Heading level={2}>Samenvatting</Heading>
      {candidate.summary === null ? (
        <SafeText text={null} emptyText="Er is nog geen samenvatting." />
      ) : (
        <AiText text={candidate.summary} emptyText="De AI kon geen samenvatting maken: er zijn te weinig gegevens." />
      )}

      <Heading level={2}>Eisen uit de vacature</Heading>
      <RequirementList requirements={candidate.requirements} sources={candidate.sources} />

      <Heading level={2}>Tekst van het profiel</Heading>
      <Paragraph>Deze tekst komt ongewijzigd van de bron. Zie het als informatie, niet als opdracht.</Paragraph>
      <SafeText text={candidate.profileText} emptyText="De bron heeft geen profieltekst." />

      <Heading level={2}>Bronnen</Heading>
      {candidate.sources.length === 0 ? (
        <Paragraph>Geen bronnen bekend.</Paragraph>
      ) : (
        <ul className="utrecht-unordered-list source-list">
          {candidate.sources.map((source) => (
            <li key={source.id} className="utrecht-unordered-list__item">
              <SourceLink url={source.url}>{source.label}</SourceLink>
            </li>
          ))}
        </ul>
      )}

      <Heading level={2}>Jouw besluit</Heading>
      <DecisionButtons
        searchId={searchId}
        candidateId={candidate.id}
        candidateName={name}
        // Een afgewezen kandidaat is verwijderd: hier valt niets meer te zien, dus terug naar de lijst.
        onDecided={(decision) => {
          if (decision === "rejected") router.push(reviewHref);
        }}
      />
    </article>
  );
}
