import { Paragraph } from "@rijkshuisstijl-community/components-react";
import type { Requirement, RequirementStatus, SourceRef } from "@/api/types";
import { AiText } from "@/components/AiText";
import { SourceLink } from "@/components/SourceLink";

// Nederlandse namen voor de vier statussen (featurekaart scherm 5). Als tekst, niet alleen als kleur (WCAG 1.4.1).
const STATUS_LABELS: Record<RequirementStatus, string> = {
  met: "Voldaan",
  partial: "Deels",
  unknown: "Onbekend",
  not_met: "Niet voldaan",
};

type RequirementListProps = {
  /** `null` zolang de AI-dienst de eisen nog niet heeft beoordeeld. */
  requirements: Requirement[] | null;
  /** Om de bron van een eis op te zoeken via `requirement.sourceId`. */
  sources: SourceRef[];
};

// Ontwerpprincipe AOE §2.2: elke bewering (hier: elke eis) is herleidbaar naar een bron.
// De uitleg komt van het taalmodel, dus altijd met AI-label en als platte tekst (AiText).
export function RequirementList({ requirements, sources }: RequirementListProps) {
  if (!requirements || requirements.length === 0) {
    return <Paragraph>De eisen zijn voor deze kandidaat nog niet beoordeeld.</Paragraph>;
  }

  return (
    <ul className="requirement-list">
      {requirements.map((requirement) => {
        const source = requirement.sourceId ? sources.find((s) => s.id === requirement.sourceId) : undefined;

        return (
          <li key={requirement.id} className="requirement-list__item">
            <Paragraph>
              <strong>{requirement.label}</strong>
              {": "}
              <span className={`requirement-status requirement-status--${requirement.status}`}>
                {STATUS_LABELS[requirement.status] ?? STATUS_LABELS.unknown}
              </span>
            </Paragraph>
            <AiText text={requirement.explanation} />
            <Paragraph>
              {source ? (
                <>
                  Bron: <SourceLink url={source.url}>{source.label}</SourceLink>
                </>
              ) : (
                "Geen bron bekend."
              )}
            </Paragraph>
          </li>
        );
      })}
    </ul>
  );
}
