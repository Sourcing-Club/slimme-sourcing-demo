"use client";

import { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Alert,
  FormFieldCheckboxOption,
  Heading,
  Paragraph,
  PrimaryActionButton,
} from "@rijkshuisstijl-community/components-react";
import { toErrorMessageProps } from "@/api/client";
import { getCandidates, getExportData } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";
import { ErrorMessage } from "@/components/ErrorMessage";
import { LoadingStatus } from "@/components/LoadingStatus";
import { candidateDisplayName, candidateMeta, sortByScore } from "@/features/review/candidate-text";
import { reviewCounts } from "@/features/review/review-stats";
import { reviewHref, SEARCHES_HREF } from "@/features/search-nav/links";
import { candidateCountText } from "@/features/search-status/status-text";
import { downloadBlob, exportFileName } from "./download";
import { buildExportContent } from "./export-content";

type ExportResult = { candidateCount: number; skippedCount: number };

const PRIMARY_BUTTON_LINK = "utrecht-button-link utrecht-button-link--html-a utrecht-button-link--primary-action";

/** "Nog 1 kandidaat te beoordelen. Die komt …" of "Nog 7 kandidaten te beoordelen. Die komen …". */
export function openCandidatesText(open: number): string {
  return open === 1
    ? "Nog 1 kandidaat te beoordelen. Die komt niet in het bestand."
    : `Nog ${open} kandidaten te beoordelen. Die komen niet in het bestand.`;
}

// Scherm 7 (featurekaart scherm-7-export): controleren wie er in de export komt en dan een Word-bestand downloaden.
// Het overzicht komt uit de lijst met kandidaten (zelfde data als scherm 5). Pas bij de klik op "downloaden" halen
// we GET /searches/{id}/export op: de backend legt die aanroep vast als export (AVG, contract endpoint 10).
export function ExportOverview({ searchId }: { searchId: string }) {
  const queryClient = useQueryClient();
  // Standaard geanonimiseerd. Namen meenemen is een bewuste keuze van de recruiter.
  const [includeNames, setIncludeNames] = useState(false);

  const candidatesQuery = useQuery({
    queryKey: queryKeys.candidates(searchId),
    queryFn: ({ signal }) => getCandidates(searchId, signal),
  });

  const exportToWord = useMutation<ExportResult, unknown, { anonymized: boolean }>({
    mutationFn: async ({ anonymized }) => {
      const data = await getExportData(searchId);
      const content = buildExportContent(data, { anonymized });
      // Niets goedgekeurd: geen leeg bestand maken.
      if (content.candidateCount === 0) return { candidateCount: 0, skippedCount: content.skippedCount };

      // De Word-bibliotheek is groot: pas laden als de recruiter echt een bestand wil.
      const { buildWordBlob } = await import("./build-word-document");
      const blob = await buildWordBlob(content);
      downloadBlob(blob, exportFileName(data.vacancyTitle));
      return { candidateCount: content.candidateCount, skippedCount: content.skippedCount };
    },
    // De export staat nu in het exportlog van de beheerder (scherm 8).
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: queryKeys.exportLog }),
  });

  if (candidatesQuery.isPending) return <LoadingStatus text="Goedgekeurde kandidaten laden…" />;

  if (candidatesQuery.isError) {
    return (
      <div className="export-overview">
        <ErrorMessage {...toErrorMessageProps(candidatesQuery.error, "Kandidaten laden is mislukt")} />
        <Paragraph>
          <Link href={reviewHref(searchId)} className="nl-link">
            Terug naar kandidaten beoordelen
          </Link>
        </Paragraph>
      </div>
    );
  }

  const approved = sortByScore(candidatesQuery.data.filter((candidate) => candidate.decision === "approved"));
  const { open } = reviewCounts(candidatesQuery.data);

  if (approved.length === 0) {
    return (
      <div className="export-overview">
        <Paragraph>
          Je hebt nog geen kandidaten goedgekeurd. Alleen goedgekeurde kandidaten komen in het Word-bestand.
        </Paragraph>
        <Paragraph>
          {/* De volgende stap: eerst beoordelen. Een link die eruitziet als knop (andere pagina). */}
          <Link href={reviewHref(searchId)} className={PRIMARY_BUTTON_LINK}>
            Naar kandidaten beoordelen
          </Link>
        </Paragraph>
      </div>
    );
  }

  const result = exportToWord.data;

  return (
    <div className="export-overview">
      <Paragraph className="export-overview__intro">
        Alleen kandidaten die jij hebt goedgekeurd komen in het bestand. Controleer de lijst en download daarna het bestand.
      </Paragraph>

      {/* Niet alles beoordeeld: zeg het vóór de download, zodat niemand per ongeluk ontbreekt. */}
      {open > 0 && (
        <Alert type="warning" role="note">
          <Paragraph>{openCandidatesText(open)}</Paragraph>
          <Paragraph>
            <Link href={reviewHref(searchId)} className="nl-link">
              Eerst verder met beoordelen
            </Link>
          </Paragraph>
        </Alert>
      )}

      <Heading level={2} appearanceLevel={3}>Deze kandidaten komen in het bestand</Heading>
      <Paragraph>{candidateCountText(approved.length)}, door jou goedgekeurd.</Paragraph>
      <ol className="utrecht-ordered-list utrecht-ordered-list--distanced export-overview__list">
        {approved.map((candidate) => (
          <li key={candidate.id} className="utrecht-ordered-list__item">
            <strong>{candidateDisplayName(candidate)}</strong>
            <br />
            {candidateMeta(candidate)}
          </li>
        ))}
      </ol>
      <Paragraph>
        Klopt de lijst niet?{" "}
        <Link href={reviewHref(searchId)} className="nl-link">
          Pas je besluiten aan
        </Link>
      </Paragraph>

      <Heading level={2} appearanceLevel={3}>Word-bestand maken</Heading>
      <FormFieldCheckboxOption
        label="Namen en links naar profielen meenemen"
        description="Staat dit uit, dan is het bestand geanonimiseerd: zonder namen en zonder links. Zet dit alleen aan als je het bestand met namen nodig hebt."
        checked={includeNames}
        onChange={(event) => setIncludeNames(event.currentTarget.checked)}
      />
      <Paragraph>
        Het bestand wordt op jouw computer gemaakt en niet op de server bewaard. Tekst van de AI krijgt in het bestand
        de markering &quot;[Gemaakt door AI]&quot;.
      </Paragraph>
      <PrimaryActionButton
        type="button"
        disabled={exportToWord.isPending}
        onClick={() => exportToWord.mutate({ anonymized: !includeNames })}
      >
        Word-bestand downloaden
      </PrimaryActionButton>

      {/* role="status": een schermlezer leest voor dat het bezig is en dat het gelukt is. */}
      <div role="status">
        {exportToWord.isPending && <Paragraph>Het Word-bestand wordt gemaakt…</Paragraph>}
        {result && result.candidateCount > 0 && (
          <Paragraph>
            Het Word-bestand met {candidateCountText(result.candidateCount)} is gedownload. Kijk in je map Downloads.
          </Paragraph>
        )}
      </div>
      {/* Klaar met deze vacature: de weg terug naar het overzicht (scherm 2). */}
      {result && result.candidateCount > 0 && (
        <Paragraph>
          <Link href={SEARCHES_HREF} className="nl-link">
            Terug naar mijn zoekopdrachten
          </Link>
        </Paragraph>
      )}

      {result && result.candidateCount === 0 && (
        <ErrorMessage
          title="Er is geen bestand gemaakt"
          detail="De server gaf geen goedgekeurde kandidaten terug. Ververs de pagina en controleer je besluiten."
        />
      )}
      {result && result.skippedCount > 0 && (
        <Alert type="warning" role="note">
          <Paragraph>
            {result.skippedCount === 1
              ? "De server stuurde 1 kandidaat die niet is goedgekeurd. Die staat niet in het bestand."
              : `De server stuurde ${result.skippedCount} kandidaten die niet zijn goedgekeurd. Die staan niet in het bestand.`}{" "}
            Meld dit bij de beheerder.
          </Paragraph>
        </Alert>
      )}
      {exportToWord.isError && (
        <ErrorMessage
          {...toErrorMessageProps(exportToWord.error, "Het Word-bestand maken is mislukt")}
          detail="Er is niets gedownload. Probeer het opnieuw."
        />
      )}
    </div>
  );
}
