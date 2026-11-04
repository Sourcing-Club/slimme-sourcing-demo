"use client";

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
import { ErrorMessage } from "@/components/ErrorMessage";
import { LoadingStatus } from "@/components/LoadingStatus";
import { formatDateTime } from "./format";

/** Wie wanneer een kandidatenlijst heeft geëxporteerd (AVG: verantwoording). Geen gegevens van kandidaten. */
export function ExportLog() {
  const exports = useQuery({
    queryKey: queryKeys.exportLog,
    queryFn: ({ signal }) => getExportLog(signal),
    staleTime: 0,
  });

  if (exports.isPending) return <LoadingStatus text="Exports laden…" />;
  if (exports.isError) return <ErrorMessage {...toErrorMessageProps(exports.error, "Exports laden mislukt")} />;

  return (
    <>
      <Paragraph>
        Wie wanneer een lijst met goedgekeurde kandidaten heeft geëxporteerd. Dit houden we bij voor de AVG.
      </Paragraph>
      {exports.data.length === 0 ? (
        <Paragraph>Er is nog niets geëxporteerd.</Paragraph>
      ) : (
        <div className="table-scroll" role="region" aria-label="Exports van kandidatenlijsten" tabIndex={0}>
          <Table>
            <TableCaption className="rhc-visually-hidden">Exports van kandidatenlijsten, nieuwste eerst</TableCaption>
            <TableHeader>
              <TableRow>
                <TableHeaderCell>Tijd</TableHeaderCell>
                <TableHeaderCell>Medewerker</TableHeaderCell>
                <TableHeaderCell>Vacature</TableHeaderCell>
                <TableHeaderCell numericColumn>Kandidaten</TableHeaderCell>
              </TableRow>
            </TableHeader>
            <TableBody>
              {exports.data.map((entry) => (
                <TableRow key={entry.id}>
                  <TableCell>
                    <time dateTime={entry.exportedAt}>{formatDateTime(entry.exportedAt)}</time>
                  </TableCell>
                  <TableCell>{entry.userEmail}</TableCell>
                  <TableCell>{entry.vacancyTitle}</TableCell>
                  <TableCell numericColumn>{entry.candidateCount}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </>
  );
}
