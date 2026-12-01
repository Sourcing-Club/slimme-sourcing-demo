import { Paragraph } from "@rijkshuisstijl-community/components-react";
import type { Requirement, RequirementStatus, SourceRef } from "@/api/types";
import { AiText } from "@/components/AiText";
import { SourceLink } from "@/components/SourceLink";
import { sourceName } from "./candidate-text";

// Nederlandse namen voor de vier statussen (featurekaart scherm 5). Als tekst, niet alleen als kleur (WCAG 1.4.1).
export const STATUS_LABELS: Record<RequirementStatus, string> = {
  met: "Voldaan",
  partial: "Deels",
  unknown: "Onbekend",
  not_met: "Niet voldaan",
};

type RequirementListProps = {
  /** `null` (of leeg) zolang de AI-dienst de eisen nog niet heeft beoordeeld. */
  requirements: Requirement[] | null;
  /** Om de bron van een eis op te zoeken via `requirement.sourceId`. */
  sources: SourceRef[];
  /**
   * Kort, voor de kaart op scherm 5: per eis de status, de eis en de bron, zonder uitleg.
   * Het AI-label staat dan één keer boven het hele blok (de kaart regelt dat). Scherm 6 toont de uitleg per eis.
   */
  compact?: boolean;
};

function RequirementSource({ requirement, sources }: { requirement: Requirement; sources: SourceRef[] }) {
  const source = requirement.sourceId ? sources.find((s) => s.id === requirement.sourceId) : undefined;
  if (!source) return <>Geen bron bekend.</>;
  return (
    <>
      Bron: <SourceLink url={source.url}>{sourceName(source.label)}</SourceLink>
    </>
  );
}

function StatusText({ status }: { status: RequirementStatus }) {
  return (
    <span className={`requirement-status requirement-status--${status}`}>{STATUS_LABELS[status] ?? STATUS_LABELS.unknown}</span>
  );
}

// Ontwerpprincipe AOE §2.2: elke bewering (hier: elke eis) is herleidbaar naar een bron.
// De status en de uitleg komen van het taalmodel: altijd met AI-label en als platte tekst.
export function RequirementList({ requirements, sources, compact = false }: RequirementListProps) {
  if (!requirements || requirements.length === 0) {
    return <Paragraph>De eisen zijn voor deze kandidaat nog niet beoordeeld.</Paragraph>;
  }

  if (compact) {
    return (
      <ul className="requirement-list requirement-list--compact">
        {requirements.map((requirement) => (
          <li key={requirement.id} className="requirement-list__item">
            <StatusText status={requirement.status} />
            <span>
              {requirement.label}{" "}
              <span className="requirement-list__source">
                · <RequirementSource requirement={requirement} sources={sources} />
              </span>
            </span>
          </li>
        ))}
      </ul>
    );
  }

  return (
    <ul className="requirement-list">
      {requirements.map((requirement) => (
        <li key={requirement.id} className="requirement-list__item">
          <Paragraph>
            <strong>{requirement.label}</strong>
            {": "}
            <StatusText status={requirement.status} />
          </Paragraph>
          <AiText text={requirement.explanation} />
          <Paragraph>
            <RequirementSource requirement={requirement} sources={sources} />
          </Paragraph>
        </li>
      ))}
    </ul>
  );
}
