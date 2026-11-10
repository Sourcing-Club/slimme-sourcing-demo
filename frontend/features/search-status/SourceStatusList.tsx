import { Paragraph } from "@rijkshuisstijl-community/components-react";
import type { SourceProgress } from "@/api/types";
import { StatusLabel } from "@/components/StatusLabel";
import { candidateCountText } from "./status-text";

// Status per bron (featurekaart scherm 4): bezig, klaar of fout, als tekst en niet alleen als kleur.
// Naam en melding komen van de backend en worden als platte tekst getoond.
export function SourceStatusList({ sources }: { sources: SourceProgress[] }) {
  if (sources.length === 0) return <Paragraph>Er zijn geen bronnen bekend voor deze zoekopdracht.</Paragraph>;

  return (
    <ul className="utrecht-unordered-list source-status-list">
      {sources.map((source) => (
        <li key={source.methodId} className="utrecht-unordered-list__item">
          <strong>{source.name}</strong>
          {": "}
          <StatusLabel status={source.status} />
          {source.status === "done" && `, ${candidateCountText(source.candidateCount)}`}
          {source.status === "failed" && source.message && <span className="source-status-list__message"> ({source.message})</span>}
        </li>
      ))}
    </ul>
  );
}
