"use client";

import { type CSSProperties, useId, useState } from "react";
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
import { getModelQuality } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";
import type { ModelQualityWeek } from "@/api/types";
import { ErrorMessage } from "@/components/ErrorMessage";
import { LoadingStatus } from "@/components/LoadingStatus";
import { approvalPercentage, weekLabel } from "./format";
import { ShowMoreButton } from "./ShowMoreButton";

/** Zoveel weken staan er standaard in de grafiek en de tabel. Meer past op een telefoon (320 px) niet naast elkaar. */
const DEFAULT_WEEKS = 4;

// Geen norm en geen waarschuwing: de AOE (§3.2) laat de norm voor matchkwaliteit bepalen met de testset van
// HR (taak #132), en die is er nog niet. Een verzonnen grens zou de beheerder een vals oordeel geven.

/**
 * Staafdiagram zoals in de wireframe. Alleen voor het oog: dezelfde cijfers staan in de tabel eronder,
 * en die leest een schermlezer voor. Daarom aria-hidden.
 */
function ApprovalChart({ weeks }: { weeks: ModelQualityWeek[] }) {
  return (
    <div className="approval-chart" aria-hidden="true" style={{ "--weeks": weeks.length } as CSSProperties}>
      <div className="approval-chart__plot">
        {weeks.map((week) => {
          const percentage = approvalPercentage(week);
          return (
            <div key={week.week} className="approval-chart__cell">
              <div className="approval-chart__bar" style={{ blockSize: `${percentage ?? 0}%` }}>
                <span className="approval-chart__value">{percentage === null ? "–" : `${percentage}%`}</span>
              </div>
            </div>
          );
        })}
      </div>
      {weeks.map((week) => (
        <span key={week.week} className="approval-chart__week">
          {weekLabel(week.week)}
        </span>
      ))}
    </div>
  );
}

function QualityTable({ id, weeks }: { id: string; weeks: ModelQualityWeek[] }) {
  return (
    // Op een telefoon wordt elke rij een blokje (.stack-table in globals.css): `data-label` = kolomnaam voor de waarde.
    // De rollen houden het voor een schermlezer een tabel, ook als de opmaak dat niet meer is (Safari).
    // Daartussen schuift alleen de tabel opzij, niet de pagina. tabIndex: ook met het toetsenbord te scrollen.
    <div id={id} className="table-scroll stack-table" role="region" aria-label="Goedgekeurd en matchscore per week" tabIndex={0}>
      <Table role="table">
        <TableCaption className="rhc-visually-hidden">Goedgekeurd en matchscore per week</TableCaption>
        <TableHeader role="rowgroup">
          <TableRow role="row">
            <TableHeaderCell role="columnheader">Week</TableHeaderCell>
            <TableHeaderCell role="columnheader" numericColumn>Goedgekeurd</TableHeaderCell>
            <TableHeaderCell role="columnheader" numericColumn>
              Beoordeelde kandidaten
            </TableHeaderCell>
            <TableHeaderCell role="columnheader" numericColumn>
              Gemiddelde matchscore
            </TableHeaderCell>
            <TableHeaderCell role="columnheader">Model</TableHeaderCell>
          </TableRow>
        </TableHeader>
        <TableBody role="rowgroup">
          {weeks.map((week) => {
            const percentage = approvalPercentage(week);
            return (
              <TableRow key={week.week} role="row">
                {/* Gewone <th>: TableHeaderCell van NL Design System zet `scope` niet op het element. */}
                <th scope="row" role="rowheader" className="utrecht-table__header-cell utrecht-table__header--cell-row">
                  {weekLabel(week.week)}
                </th>
                <TableCell role="cell" data-label="Goedgekeurd" numericColumn>
                  {percentage === null ? "–" : `${percentage}%`}
                </TableCell>
                <TableCell role="cell" data-label="Beoordeelde kandidaten" numericColumn>
                  {week.reviewedCount}
                </TableCell>
                <TableCell role="cell" data-label="Gemiddelde matchscore" numericColumn>
                  {/* Score 0–100 als percentage; een gemiddelde is vaak een kommagetal, dus afronden. */}
                  {week.averageScore === null ? "–" : `${Math.round(week.averageScore)}%`}
                </TableCell>
                <TableCell role="cell" data-label="Model">
                  {/* Zolang de backend geen AI-model gebruikt, is er geen modelversie. */}
                  {week.modelVersion === null ? "–" : <code>{week.modelVersion}</code>}
                </TableCell>
              </TableRow>
            );
          })}
        </TableBody>
      </Table>
    </div>
  );
}

/** Modeldrift: hoeveel procent van de voorgestelde kandidaten de recruiters goedkeurden, en de matchscore, per week. */
export function ModelQuality() {
  const tableId = useId();
  const [showAll, setShowAll] = useState(false);
  const quality = useQuery({
    queryKey: queryKeys.modelQuality,
    queryFn: ({ signal }) => getModelQuality(signal),
    staleTime: 0,
  });

  if (quality.isPending) return <LoadingStatus text="Matchkwaliteit laden…" />;
  if (quality.isError) return <ErrorMessage {...toErrorMessageProps(quality.error, "Matchkwaliteit laden mislukt")} />;
  if (quality.data.length === 0) return <Paragraph>Er zijn nog geen kandidaten beoordeeld.</Paragraph>;

  // Oudste week eerst, dus de laatste weken staan achteraan.
  const canShowMore = quality.data.length > DEFAULT_WEEKS;
  const weeks = showAll ? quality.data : quality.data.slice(-DEFAULT_WEEKS);

  return (
    <>
      <Paragraph>
        Hoeveel procent van de beoordeelde kandidaten de recruiters goedkeurden, de laatste {weeks.length} weken. Zakt
        dit, dan matcht de AI mogelijk slechter. Kijk dan of het model is veranderd.
      </Paragraph>
      {canShowMore && (
        <ShowMoreButton
          expanded={showAll}
          onToggle={() => setShowAll((current) => !current)}
          controls={tableId}
          subject="weken"
        />
      )}
      <ApprovalChart weeks={weeks} />
      <QualityTable id={tableId} weeks={weeks} />
    </>
  );
}
