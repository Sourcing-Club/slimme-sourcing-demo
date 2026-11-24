import { VisuallyHidden } from "@rijkshuisstijl-community/components-react";
import type { Decision } from "@/api/types";

const LABELS: Record<Exclude<Decision, "rejected">, string> = {
  open: "Te beoordelen",
  approved: "Goedgekeurd",
};

// Besluit van de recruiter als label bij de naam (scherm 5 en 6). Altijd als tekst, niet alleen als kleur (WCAG 1.4.1).
// Een afgewezen kandidaat is verwijderd (AOE §5.3) en krijgt dus geen label.
export function DecisionBadge({ decision }: { decision: Decision }) {
  if (decision === "rejected") return null;
  return (
    <span className={`decision-badge decision-badge--${decision}`}>
      <VisuallyHidden>Status: </VisuallyHidden>
      {LABELS[decision]}
    </span>
  );
}
