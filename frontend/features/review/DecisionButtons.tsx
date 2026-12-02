"use client";

import { useEffect, useRef } from "react";
import { PrimaryActionButton, SecondaryActionButton, VisuallyHidden } from "@rijkshuisstijl-community/components-react";
import { toErrorMessageProps } from "@/api/client";
import type { Decision } from "@/api/types";
import { ErrorMessage } from "@/components/ErrorMessage";
import type { DecisionState } from "./useDecision";

type DecisionButtonsProps = {
  /** Naam in de verborgen tekst van de knoppen, zodat een schermlezer hoort over wie het besluit gaat. */
  candidateName: string;
  /** Het huidige besluit (na een klik meteen bijgewerkt: optimistic update). */
  decision: Decision;
  /** Stand van het laatste besluit over deze kandidaat (useDecisionStates). */
  state?: DecisionState;
  onDecide: (decision: Exclude<Decision, "open">) => void;
};

// Hart van "mens beslist" (AI-verordening, AGENTS.md §3): direct zichtbaar, 1 klik (norm: max. 2).
// Bewust geen knop "alles goedkeuren" (featurekaart scherm 5). Scherm 5 en 6 gebruiken dezelfde knoppen.
// Na goedkeuren verdwijnt de knop "Goedkeuren" (er valt niets meer goed te keuren) en staat er "Goedgekeurd".
// De focus gaat dan naar die tekst: zo hoort een schermlezer dat het gelukt is en raakt het toetsenbord zijn plek niet kwijt.
export function DecisionButtons({ candidateName, decision, state, onDecide }: DecisionButtonsProps) {
  const statusRef = useRef<HTMLParagraphElement>(null);
  const focusStatusWhenApproved = useRef(false);
  const pending = state?.status === "pending";

  useEffect(() => {
    if (decision === "approved" && focusStatusWhenApproved.current) {
      focusStatusWhenApproved.current = false;
      statusRef.current?.focus();
    }
  }, [decision]);

  function decide(next: Exclude<Decision, "open">) {
    focusStatusWhenApproved.current = next === "approved";
    onDecide(next);
  }

  return (
    <div className="decision-buttons">
      {decision === "approved" && (
        // Gewone <p> met de classes van NL Design System Paragraph: die geeft geen ref door, en de focus moet hierheen.
        <p ref={statusRef} tabIndex={-1} className="nl-paragraph rhc-paragraph decision-buttons__status">
          <span aria-hidden="true">✓ </span>
          Goedgekeurd<VisuallyHidden>: {candidateName}</VisuallyHidden>
        </p>
      )}
      <div className="decision-buttons__actions">
        {decision !== "approved" && (
          <PrimaryActionButton type="button" disabled={pending} onClick={() => decide("approved")}>
            Goedkeuren<VisuallyHidden>: {candidateName}</VisuallyHidden>
          </PrimaryActionButton>
        )}
        <SecondaryActionButton type="button" disabled={pending} onClick={() => decide("rejected")}>
          {decision === "approved" ? "Toch afwijzen" : "Afwijzen"}
          <VisuallyHidden>: {candidateName}</VisuallyHidden>
        </SecondaryActionButton>
      </div>
      {state?.status === "error" && (
        // h3: de knoppen staan in een blok met een eigen h2 (de naam op scherm 5, "Jouw besluit" op scherm 6).
        <ErrorMessage {...toErrorMessageProps(state.error, "Besluit opslaan is mislukt")} headingLevel={3} />
      )}
    </div>
  );
}
