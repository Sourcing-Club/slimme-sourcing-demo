import { DataSummary, DataSummaryItem } from "@rijkshuisstijl-community/components-react";
import type { SourceRef } from "@/api/types";
import { SafeText } from "@/components/SafeText";
import { SourceLink } from "@/components/SourceLink";
import { sourceName } from "./candidate-text";

type ProfileFactsProps = {
  /** Overige gegevens van de bron (bijv. opleiding, eerdere functies). Kan ontbreken bij een oudere backend. */
  details?: Record<string, string>;
  sources: SourceRef[];
  /** Tekst van de bron. Alleen meegeven als er geen andere uitleg op de pagina staat (kaart zonder AI). */
  profileText?: string;
};

/** De gegevens met een label en een waarde, zonder lege. Labels en waarden komen van de bron: platte tekst. */
export function detailEntries(details: Record<string, string> | undefined): [string, string][] {
  return Object.entries(details ?? {})
    .map(([label, value]): [string, string] => [label.trim(), String(value ?? "").trim()])
    .filter(([label, value]) => label !== "" && value !== "");
}

// Feiten van het profiel zelf, geen AI (scherm 5 en 6): opleiding, sinds, eerdere functies en waar we de kandidaat
// vonden. Zo kan de recruiter ook beslissen als de AI nog niets beoordeelde (de zoekbackend vult de AI-velden nu niet).
// "Gevonden via" maakt elke bron klikbaar (AOE §2.2); alleen https-links worden een link (SourceLink).
export function ProfileFacts({ details, sources, profileText }: ProfileFactsProps) {
  const entries = detailEntries(details);
  const text = profileText?.trim();

  return (
    <DataSummary appearance="row" className="profile-facts">
      {entries.map(([label, value]) => (
        <DataSummaryItem key={label} itemKey={label} itemValue={value} />
      ))}
      {text && (
        <div className="rhc-data-summary__item">
          <dt className="rhc-data-summary__item-key">Beschrijving</dt>
          <dd className="rhc-data-summary__item-value profile-facts__quote">
            <SafeText text={text} />
          </dd>
        </div>
      )}
      <div className="rhc-data-summary__item">
        <dt className="rhc-data-summary__item-key">Gevonden via</dt>
        <dd className="rhc-data-summary__item-value">
          {sources.length === 0 ? (
            "Geen bron bekend."
          ) : (
            <ul className="profile-facts__sources">
              {sources.map((source) => (
                <li key={source.id}>
                  <SourceLink url={source.url}>{sourceName(source.label)}</SourceLink>
                </li>
              ))}
            </ul>
          )}
        </dd>
      </div>
    </DataSummary>
  );
}
