"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { FormFieldCheckboxOption, Paragraph } from "@rijkshuisstijl-community/components-react";
import { toErrorMessageProps } from "@/api/client";
import { getCandidates } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";
import { ErrorMessage } from "@/components/ErrorMessage";
import { LoadingStatus } from "@/components/LoadingStatus";
import { CandidateCard } from "./CandidateCard";
import { sortByScore } from "./candidate-text";

type CandidateListProps = {
  searchId: string;
};

// Het filter staat alleen in sessionStorage, nooit in de database (featurekaart scherm 5, "Let op").
function filterStorageKey(searchId: string) {
  return `review-open-only:${searchId}`;
}

// sessionStorage kan uit staan (privémodus, beleid). Dan werkt het filter nog wel, alleen wordt het niet onthouden.
function readOpenOnly(searchId: string): boolean {
  try {
    return window.sessionStorage.getItem(filterStorageKey(searchId)) === "true";
  } catch {
    return false;
  }
}

function storeOpenOnly(searchId: string, openOnly: boolean) {
  try {
    window.sessionStorage.setItem(filterStorageKey(searchId), String(openOnly));
  } catch {
    // Niet erg: het filter geldt dan alleen tot je de pagina verlaat.
  }
}

export function CandidateList({ searchId }: CandidateListProps) {
  const [openOnly, setOpenOnly] = useState(() => readOpenOnly(searchId));

  const candidates = useQuery({
    queryKey: queryKeys.candidates(searchId),
    queryFn: ({ signal }) => getCandidates(searchId, signal),
  });

  if (candidates.isPending) return <LoadingStatus text="Kandidaten worden geladen…" />;

  if (candidates.isError) {
    return <ErrorMessage {...toErrorMessageProps(candidates.error, "Kandidaten laden is mislukt")} />;
  }

  if (candidates.data.length === 0) {
    return <Paragraph>Er zijn geen kandidaten om te beoordelen.</Paragraph>;
  }

  const approvedCount = candidates.data.filter((candidate) => candidate.decision === "approved").length;
  const visible = sortByScore(candidates.data.filter((candidate) => !openOnly || candidate.decision === "open"));

  return (
    <div className="candidate-list">
      <Paragraph>
        {candidates.data.length} {candidates.data.length === 1 ? "kandidaat" : "kandidaten"}, waarvan {approvedCount}{" "}
        goedgekeurd. Jij beslist: de app keurt niemand zelf goed.
      </Paragraph>
      {approvedCount > 0 && (
        <Paragraph>
          <Link href={`/searches/${encodeURIComponent(searchId)}/export`} className="nl-link">
            Goedgekeurde kandidaten exporteren naar Word
          </Link>
        </Paragraph>
      )}
      <FormFieldCheckboxOption
        label="Alleen openstaande kandidaten tonen"
        checked={openOnly}
        onChange={(event) => {
          const checked = event.currentTarget.checked;
          setOpenOnly(checked);
          storeOpenOnly(searchId, checked);
        }}
      />

      {visible.length === 0 ? (
        <Paragraph>Geen openstaande kandidaten meer.</Paragraph>
      ) : (
        visible.map((candidate) => <CandidateCard key={candidate.id} searchId={searchId} candidate={candidate} />)
      )}
    </div>
  );
}
