"use client";

import { Fragment, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Paragraph } from "@rijkshuisstijl-community/components-react";
import { toErrorMessageProps } from "@/api/client";
import { getCandidates } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";
import type { Candidate, Decision } from "@/api/types";
import { ErrorMessage } from "@/components/ErrorMessage";
import { LoadingStatus } from "@/components/LoadingStatus";
import { searchHref } from "@/features/search-nav/links";
import { CandidateCard, candidateHeadingId } from "./CandidateCard";
import { candidateDisplayName, sortByScore } from "./candidate-text";
import { matchesFilter, readFilter, ReviewFilter, type ReviewFilterValue, storeFilter } from "./ReviewFilter";
import { ReviewProgress } from "./ReviewProgress";
import { reviewCounts } from "./review-stats";
import { useDecision, useDecisionStates } from "./useDecision";

type CandidateListProps = {
  searchId: string;
};

/** Een kaart die net uit beeld ging (afgewezen, of goedgekeurd terwijl je alleen "Te beoordelen" ziet). */
type Departed = {
  candidateId: string;
  name: string;
  decision: Exclude<Decision, "open">;
  /** De kaart erboven, zodat de melding op dezelfde plek staat. `null`: bovenaan. */
  afterId: string | null;
};

function departedText({ name, decision }: Departed): string {
  return decision === "rejected"
    ? `${name} is afgewezen en verwijderd.`
    : `${name} is goedgekeurd en staat nu bij "Goedgekeurd".`;
}

// Scherm 5 (featurekaart scherm-5-beoordelen, plan joran-ux-kandidaatschermen): de stand en de volgende stap bovenaan,
// een filter met aantallen, en per kandidaat een korte kaart. Verdwijnt een kaart na een besluit, dan staat er op die
// plek een melding en gaat de focus daarheen: zo raakt toetsenbord of schermlezer zijn plek niet kwijt.
export function CandidateList({ searchId }: CandidateListProps) {
  const [filter, setFilter] = useState<ReviewFilterValue>(() => readFilter(searchId));
  const [departed, setDeparted] = useState<Departed | null>(null);
  const departedRef = useRef<HTMLParagraphElement>(null);
  const focusDeparted = useRef(false);

  const candidates = useQuery({
    queryKey: queryKeys.candidates(searchId),
    queryFn: ({ signal }) => getCandidates(searchId, signal),
  });
  const decide = useDecision(searchId);
  const decisionStates = useDecisionStates(searchId);

  // Mislukt het besluit, dan komt de kaart terug (useDecision draait het terug). De melding klopt dan niet meer.
  const departedFailed = departed !== null && decisionStates.get(departed.candidateId)?.status === "error";

  useEffect(() => {
    if (departed && !departedFailed && focusDeparted.current) {
      focusDeparted.current = false;
      departedRef.current?.focus();
    }
  }, [departed, departedFailed]);

  useEffect(() => {
    // De kaart is terug met een foutmelding: focus op de naam, zodat de recruiter ziet om wie het gaat.
    if (departedFailed && departed) document.getElementById(candidateHeadingId(departed.candidateId))?.focus();
  }, [departedFailed, departed]);

  if (candidates.isPending) return <LoadingStatus text="Kandidaten worden geladen…" />;

  if (candidates.isError) {
    return <ErrorMessage {...toErrorMessageProps(candidates.error, "Kandidaten laden is mislukt")} />;
  }

  if (candidates.data.length === 0) {
    return (
      <div className="candidate-list">
        <Paragraph>Er zijn geen kandidaten (meer) om te beoordelen. Afgewezen kandidaten zijn verwijderd.</Paragraph>
        <Paragraph>
          <Link href={searchHref(searchId)} className="nl-link">
            Terug naar de zoekopdracht
          </Link>
        </Paragraph>
      </div>
    );
  }

  const counts = reviewCounts(candidates.data);
  const visible = sortByScore(candidates.data.filter((candidate) => matchesFilter(candidate, filter)));
  const showDeparted = departed !== null && !departedFailed;
  const departedAtTop = showDeparted && !visible.some((candidate) => candidate.id === departed.afterId);

  function handleDecide(candidate: Candidate, decision: Exclude<Decision, "open">) {
    const leavesView = decision === "rejected" || !matchesFilter({ decision }, filter);
    if (leavesView) {
      const index = visible.findIndex((c) => c.id === candidate.id);
      setDeparted({
        candidateId: candidate.id,
        name: candidateDisplayName(candidate),
        decision,
        afterId: index > 0 ? visible[index - 1].id : null,
      });
      focusDeparted.current = true;
    } else if (departed) {
      setDeparted(null);
    }
    decide.mutate({ candidateId: candidate.id, update: { decision } });
  }

  function changeFilter(value: ReviewFilterValue) {
    setFilter(value);
    storeFilter(searchId, value);
    setDeparted(null);
  }

  const departedNotice = showDeparted && (
    // Gewone <p> met de classes van NL Design System Paragraph: die geeft geen ref door, en de focus moet hierheen.
    <p ref={departedRef} tabIndex={-1} className="nl-paragraph rhc-paragraph candidate-list__departed">
      {departedText(departed)}
    </p>
  );

  return (
    <div className="candidate-list">
      <ReviewProgress searchId={searchId} counts={counts} />
      <Paragraph className="candidate-list__intro">
        Beoordeel elke kandidaat zelf. De app keurt niemand goed en verstuurt geen mail.
      </Paragraph>
      <ReviewFilter value={filter} counts={counts} onChange={changeFilter} />

      {departedAtTop && departedNotice}
      {visible.length === 0 ? (
        <Paragraph>
          {filter === "open" ? "Er zijn geen kandidaten meer te beoordelen." : "Je hebt nog niemand goedgekeurd."}
        </Paragraph>
      ) : (
        visible.map((candidate) => (
          <Fragment key={candidate.id}>
            <CandidateCard
              searchId={searchId}
              candidate={candidate}
              decisionState={decisionStates.get(candidate.id)}
              onDecide={(decision) => handleDecide(candidate, decision)}
            />
            {showDeparted && !departedAtTop && departed.afterId === candidate.id && departedNotice}
          </Fragment>
        ))
      )}
    </div>
  );
}
