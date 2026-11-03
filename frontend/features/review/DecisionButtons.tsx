"use client";

import { PrimaryActionButton, SecondaryActionButton } from "@rijkshuisstijl-community/components-react";
import { toErrorMessageProps } from "@/api/client";
import { ErrorMessage } from "@/components/ErrorMessage";
import { useDecision } from "./useDecision";

type DecisionButtonsProps = {
  searchId: string;
  candidateId: string;
};

// Hart van "mens beslist" (AI-verordening, AGENTS.md §3): direct zichtbaar, 1 klik.
// Bewust geen knop "alles goedkeuren" (featurekaart scherm-5).
export function DecisionButtons({ searchId, candidateId }: DecisionButtonsProps) {
  const decide = useDecision(searchId);

  return (
    <div className="decision-buttons">
      <div className="decision-buttons__actions">
        <PrimaryActionButton
          type="button"
          disabled={decide.isPending}
          onClick={() => decide.mutate({ candidateId, update: { decision: "approved" } })}
        >
          Goedkeuren
        </PrimaryActionButton>
        <SecondaryActionButton
          type="button"
          disabled={decide.isPending}
          onClick={() => decide.mutate({ candidateId, update: { decision: "rejected" } })}
        >
          Afwijzen
        </SecondaryActionButton>
      </div>
      {decide.isError && <ErrorMessage {...toErrorMessageProps(decide.error, "Besluit opslaan is mislukt")} />}
    </div>
  );
}
