"use client";

import { useId } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  Paragraph,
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

/** Aantal kandidaten pas als de zoekopdracht klaar is; anders een streepje, zoals in de wireframe. */
function CandidateCount({ search }: { search: SearchSummary }) {
  if (search.status === "done") return search.candidateCount;
  return (
    <>
      <span aria-hidden="true">–</span>
      <span className="rhc-visually-hidden">Nog geen kandidaten</span>
    </>
  );
}

export function SearchOverview() {
  const captionId = useId();
  const searchesQuery = useQuery({
    queryKey: queryKeys.searches,
    queryFn: ({ signal }) => getSearches(signal),
  });

  if (searchesQuery.isPending) return <LoadingStatus text="Zoekopdrachten laden…" />;

  if (searchesQuery.isError) {
    return <ErrorMessage {...toErrorMessageProps(searchesQuery.error, "Zoekopdrachten laden mislukt")} />;
  }

  if (searchesQuery.data.length === 0) {
    return <Paragraph>Je hebt nog geen zoekopdrachten. Kies &quot;Nieuwe zoekopdracht&quot; om te beginnen.</Paragraph>;
  }

  return (
    <>
      {/* Op een smal scherm (320 px) schuift alleen de tabel opzij, niet de hele pagina.
          tabIndex: zo kun je ook met het toetsenbord in de tabel scrollen. */}
      <div className="table-scroll" role="region" aria-labelledby={captionId} tabIndex={0}>
        <Table>
          <TableCaption id={captionId} className="rhc-visually-hidden">
            Mijn zoekopdrachten
          </TableCaption>
          <TableHeader>
            <TableRow>
              <TableHeaderCell>Vacature</TableHeaderCell>
              <TableHeaderCell>Status</TableHeaderCell>
              <TableHeaderCell>Kandidaten</TableHeaderCell>
              <TableHeaderCell>Datum</TableHeaderCell>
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
                <TableCell>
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
      <Paragraph>Zoekopdrachten worden na 30 dagen automatisch verwijderd.</Paragraph>
    </>
  );
}
