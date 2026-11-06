"use client";

import { useQuery } from "@tanstack/react-query";
import { Card, Heading, Paragraph, SecondaryActionButton } from "@rijkshuisstijl-community/components-react";
import { toErrorMessageProps } from "@/api/client";
import { getHealth, getSearchMethods } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";
import type { HealthCheck, HealthState } from "@/api/types";
import { ErrorMessage } from "@/components/ErrorMessage";
import { LoadingStatus } from "@/components/LoadingStatus";

const STATE_LABELS: Record<HealthState, string> = {
  up: "Werkt",
  down: "Storing",
};

/** Eén zin bovenaan: de beheerder (en een schermlezer) weet direct of er iets stuk is, en wat. */
export function summarize(items: HealthCheck[]): string {
  const down = items.filter((item) => item.state === "down").map((item) => item.name);
  if (down.length === 0) return "Alles werkt.";
  return `Storing bij: ${new Intl.ListFormat("nl", { type: "conjunction" }).format(down)}.`;
}

function formatTime(timestamp: number): string {
  return new Date(timestamp).toLocaleTimeString("nl-NL", { timeZone: "Europe/Amsterdam" });
}

/** Eén onderdeel met zijn status. De status staat er als tekst; de stip is alleen extra (WCAG 1.4.1). */
function HealthCard({ item }: { item: HealthCheck }) {
  return (
    <li>
      <Card heading={item.name} headingLevel={4}>
        <Paragraph>
          <span className={`health-dot health-dot--${item.state}`} aria-hidden="true" />
          {STATE_LABELS[item.state]}
        </Paragraph>
      </Card>
    </li>
  );
}

type StatusGroupProps = {
  title: string;
  items: HealthCheck[];
  /** Fout van het laatste ophalen. Dan geen oude status tonen: die klopt misschien niet meer. */
  error: unknown;
  errorTitle: string;
};

function StatusGroup({ title, items, error, errorTitle }: StatusGroupProps) {
  return (
    <div className="status-group">
      <Heading level={3}>{title}</Heading>
      {error ? (
        <ErrorMessage {...toErrorMessageProps(error, errorTitle)} />
      ) : (
        <ul className="health-list">
          {items.map((item) => (
            <HealthCard key={item.id} item={item} />
          ))}
        </ul>
      )}
    </div>
  );
}

/** Scherm 8: draait alles? Systeem uit GET /health, zoekmethoden uit GET /search-methods (zelfde lijst als scherm 3). */
export function SystemStatus() {
  // staleTime 0: bij elk bezoek aan het scherm opnieuw controleren, ook als de vorige keer net geweest is.
  const health = useQuery({
    queryKey: queryKeys.health,
    queryFn: ({ signal }) => getHealth(signal),
    staleTime: 0,
  });
  // Zelfde query-key als scherm 3: één plek waar de zoekmethoden vandaan komen, en dezelfde cache.
  const methods = useQuery({
    queryKey: queryKeys.searchMethods,
    queryFn: ({ signal }) => getSearchMethods(signal),
    staleTime: 0,
  });

  if (health.isPending || methods.isPending) return <LoadingStatus text="Status ophalen…" />;

  const bothLoaded = health.isSuccess && methods.isSuccess;
  const isChecking = health.isFetching || methods.isFetching;

  return (
    <>
      {bothLoaded && (
        // role="status": na opnieuw controleren leest een schermlezer de nieuwe uitkomst voor.
        <div role="status">
          <Paragraph>
            {summarize([...health.data.checks, ...methods.data])} Gecontroleerd om{" "}
            {formatTime(Math.max(health.dataUpdatedAt, methods.dataUpdatedAt))}.
          </Paragraph>
        </div>
      )}
      <StatusGroup
        title="Systeem"
        items={health.data?.checks ?? []}
        error={health.isError ? health.error : null}
        errorTitle="Status van het systeem ophalen mislukt"
      />
      <StatusGroup
        title="Zoekmethoden"
        items={methods.data ?? []}
        error={methods.isError ? methods.error : null}
        errorTitle="Status van de zoekmethoden ophalen mislukt"
      />
      <SecondaryActionButton type="button" onClick={() => void Promise.all([health.refetch(), methods.refetch()])}>
        {isChecking ? "Bezig met controleren…" : "Opnieuw controleren"}
      </SecondaryActionButton>
    </>
  );
}
