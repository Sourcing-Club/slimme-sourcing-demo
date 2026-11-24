import Link from "next/link";
import { Alert, Paragraph } from "@rijkshuisstijl-community/components-react";
import { exportHref, reviewHref } from "@/features/search-nav/links";
import type { ReviewCounts } from "./review-stats";

const PRIMARY_BUTTON_LINK = "utrecht-button-link utrecht-button-link--html-a utrecht-button-link--primary-action";
const SECONDARY_BUTTON_LINK = "utrecht-button-link utrecht-button-link--html-a utrecht-button-link--secondary-action";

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
// Afgewezen kandidaten zijn verwijderd en tellen niet mee. De knoppen zijn links (ze gaan naar een andere pagina).
export function ReviewProgress({ searchId, counts, showReviewLink = false }: ReviewProgressProps) {
  const allReviewed = counts.total > 0 && counts.open === 0;
  const exportLink = counts.approved > 0 && (
    <Link href={exportHref(searchId)} className={showReviewLink ? SECONDARY_BUTTON_LINK : PRIMARY_BUTTON_LINK}>
      Naar export ({counts.approved})
    </Link>
  );

  return (
    <div className="review-progress">
      <Paragraph className="review-progress__counts">{countsText(counts)}</Paragraph>
      {allReviewed && (
        <Alert type="ok">
          <Paragraph>
            {counts.approved > 0
              ? "Je hebt alle kandidaten beoordeeld. Zet de goedgekeurde kandidaten in een Word-bestand."
              : "Je hebt alle kandidaten beoordeeld."}
          </Paragraph>
        </Alert>
      )}
      {(showReviewLink || exportLink) && (
        <div className="review-progress__actions">
          {showReviewLink && (
            <Link href={reviewHref(searchId)} className={PRIMARY_BUTTON_LINK}>
              Kandidaten beoordelen
            </Link>
          )}
          {exportLink}
        </div>
      )}
    </div>
  );
}
