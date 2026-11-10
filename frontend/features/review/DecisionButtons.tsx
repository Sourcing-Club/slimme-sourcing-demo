"use client";

import { PrimaryActionButton, SecondaryActionButton } from "@rijkshuisstijl-community/components-react";
import { toErrorMessageProps } from "@/api/client";
import type { Decision } from "@/api/types";
import { ErrorMessage } from "@/components/ErrorMessage";
import { useDecision } from "./useDecision";

type DecisionButtonsProps = {
  searchId: string;
  candidateId: string;
  /** Naam in de verborgen tekst van de knoppen, zodat een schermlezer hoort over wie het besluit gaat. */
  candidateName: string;
  /** Wordt aangeroepen als het besluit is opgeslagen (scherm 6 gaat na afwijzen terug naar de lijst). */
  onDecided?: (decision: Exclude<Decision, "open">) => void;
};

// Hart van "mens beslist" (AI-verordening, AGENTS.md §3): direct zichtbaar, 1 klik (norm: max. 2).
// Bewust geen knop "alles goedkeuren" (featurekaart scherm 5).
export function DecisionButtons({ searchId, candidateId, candidateName, onDecided }: DecisionButtonsProps) {
  const decide = useDecision(searchId);

  function save(decision: Exclude<Decision, "open">) {
    decide.mutate({ candidateId, update: { decision } }, { onSuccess: () => onDecided?.(decision) });
  }

  return (
    <div className="decision-buttons">
      <div className="decision-buttons__actions">
        <PrimaryActionButton type="button" disabled={decide.isPending} onClick={() => save("approved")}>
          Goedkeuren<span className="rhc-visually-hidden">: {candidateName}</span>
        </PrimaryActionButton>
        <SecondaryActionButton type="button" disabled={decide.isPending} onClick={() => save("rejected")}>
          Afwijzen<span className="rhc-visually-hidden">: {candidateName}</span>
        </SecondaryActionButton>
      </div>
      {decide.isError && <ErrorMessage {...toErrorMessageProps(decide.error, "Besluit opslaan is mislukt")} />}
    </div>
  );
}
