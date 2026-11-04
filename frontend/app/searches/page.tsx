import Link from "next/link";
import { Heading } from "@rijkshuisstijl-community/components-react";
import { SearchOverview } from "@/features/search-overview/SearchOverview";

export default function SearchesPage() {
  return (
    <>
      <div className="page-title">
        <Heading level={1}>Mijn zoekopdrachten</Heading>
        {/* Een link die eruitziet als knop: het gaat naar een andere pagina (scherm 3). */}
        <Link
          href="/searches/new"
          className="utrecht-button-link utrecht-button-link--html-a utrecht-button-link--primary-action"
        >
          Nieuwe zoekopdracht
        </Link>
      </div>
      <SearchOverview />
    </>
  );
}
