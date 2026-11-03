"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { FormFieldCheckboxOption, Paragraph } from "@rijkshuisstijl-community/components-react";
import { toErrorMessageProps } from "@/api/client";
import { getCandidates } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";
import { ErrorMessage } from "@/components/ErrorMessage";
import { LoadingStatus } from "@/components/LoadingStatus";
import { CandidateCard } from "./CandidateCard";

type CandidateListProps = {
  searchId: string;
};

// Filter is bewust alleen lokaal (sessionStorage), nooit in de database (plan §3, "Let op").
function filterStorageKey(searchId: string) {
  return `review-open-only:${searchId}`;
}

function readOpenOnly(searchId: string): boolean {
  if (typeof window === "undefined") return false;
  return window.sessionStorage.getItem(filterStorageKey(searchId)) === "true";
}

export function CandidateList({ searchId }: CandidateListProps) {
  const [openOnly, setOpenOnly] = useState(() => readOpenOnly(searchId));

  const candidates = useQuery({
    queryKey: queryKeys.candidates.list(searchId),
    queryFn: ({ signal }) => getCandidates(searchId, signal),
  });

  if (candidates.isPending) return <LoadingStatus text="Kandidaten worden geladen…" />;

  if (candidates.isError) {
    return <ErrorMessage {...toErrorMessageProps(candidates.error, "Kandidaten laden is mislukt")} />;
  }

  if (candidates.data.length === 0) {
    return <Paragraph>Nog geen kandidaten om te beoordelen.</Paragraph>;
  }

  const visible = candidates.data
    .filter((candidate) => !openOnly || candidate.decision === "open")
    .toSorted((a, b) => b.score - a.score);

  return (
    <div className="candidate-list">
      <FormFieldCheckboxOption
        label="Alleen openstaande kandidaten tonen"
        checked={openOnly}
        onChange={(event) => {
          const checked = event.currentTarget.checked;
          setOpenOnly(checked);
          window.sessionStorage.setItem(filterStorageKey(searchId), String(checked));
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
