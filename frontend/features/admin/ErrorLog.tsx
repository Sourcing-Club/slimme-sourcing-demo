"use client";

import { useId, useState } from "react";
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
import { getErrorLog } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";
import { ErrorMessage } from "@/components/ErrorMessage";
import { LoadingStatus } from "@/components/LoadingStatus";
import { formatDateTime } from "./format";
import { ShowMoreButton } from "./ShowMoreButton";

/** Zoveel fouten staan er standaard in de tabel. De backend stuurt er max. 20 (docs/backend-contract.md, endpoint 9). */
const DEFAULT_ERRORS = 5;

/** De laatste fouten uit de backend. Met de foutcode (correlationId) zoekt de beheerder de fout op in de logs. */
export function ErrorLog() {
  const tableId = useId();
  const [showAll, setShowAll] = useState(false);
  const errors = useQuery({
    queryKey: queryKeys.errorLog,
    queryFn: ({ signal }) => getErrorLog(signal),
    staleTime: 0,
  });

  if (errors.isPending) return <LoadingStatus text="Fouten laden…" />;
  if (errors.isError) return <ErrorMessage {...toErrorMessageProps(errors.error, "Fouten laden mislukt")} />;
  if (errors.data.length === 0) return <Paragraph>Er zijn geen fouten.</Paragraph>;

  // Nieuwste eerst, dus de nieuwste staan vooraan.
  const shown = showAll ? errors.data : errors.data.slice(0, DEFAULT_ERRORS);

  return (
    <>
      {/* Op een telefoon elke rij een blokje met de kolomnaam ervoor (.stack-table); uitleg bij QualityTable in ModelQuality.tsx. */}
      <div id={tableId} className="table-scroll stack-table" role="region" aria-label="Laatste fouten" tabIndex={0}>
        <Table role="table">
          <TableCaption className="rhc-visually-hidden">Laatste fouten, nieuwste eerst</TableCaption>
          <TableHeader role="rowgroup">
            <TableRow role="row">
              <TableHeaderCell role="columnheader">Tijd</TableHeaderCell>
              <TableHeaderCell role="columnheader">Melding</TableHeaderCell>
              <TableHeaderCell role="columnheader">Foutcode</TableHeaderCell>
            </TableRow>
          </TableHeader>
          <TableBody role="rowgroup">
            {shown.map((entry) => (
              <TableRow key={entry.id} role="row">
                <TableCell role="cell" data-label="Tijd">
                  <time dateTime={entry.occurredAt}>{formatDateTime(entry.occurredAt)}</time>
                </TableCell>
                <TableCell role="cell" data-label="Melding">
                  {entry.message}
                </TableCell>
                <TableCell role="cell" data-label="Foutcode">
                  <code>{entry.correlationId}</code>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
      {errors.data.length > DEFAULT_ERRORS && (
        <ShowMoreButton
          expanded={showAll}
          onToggle={() => setShowAll((current) => !current)}
          controls={tableId}
          subject="fouten"
        />
      )}
    </>
  );
}
