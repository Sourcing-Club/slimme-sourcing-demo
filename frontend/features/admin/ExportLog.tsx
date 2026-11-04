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
import { getExportLog } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";
import type { ExportLogEntry } from "@/api/types";
import { ErrorMessage } from "@/components/ErrorMessage";
import { LoadingStatus } from "@/components/LoadingStatus";
import { formatDateTime, isWithinLastDays } from "./format";
import { ShowMoreButton } from "./ShowMoreButton";

/** Standaard alleen de exports van de laatste 4 weken. De backend stuurt de laatste 50 (docs/backend-contract.md, endpoint 10). */
const RECENT_DAYS = 28;

function ExportTable({ id, entries }: { id: string; entries: ExportLogEntry[] }) {
  return (
    // Op een telefoon elke rij een blokje met de kolomnaam ervoor (.stack-table); uitleg bij QualityTable in ModelQuality.tsx.
    <div id={id} className="table-scroll stack-table" role="region" aria-label="Exports van kandidatenlijsten" tabIndex={0}>
      <Table role="table">
        <TableCaption className="rhc-visually-hidden">Exports van kandidatenlijsten, nieuwste eerst</TableCaption>
        <TableHeader role="rowgroup">
          <TableRow role="row">
            <TableHeaderCell role="columnheader">Tijd</TableHeaderCell>
            <TableHeaderCell role="columnheader">Medewerker</TableHeaderCell>
            <TableHeaderCell role="columnheader">Vacature</TableHeaderCell>
            <TableHeaderCell role="columnheader" numericColumn>
              Kandidaten
            </TableHeaderCell>
          </TableRow>
        </TableHeader>
        <TableBody role="rowgroup">
          {entries.map((entry) => (
            <TableRow key={entry.id} role="row">
              <TableCell role="cell" data-label="Tijd">
                <time dateTime={entry.exportedAt}>{formatDateTime(entry.exportedAt)}</time>
              </TableCell>
              <TableCell role="cell" data-label="Medewerker">
                {entry.userEmail}
              </TableCell>
              <TableCell role="cell" data-label="Vacature">
                {entry.vacancyTitle}
              </TableCell>
              <TableCell role="cell" data-label="Kandidaten" numericColumn>
                {entry.candidateCount}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}

/** Wie wanneer een kandidatenlijst heeft geëxporteerd (AVG: verantwoording). Geen gegevens van kandidaten. */
export function ExportLog() {
  const tableId = useId();
  const [showAll, setShowAll] = useState(false);
  const exports = useQuery({
    queryKey: queryKeys.exportLog,
    queryFn: ({ signal }) => getExportLog(signal),
    staleTime: 0,
  });

  if (exports.isPending) return <LoadingStatus text="Exports laden…" />;
  if (exports.isError) return <ErrorMessage {...toErrorMessageProps(exports.error, "Exports laden mislukt")} />;

  const recent = exports.data.filter((entry) => isWithinLastDays(entry.exportedAt, RECENT_DAYS));
  const shown = showAll ? exports.data : recent;
  const hasOlder = recent.length < exports.data.length;

  return (
    <>
      <Paragraph>
        Wie wanneer een lijst met goedgekeurde kandidaten heeft geëxporteerd. Dit houden we bij voor de AVG.
      </Paragraph>
      {exports.data.length === 0 && <Paragraph>Er is nog niets geëxporteerd.</Paragraph>}
      {exports.data.length > 0 && shown.length === 0 && <Paragraph>Geen exports in de laatste 4 weken.</Paragraph>}
      {shown.length > 0 && <ExportTable id={tableId} entries={shown} />}
      {hasOlder && (
        <ShowMoreButton
          expanded={showAll}
          onToggle={() => setShowAll((current) => !current)}
          controls={tableId}
          subject="exports"
        />
      )}
    </>
  );
}
