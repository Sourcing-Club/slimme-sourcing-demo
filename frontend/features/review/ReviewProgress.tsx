import Link from "next/link";
import { Alert, Paragraph } from "@rijkshuisstijl-community/components-react";
import { reviewHref } from "@/features/search-nav/links";
import type { ReviewCounts } from "./review-stats";

const PRIMARY_BUTTON_LINK = "utrecht-button-link utrecht-button-link--html-a utrecht-button-link--primary-action";

type ReviewProgressProps = {
  searchId: string;
  counts: ReviewCounts;
  /** Op scherm 4 staat er ook een knop naar beoordelen; op scherm 5 ben je daar al. */
  showReviewLink?: boolean;
};

/** "7 te beoordelen · 2 goedgekeurd". */
export function countsText({ open, approved }: ReviewCounts): string {
  return `${open} te beoordelen · ${approved} goedgekeurd`;
}

// Hoe ver is de recruiter, en wat is de volgende stap? Op scherm 4 (zoekopdracht) en bovenaan scherm 5 (beoordelen).
// Afgewezen kandidaten zijn verwijderd en tellen niet mee. De knop is een link (hij gaat naar een andere pagina).
// Geen knop naar een export: de Word-export is eruit (26-11-2026), die paste niet bij de werkwijze van HR.
export function ReviewProgress({ searchId, counts, showReviewLink = false }: ReviewProgressProps) {
  const allReviewed = counts.total > 0 && counts.open === 0;

  return (
    <div className="review-progress">
      <Paragraph className="review-progress__counts">{countsText(counts)}</Paragraph>
      {allReviewed && (
        <Alert type="ok">
          <Paragraph>Alles beoordeeld.</Paragraph>
        </Alert>
      )}
      {showReviewLink && (
        <div className="review-progress__actions">
          <Link href={reviewHref(searchId)} className={PRIMARY_BUTTON_LINK}>
            Kandidaten beoordelen
          </Link>
        </div>
      )}
    </div>
  );
}
