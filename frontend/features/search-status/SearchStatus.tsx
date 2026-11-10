"use client";

import Link from "next/link";
import { Alert, Heading, Paragraph, SecondaryActionButton } from "@rijkshuisstijl-community/components-react";
import { isApiError, toErrorMessageProps } from "@/api/client";
import { ErrorMessage } from "@/components/ErrorMessage";
import { LoadingStatus } from "@/components/LoadingStatus";
import { SourceStatusList } from "./SourceStatusList";
import { failedSources, progressText } from "./status-text";
import { useSearchStatus } from "./useSearchStatus";

const BUTTON_LINK = "utrecht-button-link utrecht-button-link--html-a utrecht-button-link--primary-action";

// Scherm 4 (featurekaart scherm-4-status): hoe ver is de zoekopdracht, per bron. Daarna door naar beoordelen.
export function SearchStatus({ searchId }: { searchId: string }) {
  const searchQuery = useSearchStatus(searchId);

  if (searchQuery.isPending) return <LoadingStatus text="Status van de zoekopdracht laden…" />;

  // De eerste keer laden mislukt: er is nog niets om te tonen.
  if (searchQuery.isLoadingError) {
    const notFound = isApiError(searchQuery.error) && searchQuery.error.status === 404;
    return (
      <>
        {notFound ? (
          <ErrorMessage
            title="Zoekopdracht niet gevonden"
            detail="Misschien is de zoekopdracht al verwijderd. Zoekopdrachten worden na 30 dagen verwijderd."
          />
        ) : (
          <ErrorMessage {...toErrorMessageProps(searchQuery.error, "Status laden is mislukt")} />
        )}
        <Paragraph>
          <Link href="/searches" className="nl-link">
            Terug naar mijn zoekopdrachten
          </Link>
        </Paragraph>
      </>
    );
  }

  const search = searchQuery.data;
  const failed = failedSources(search.sources);
  const reviewHref = `/searches/${encodeURIComponent(search.id)}/review`;

  return (
    <div className="search-status">
      {/* De vacaturetitel komt uit de vacature van de recruiter; React toont hem als platte tekst. */}
      <Paragraph>
        Vacature: <strong>{search.vacancyTitle}</strong>
      </Paragraph>

      {/* Opnieuw laden mislukt tijdens het pollen: de laatst bekende status blijft staan, het pollen stopt. */}
      {searchQuery.isRefetchError && (
        <div className="refresh-failed">
          <ErrorMessage
            title="De status kon niet worden bijgewerkt"
            detail="Je ziet de laatst bekende status."
            correlationId={toErrorMessageProps(searchQuery.error).correlationId}
          />
          <SecondaryActionButton type="button" onClick={() => void searchQuery.refetch()}>
            Opnieuw proberen
          </SecondaryActionButton>
        </div>
      )}

      {/* aria-live: een schermlezer leest deze zin voor als hij verandert, niet bij elke poll (zie progressText). */}
      <Paragraph className="search-status__progress" aria-live="polite">
        {progressText(search)}
      </Paragraph>

      {search.status === "failed" && (
        <ErrorMessage
          title="De zoekopdracht is mislukt"
          detail="Er zijn geen kandidaten gevonden. Start een nieuwe zoekopdracht of vraag de beheerder om hulp."
        />
      )}

      {/* AOE §3.2: valt een bron uit, dan blijven de andere resultaten zichtbaar, met een waarschuwing. */}
      {search.status !== "failed" && failed.length > 0 && (
        <Alert type="warning" role="note">
          <Heading level={2} appearanceLevel={4}>
            {failed.length === 1 ? "Eén bron gaf een fout" : `${failed.length} bronnen gaven een fout`}
          </Heading>
          <Paragraph>
            {failed.map((source) => source.name).join(", ")}: hier kunnen kandidaten missen. De resultaten van de andere
            bronnen zie je gewoon.
          </Paragraph>
        </Alert>
      )}

      <Heading level={2}>Status per bron</Heading>
      <SourceStatusList sources={search.sources} />

      {search.status === "done" && search.candidateCount > 0 && (
        <Paragraph>
          {/* Een link die eruitziet als knop: het gaat naar een andere pagina (scherm 5). */}
          <Link href={reviewHref} className={BUTTON_LINK}>
            Kandidaten beoordelen
          </Link>
        </Paragraph>
      )}

      {search.status !== "running" && search.candidateCount === 0 && (
        <Paragraph>
          <Link href="/searches/new" className="nl-link">
            Nieuwe zoekopdracht starten
          </Link>
        </Paragraph>
      )}
    </div>
  );
}
