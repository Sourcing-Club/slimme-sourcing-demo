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
import { getErrorLog } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";
import { ErrorMessage } from "@/components/ErrorMessage";
import { LoadingStatus } from "@/components/LoadingStatus";
import { formatDateTime } from "./format";

/** De laatste fouten uit de backend. Met de foutcode (correlationId) zoekt de beheerder de fout op in de logs. */
export function ErrorLog() {
  const errors = useQuery({
    queryKey: queryKeys.errorLog,
    queryFn: ({ signal }) => getErrorLog(signal),
    staleTime: 0,
  });

  if (errors.isPending) return <LoadingStatus text="Fouten laden…" />;
  if (errors.isError) return <ErrorMessage {...toErrorMessageProps(errors.error, "Fouten laden mislukt")} />;
  if (errors.data.length === 0) return <Paragraph>Er zijn geen fouten.</Paragraph>;

  return (
    // Op 320 px schuift alleen de tabel opzij, niet de pagina. tabIndex: ook met het toetsenbord te scrollen.
    <div className="table-scroll" role="region" aria-label="Laatste fouten" tabIndex={0}>
      <Table>
        <TableCaption className="rhc-visually-hidden">Laatste fouten, nieuwste eerst</TableCaption>
        <TableHeader>
          <TableRow>
            <TableHeaderCell>Tijd</TableHeaderCell>
            <TableHeaderCell>Melding</TableHeaderCell>
            <TableHeaderCell>Foutcode</TableHeaderCell>
          </TableRow>
        </TableHeader>
        <TableBody>
          {errors.data.map((entry) => (
            <TableRow key={entry.id}>
              <TableCell>
                <time dateTime={entry.occurredAt}>{formatDateTime(entry.occurredAt)}</time>
              </TableCell>
              <TableCell>{entry.message}</TableCell>
              <TableCell>
                <code>{entry.correlationId}</code>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
