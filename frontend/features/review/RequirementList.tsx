import { Paragraph, UnorderedList, UnorderedListItem } from "@rijkshuisstijl-community/components-react";
import type { Requirement, SourceRef } from "@/api/types";
import { AiText } from "@/components/AiText";
import { SourceLink } from "@/components/SourceLink";

// Nederlandse labels voor de vier statussen (featurekaart scherm-5, AOE §5.2).
const STATUS_LABEL: Record<Requirement["status"], string> = {
  met: "Voldaan",
  partial: "Deels",
  unknown: "Onbekend",
  not_met: "Niet voldaan",
};

type RequirementListProps = {
  requirements: Requirement[];
  /** Om de bron van een eis op te zoeken via `requirement.sourceId`. */
  sources: SourceRef[];
};

// Ontwerpprincipe AOE §2.2: elke bewering (hier: elke eis) is herleidbaar naar een bron.
// De uitleg komt van het taalmodel, dus altijd met AI-label en als platte tekst (AiText).
export function RequirementList({ requirements, sources }: RequirementListProps) {
  if (requirements.length === 0) {
    return <Paragraph>Geen eisen bekend voor deze kandidaat.</Paragraph>;
  }

  return (
    <UnorderedList className="requirement-list">
      {requirements.map((requirement) => {
        const source = requirement.sourceId ? sources.find((s) => s.id === requirement.sourceId) : undefined;

        return (
          <UnorderedListItem key={requirement.id} className="requirement-list__item">
            <span className={`requirement-status requirement-status--${requirement.status}`}>
              {STATUS_LABEL[requirement.status]}
            </span>{" "}
            <strong>{requirement.label}</strong>
            <AiText text={requirement.explanation} />
            {source ? (
              <SourceLink url={source.url}>{source.label}</SourceLink>
            ) : (
              <Paragraph className="requirement-list__no-source">Geen bron bekend.</Paragraph>
            )}
          </UnorderedListItem>
        );
      })}
    </UnorderedList>
  );
}
