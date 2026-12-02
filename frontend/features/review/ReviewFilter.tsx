import { Fieldset, FormFieldRadio } from "@rijkshuisstijl-community/components-react";
import type { Candidate } from "@/api/types";
import type { ReviewCounts } from "./review-stats";

export type ReviewFilterValue = "all" | "open" | "approved";

const OPTIONS: { value: ReviewFilterValue; label: string; count: keyof ReviewCounts }[] = [
  { value: "all", label: "Alle", count: "total" },
  { value: "open", label: "Te beoordelen", count: "open" },
  { value: "approved", label: "Goedgekeurd", count: "approved" },
];

/** Past de kandidaat bij het gekozen filter? */
export function matchesFilter(candidate: Pick<Candidate, "decision">, filter: ReviewFilterValue): boolean {
  return filter === "all" || candidate.decision === filter;
}

// Het filter staat alleen in sessionStorage, nooit in de database (featurekaart scherm 5, "Let op").
function storageKey(searchId: string) {
  return `review-filter:${searchId}`;
}

// sessionStorage kan uit staan (privémodus, beleid). Dan werkt het filter nog wel, alleen wordt het niet onthouden.
export function readFilter(searchId: string): ReviewFilterValue {
  try {
    const stored = window.sessionStorage.getItem(storageKey(searchId));
    return OPTIONS.some((option) => option.value === stored) ? (stored as ReviewFilterValue) : "all";
  } catch {
    return "all";
  }
}

export function storeFilter(searchId: string, filter: ReviewFilterValue) {
  try {
    window.sessionStorage.setItem(storageKey(searchId), filter);
  } catch {
    // Niet erg: het filter geldt dan alleen tot je de pagina verlaat.
  }
}

type ReviewFilterProps = {
  value: ReviewFilterValue;
  counts: ReviewCounts;
  onChange: (value: ReviewFilterValue) => void;
};

/** Keuzerondjes met aantallen: Alle (9) · Te beoordelen (7) · Goedgekeurd (2). */
export function ReviewFilter({ value, counts, onChange }: ReviewFilterProps) {
  return (
    <Fieldset legend="Toon" className="review-filter">
      {OPTIONS.map((option) => (
        <FormFieldRadio
          key={option.value}
          name="review-filter"
          value={option.value}
          label={`${option.label} (${counts[option.count]})`}
          checked={value === option.value}
          onChange={() => onChange(option.value)}
        />
      ))}
    </Fieldset>
  );
}
