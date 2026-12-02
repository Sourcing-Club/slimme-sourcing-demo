import type { ReactNode } from "react";
import { Heading, Paragraph } from "@rijkshuisstijl-community/components-react";

type PageHeadingProps = {
  /** De kop (h1) van de pagina. */
  title: ReactNode;
  /** Kleine regel boven de kop, bijv. de vacature waar de pagina bij hoort. */
  context?: ReactNode;
  /** Naast de kop, bijv. een status-label. Valt op een smal scherm onder de kop. */
  aside?: ReactNode;
};

// Kop van een pagina met de context erboven. De context staat in de HTML vóór de h1, zodat een schermlezer hem in
// dezelfde volgorde voorleest als je hem ziet (niet de PreHeading van NL Design System: die zet hem na de h1).
export function PageHeading({ title, context, aside }: PageHeadingProps) {
  return (
    <div className="page-heading">
      <div className="page-heading__titles">
        {context && <Paragraph className="page-heading__context">{context}</Paragraph>}
        <Heading level={1}>{title}</Heading>
      </div>
      {aside}
    </div>
  );
}
