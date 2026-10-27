import type { ReactNode } from "react";
import { Link, VisuallyHidden } from "@rijkshuisstijl-community/components-react";
import { toSafeHttpsUrl } from "@/lib/safe-url";

type SourceLinkProps = {
  /** Link naar de bron (profiel, publicatie). Komt van buiten, dus wordt gecontroleerd. */
  url: unknown;
  /** Zichtbare tekst, bijvoorbeeld de naam van de bron. */
  children: ReactNode;
};

// Ontwerpprincipe AOE §2.2: elke bewering is herleidbaar naar een klikbare bron.
// Alleen veilige https-links worden klikbaar (zie lib/safe-url.ts). Een onveilige of
// ontbrekende link wordt gewone tekst, zodat de recruiter ziet dat de bron niet te openen is.
export function SourceLink({ url, children }: SourceLinkProps) {
  const safeUrl = toSafeHttpsUrl(url);

  if (safeUrl === null) {
    return (
      <span className="source-link source-link--unavailable">
        {children} <span className="source-link__note">(bron niet te openen)</span>
      </span>
    );
  }

  return (
    <Link href={safeUrl} target="_blank" rel="noopener noreferrer" className="source-link">
      {children}
      <VisuallyHidden> (opent in een nieuw venster)</VisuallyHidden>
    </Link>
  );
}
