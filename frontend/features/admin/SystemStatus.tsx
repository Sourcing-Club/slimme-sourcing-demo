"use client";

import { useQuery } from "@tanstack/react-query";
import { Card, Heading, Paragraph, SecondaryActionButton } from "@rijkshuisstijl-community/components-react";
import { toErrorMessageProps } from "@/api/client";
import { getHealth } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";
import type { HealthCheck, HealthState } from "@/api/types";
import { ErrorMessage } from "@/components/ErrorMessage";
import { LoadingStatus } from "@/components/LoadingStatus";

const STATE_LABELS: Record<HealthState, string> = {
  up: "Werkt",
  down: "Storing",
};

/** Eén zin bovenaan: de beheerder (en een schermlezer) weet direct of er iets stuk is, en wat. */
export function summarize(checks: HealthCheck[]): string {
  const down = checks.filter((check) => check.state === "down").map((check) => check.name);
  if (down.length === 0) return "Alles werkt.";
  return `Storing bij: ${new Intl.ListFormat("nl", { type: "conjunction" }).format(down)}.`;
}

function formatTime(timestamp: number): string {
  return new Date(timestamp).toLocaleTimeString("nl-NL", { timeZone: "Europe/Amsterdam" });
}

/** Eén onderdeel met zijn status. De status staat er als tekst; de stip is alleen extra (WCAG 1.4.1). */
function HealthCard({ check }: { check: HealthCheck }) {
  return (
    <li>
      <Card heading={check.name} headingLevel={3}>
        <Paragraph>
          <span className={`health-dot health-dot--${check.state}`} aria-hidden="true" />
          {STATE_LABELS[check.state]}
        </Paragraph>
      </Card>
    </li>
  );
}

/** Scherm 8: draait alles? Status van de API, de database, het AI-model en de bronnen uit GET /health. */
export function SystemStatus() {
  const health = useQuery({
    queryKey: queryKeys.health,
    queryFn: ({ signal }) => getHealth(signal),
    // Bij elk bezoek aan het scherm opnieuw controleren, ook als de vorige keer net geweest is.
    staleTime: 0,
  });

  if (health.isPending) return <LoadingStatus text="Status ophalen…" />;

  return (
    <div className="system-status">
      <Heading level={2}>Status van de onderdelen</Heading>
      {health.isError ? (
        // Ook als opnieuw controleren mislukt: dan geen oude status meer tonen, die klopt misschien niet meer.
        <ErrorMessage {...toErrorMessageProps(health.error, "Status ophalen mislukt")} />
      ) : (
        <>
          {/* role="status": na opnieuw controleren leest een schermlezer de nieuwe uitkomst voor. */}
          <div role="status">
            <Paragraph>
              {summarize(health.data.checks)} Gecontroleerd om {formatTime(health.dataUpdatedAt)}.
            </Paragraph>
          </div>
          <ul className="health-list">
            {health.data.checks.map((check) => (
              <HealthCard key={check.id} check={check} />
            ))}
          </ul>
        </>
      )}
      <SecondaryActionButton type="button" onClick={() => void health.refetch()}>
        {health.isFetching ? "Bezig met controleren…" : "Opnieuw controleren"}
      </SecondaryActionButton>
    </div>
  );
}
