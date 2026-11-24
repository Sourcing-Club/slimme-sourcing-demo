"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Alert, Heading, Paragraph, SecondaryActionButton } from "@rijkshuisstijl-community/components-react";
import { isApiError, toErrorMessageProps } from "@/api/client";
import { getCandidates } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";
import type { Search } from "@/api/types";
import { ErrorMessage } from "@/components/ErrorMessage";
import { LoadingStatus } from "@/components/LoadingStatus";
import { PageHeading } from "@/components/PageHeading";
import { ReviewProgress } from "@/features/review/ReviewProgress";
import { reviewCounts } from "@/features/review/review-stats";
import { reviewHref, SEARCHES_HREF } from "@/features/search-nav/links";
import { SearchBreadcrumb } from "@/features/search-nav/SearchBreadcrumb";
import { SourceStatusList } from "./SourceStatusList";
import { failedSources, progressText, searchMetaText } from "./status-text";
import { useSearchStatus } from "./useSearchStatus";

const BUTTON_LINK = "utrecht-button-link utrecht-button-link--html-a utrecht-button-link--primary-action";
const TITLE = "Status en resultaten";

/**
 * Blok "Kandidaten" als de zoekopdracht klaar is: hoe ver de recruiter is met beoordelen en de volgende stap.
 * De stand komt uit dezelfde lijst (en cache) als scherm 5. Lukt dat laden niet, dan alleen de knop: de stand is extra.
 */
function CandidatesSummary({ search }: { search: Search }) {
  const candidates = useQuery({
    queryKey: queryKeys.candidates(search.id),
    queryFn: ({ signal }) => getCandidates(search.id, signal),
  });

  return (
    <section className="search-status__section" aria-labelledby="kandidaten">
      <Heading level={2} appearanceLevel={3} id="kandidaten">
        Kandidaten
      </Heading>
      {candidates.isSuccess ? (
        <ReviewProgress searchId={search.id} counts={reviewCounts(candidates.data)} showReviewLink />
      ) : (
        <Paragraph>
          {/* Een link die eruitziet als knop: het gaat naar een andere pagina (scherm 5). */}
          <Link href={reviewHref(search.id)} className={BUTTON_LINK}>
            Kandidaten beoordelen
          </Link>
        </Paragraph>
      )}
    </section>
  );
}

// Scherm 4 (featurekaart scherm-4-status, plan joran-ux-kandidaatschermen): bij welke vacature, hoe ver de
// zoekopdracht is, en als hij klaar is: hoe ver de recruiter is met beoordelen en wat de volgende stap is.
export function SearchStatus({ searchId }: { searchId: string }) {
  const searchQuery = useSearchStatus(searchId);
  const breadcrumb = <SearchBreadcrumb searchId={searchId} />;

  if (searchQuery.isPending) {
    return (
      <>
        {breadcrumb}
        <PageHeading title={TITLE} />
        <LoadingStatus text="Status van de zoekopdracht laden…" />
      </>
    );
  }

  // De eerste keer laden mislukt: er is nog niets om te tonen.
  if (searchQuery.isLoadingError) {
    const notFound = isApiError(searchQuery.error) && searchQuery.error.status === 404;
    return (
      <>
        {breadcrumb}
        <PageHeading title={TITLE} />
        {notFound ? (
          <ErrorMessage
            title="Zoekopdracht niet gevonden"
            detail="Misschien is de zoekopdracht al verwijderd. Zoekopdrachten worden na 30 dagen verwijderd."
          />
        ) : (
          <ErrorMessage {...toErrorMessageProps(searchQuery.error, "Status laden is mislukt")} />
        )}
        <Paragraph>
          <Link href={SEARCHES_HREF} className="nl-link">
            Terug naar mijn zoekopdrachten
          </Link>
        </Paragraph>
      </>
    );
  }

  const search = searchQuery.data;
  const failed = failedSources(search.sources);

  return (
    <>
      {breadcrumb}
      {/* Zelfde opbouw als scherm 5 en 7: de vacature klein boven de kop. De titel komt uit de vacature van de
          recruiter; React toont hem als platte tekst. */}
      <PageHeading context={`Vacature: ${search.vacancyTitle}`} title={TITLE} />
      <div className="search-status">
        <Paragraph className="search-status__meta">{searchMetaText(search)}</Paragraph>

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
              {failed.map((source) => source.name).join(", ")}: hier kunnen kandidaten missen. De resultaten van de
              andere bronnen zie je gewoon.
            </Paragraph>
          </Alert>
        )}

        {search.status === "done" && search.candidateCount > 0 && <CandidatesSummary search={search} />}

        <section className="search-status__section" aria-labelledby="status-per-bron">
          <Heading level={2} appearanceLevel={3} id="status-per-bron">
            Status per bron
          </Heading>
          <SourceStatusList sources={search.sources} />
        </section>

        {search.status !== "running" && search.candidateCount === 0 && (
          <Paragraph>
            <Link href="/searches/new" className="nl-link">
              Nieuwe zoekopdracht starten
            </Link>
          </Paragraph>
        )}
      </div>
    </>
  );
}
