import Link from "next/link";
import { PageHeader, Paragraph, SecondaryActionButton } from "@rijkshuisstijl-community/components-react";
import { UserMenu } from "@/auth/UserMenu";

export function SiteHeader() {
  return (
    <PageHeader>
      <div className="page-content site-header">
        {/* Naam van de app: een link naar de startpagina, opgemaakt als naam en niet als knop of gewone link. */}
        <Link href="/searches" className="nl-link site-header__name">
          Slimme Sourcing
        </Link>
        <UserMenu />
        {/* Plekhouder: tijdens "Even controleren of je bent ingelogd…" (AuthGuard) houdt deze onzichtbare kopie van
            het menu de ruimte vrij. Anders springt de pagina omlaag zodra het menu verschijnt (CLS, issue #172).
            globals.css toont hem alleen tijdens die controle. Het adres is verzonnen, zo lang als een gewoon adres. */}
        <div className="user-menu user-menu--placeholder" aria-hidden="true">
          <Paragraph>Ingelogd als gebruiker@example.org</Paragraph>
          <SecondaryActionButton type="button" tabIndex={-1}>
            Uitloggen
          </SecondaryActionButton>
        </div>
      </div>
    </PageHeader>
  );
}
