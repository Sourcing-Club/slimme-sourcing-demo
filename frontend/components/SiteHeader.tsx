import Link from "next/link";
import { PageHeader } from "@rijkshuisstijl-community/components-react";
import { UserMenu } from "@/auth/UserMenu";

export function SiteHeader() {
  return (
    <PageHeader>
      <div className="page-content site-header">
        <Link href="/searches" className="nl-link">
          Slimme Sourcing
        </Link>
        <UserMenu />
      </div>
    </PageHeader>
  );
}
