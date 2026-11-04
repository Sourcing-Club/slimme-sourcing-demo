import Link from "next/link";
import { PageHeader } from "@rijkshuisstijl-community/components-react";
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
      </div>
    </PageHeader>
  );
}
