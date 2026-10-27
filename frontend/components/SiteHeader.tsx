import Link from "next/link";
import { PageHeader } from "@rijkshuisstijl-community/components-react";

export function SiteHeader() {
  return (
    <PageHeader>
      <div className="page-content">
        <Link href="/searches" className="nl-link">
          Slimme Sourcing
        </Link>
      </div>
    </PageHeader>
  );
}
