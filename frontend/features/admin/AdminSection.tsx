import type { ReactNode } from "react";
import { Heading } from "@rijkshuisstijl-community/components-react";

type AdminSectionProps = {
  /** Uniek op de pagina; de kop krijgt `${id}-title`. */
  id: string;
  title: string;
  children: ReactNode;
};

/** Eén blok op het beheerscherm. Een <section> met kop, zodat je er met een schermlezer naartoe springt. */
export function AdminSection({ id, title, children }: AdminSectionProps) {
  return (
    <section aria-labelledby={`${id}-title`} className="admin-section">
      <Heading level={2} id={`${id}-title`}>
        {title}
      </Heading>
      {children}
    </section>
  );
}
