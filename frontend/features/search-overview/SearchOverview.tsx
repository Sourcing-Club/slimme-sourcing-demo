"use client";

import { useId, useRef } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  Paragraph,
  SecondaryActionButton,
  Table,
  TableBody,
  TableCaption,
  TableCell,
  TableHeader,
  TableHeaderCell,
  TableRow,
} from "@rijkshuisstijl-community/components-react";
import { toErrorMessageProps } from "@/api/client";
import { getSearches } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";
import type { SearchSummary } from "@/api/types";
import { ErrorMessage } from "@/components/ErrorMessage";
import { LoadingStatus } from "@/components/LoadingStatus";
import { StatusLabel } from "@/components/StatusLabel";
import { formatDate, retentionText } from "./format";

// De status ververst via polling (AOE §5.2 en H7). Niet sneller dan nodig (featurekaart scherm 4: 2–3 s).
const POLL_INTERVAL_MS = 3_000;

/** Aantal kandidaten pas als de zoekopdracht klaar is; anders een streepje, zoals in de wireframe. */
function CandidateCount({ search }: { search: SearchSummary }) {
  if (search.status === "done") return search.candidateCount;
  return (
    <>
      <span aria-hidden="true">–</span>
      <span className="rhc-visually-hidden">
        {search.status === "failed" ? "Geen kandidaten" : "Nog geen kandidaten"}
      </span>
    </>
  );
}

/** Opnieuw laden mislukt: melding boven de laatst bekende lijst. De recruiter kiest zelf wanneer het opnieuw mag. */
function RefreshFailed({ error, onRetry }: { error: unknown; onRetry: () => void }) {
  return (
    <div className="refresh-failed">
      <ErrorMessage
        title="De lijst kon niet worden bijgewerkt"
        detail="Je ziet de laatst bekende status."
        correlationId={toErrorMessageProps(error).correlationId}
      />
      <SecondaryActionButton type="button" onClick={onRetry}>
        Opnieuw proberen
      </SecondaryActionButton>
    </div>
  );
}

export function SearchOverview() {
  const captionId = useId();
  const tableRef = useRef<HTMLDivElement>(null);
  const searchesQuery = useQuery({
    queryKey: queryKeys.searches,
    queryFn: ({ signal }) => getSearches(signal),
    // Alleen zolang er een zoekopdracht bezig is. Bij een verborgen tabblad pauzeert TanStack Query dit zelf.
    // Na een fout niet automatisch verder: elke mislukte poll gaf anders een nieuwe foutmelding voor de schermlezer.
    refetchInterval: (query) =>
      !query.state.error && query.state.data?.some((search) => search.status === "running") ? POLL_INTERVAL_MS : false,
  });

  // Gelukt: de knop "Opnieuw proberen" verdwijnt. Focus naar de tabel, anders valt die terug naar het begin van de pagina.
  async function retry() {
    const result = await searchesQuery.refetch();
    if (result.isSuccess) tableRef.current?.focus();
  }

  if (searchesQuery.isPending) return <LoadingStatus text="Zoekopdrachten laden…" />;

  // De eerste keer laden mislukt: er is nog geen lijst om te tonen.
  if (searchesQuery.isLoadingError) {
    return <ErrorMessage {...toErrorMessageProps(searchesQuery.error, "Zoekopdrachten laden mislukt")} />;
  }

  const refreshFailed = searchesQuery.isRefetchError && (
    <RefreshFailed error={searchesQuery.error} onRetry={() => void retry()} />
  );

  if (searchesQuery.data.length === 0) {
    return (
      <>
        {refreshFailed}
        <Paragraph>Je hebt nog geen zoekopdrachten. Kies &quot;Nieuwe zoekopdracht&quot; om te beginnen.</Paragraph>
      </>
    );
  }

  return (
    <>
      {refreshFailed}
      {/* Op een smal scherm (320 px) schuift alleen de tabel opzij, niet de hele pagina.
          tabIndex: zo kun je ook met het toetsenbord in de tabel scrollen. */}
      <div ref={tableRef} className="table-scroll" role="region" aria-labelledby={captionId} tabIndex={0}>
        <Table>
          <TableCaption id={captionId} className="rhc-visually-hidden">
            Mijn zoekopdrachten
          </TableCaption>
          <TableHeader>
            <TableRow>
              <TableHeaderCell>Vacature</TableHeaderCell>
              <TableHeaderCell>Status</TableHeaderCell>
              <TableHeaderCell numericColumn>Kandidaten</TableHeaderCell>
              <TableHeaderCell>Gestart op</TableHeaderCell>
              <TableHeaderCell>Bewaard</TableHeaderCell>
            </TableRow>
          </TableHeader>
          <TableBody>
            {searchesQuery.data.map((search) => (
              <TableRow key={search.id}>
                {/* Rijkop: een schermlezer noemt bij elke cel de vacature. De link gaat naar scherm 4.
                    Gewone <th>: TableHeaderCell van NL Design System zet `scope` niet op het element. */}
                <th scope="row" className="utrecht-table__header-cell utrecht-table__header--cell-row">
                  <Link href={`/searches/${encodeURIComponent(search.id)}`} className="nl-link">
                    {search.vacancyTitle}
                  </Link>
                </th>
                <TableCell>
                  <StatusLabel status={search.status} />
                </TableCell>
                <TableCell numericColumn>
                  <CandidateCount search={search} />
                </TableCell>
                <TableCell>
                  <time dateTime={search.createdAt}>{formatDate(search.createdAt)}</time>
                </TableCell>
                <TableCell>{retentionText(search.expiresAt)}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
      <Paragraph><small>Zoekopdrachten worden na 30 dagen automatisch verwijderd.</small></Paragraph>
    </>
  );
}
