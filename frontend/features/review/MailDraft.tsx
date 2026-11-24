"use client";

import { useState } from "react";
import { FormFieldTextarea, SecondaryActionButton } from "@rijkshuisstijl-community/components-react";
import { toErrorMessageProps } from "@/api/client";
import { AiLabel } from "@/components/AiLabel";
import { ErrorMessage } from "@/components/ErrorMessage";
import { useDecision } from "./useDecision";

/** Zelfde grens als de backend hoort te hebben; langer weigert de (nep-)backend met 422. */
export const MAX_MAIL_LENGTH = 5000;

type MailDraftProps = {
  searchId: string;
  candidateId: string;
  /** Het voorstel van de AI, of `null` als er (nog) geen voorstel is. */
  mailDraft: string | null;
};

// Mailvoorstel: eerst door AI gemaakt (AI-label), de recruiter past het aan. Geen verzendknop:
// de app verstuurt nooit zelf een mail (AGENTS.md §3). Opslaan gaat via dezelfde PATCH als een besluit.
// De tekst staat in een tekstvak en wordt dus nooit als HTML getoond.
export function MailDraft({ searchId, candidateId, mailDraft }: MailDraftProps) {
  const saved = mailDraft ?? "";
  const [value, setValue] = useState(saved);
  const save = useDecision(searchId);
  const tooLong = value.length > MAX_MAIL_LENGTH;

  return (
    <div className="mail-draft">
      {/* Was er een voorstel van de AI, dan blijft het label staan, ook na aanpassen: het begon als AI-tekst. */}
      {saved !== "" && <AiLabel />}
      <FormFieldTextarea
        label="Mailvoorstel"
        description={
          saved === ""
            ? "Er is nog geen voorstel. Schrijf zelf een bericht en noem waar je de kandidaat vond. De app verstuurt niets automatisch."
            : "Pas de tekst aan voordat je hem zelf verstuurt. Laat staan waar je de kandidaat vond. De app verstuurt niets automatisch."
        }
        value={value}
        onChange={(event) => setValue(event.currentTarget.value)}
        rows={8}
        invalid={tooLong}
        errorMessage={tooLong ? `De tekst is te lang. Gebruik maximaal ${MAX_MAIL_LENGTH} tekens.` : undefined}
      />
      <SecondaryActionButton
        type="button"
        disabled={save.isPending || value === saved || tooLong}
        onClick={() => save.mutate({ candidateId, update: { mailDraft: value } })}
      >
        Wijziging opslaan
      </SecondaryActionButton>
      {save.isSuccess && value === saved && <p role="status">De wijziging is opgeslagen.</p>}
      {save.isError && <ErrorMessage {...toErrorMessageProps(save.error, "Opslaan is mislukt")} headingLevel={3} />}
    </div>
  );
}

type MailDraftDisclosureProps = MailDraftProps & {
  open: boolean;
  onOpenChange: (open: boolean) => void;
};

// Het mailvoorstel als uitklapblok, alleen bij een goedgekeurde kandidaat (besluit Joran, 24-11-2026): je mailt
// alleen wie je goedkeurt, en zo blijft de kaart kort. <details> werkt zonder JavaScript met toetsenbord en schermlezer.
export function MailDraftDisclosure({ open, onOpenChange, ...mailDraft }: MailDraftDisclosureProps) {
  return (
    <details className="mail-disclosure" open={open} onToggle={(event) => onOpenChange(event.currentTarget.open)}>
      <summary className="mail-disclosure__summary">Benaderingsmail bekijken en aanpassen</summary>
      <div className="mail-disclosure__content">
        <MailDraft {...mailDraft} />
      </div>
    </details>
  );
}
