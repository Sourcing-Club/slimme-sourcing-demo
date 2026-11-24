import Link from "next/link";
import { Paragraph, VisuallyHidden } from "@rijkshuisstijl-community/components-react";
import type { Neighbour } from "@/features/review/review-stats";
import { candidateHref } from "@/features/search-nav/links";

const SECONDARY_BUTTON_LINK = "utrecht-button-link utrecht-button-link--html-a utrecht-button-link--secondary-action";

type CandidatePagerProps = {
  searchId: string;
  previous: Neighbour | null;
  next: Neighbour | null;
  /** Plek in de lijst, vanaf 1. */
  position: number;
  total: number;
};

// Vorige en volgende kandidaat op scherm 6, in dezelfde volgorde als scherm 5 (hoogste score eerst).
// Zo hoeft de recruiter niet na elke kandidaat terug naar de lijst.
export function CandidatePager({ searchId, previous, next, position, total }: CandidatePagerProps) {
  return (
    <nav aria-label="Andere kandidaten" className="candidate-pager">
      <Paragraph className="candidate-pager__position">
        Kandidaat {position} van {total}
      </Paragraph>
      <div className="candidate-pager__links">
        {next && (
          <Link href={candidateHref(searchId, next.id)} className={SECONDARY_BUTTON_LINK}>
            Volgende kandidaat<VisuallyHidden>: {next.name}</VisuallyHidden>
            <span aria-hidden="true"> ›</span>
          </Link>
        )}
        {previous && (
          <Link href={candidateHref(searchId, previous.id)} className="nl-link candidate-pager__previous">
            <span aria-hidden="true">‹ </span>
            Vorige kandidaat<VisuallyHidden>: {previous.name}</VisuallyHidden>
          </Link>
        )}
      </div>
    </nav>
  );
}
