"use client";

import { useState } from "react";
import { FormFieldTextarea, SecondaryActionButton } from "@rijkshuisstijl-community/components-react";
import { toErrorMessageProps } from "@/api/client";
import { AiLabel } from "@/components/AiLabel";
import { ErrorMessage } from "@/components/ErrorMessage";
import { useDecision } from "./useDecision";

type MailDraftProps = {
  searchId: string;
  candidateId: string;
  mailDraft: string;
};

// Mailvoorstel: eerst door AI gemaakt (AI-label), de recruiter past het aan. Geen verzendknop:
// de app verstuurt nooit zelf een mail (AGENTS.md §3). Opslaan gaat via dezelfde PATCH als een besluit.
export function MailDraft({ searchId, candidateId, mailDraft }: MailDraftProps) {
  const [value, setValue] = useState(mailDraft);
  const decide = useDecision(searchId);

  return (
    <div className="mail-draft">
      <AiLabel />
      <FormFieldTextarea
        label="Mailvoorstel"
        description="Pas de tekst aan voordat je hem zelf verstuurt. De app verstuurt niets automatisch."
        value={value}
        onChange={(event) => setValue(event.currentTarget.value)}
        rows={8}
      />
      <SecondaryActionButton
        type="button"
        disabled={decide.isPending || value === mailDraft}
        onClick={() => decide.mutate({ candidateId, update: { mailDraft: value } })}
      >
        Wijziging opslaan
      </SecondaryActionButton>
      {decide.isError && <ErrorMessage {...toErrorMessageProps(decide.error, "Opslaan is mislukt")} />}
    </div>
  );
}
