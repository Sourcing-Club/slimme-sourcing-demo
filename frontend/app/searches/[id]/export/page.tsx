import type { Metadata } from "next";
import { ExportOverview } from "@/features/export/ExportOverview";
import { exportHref } from "@/features/search-nav/links";
import { SearchPageHeader } from "@/features/search-nav/SearchPageHeader";

// Paginatitel (WCAG 2.4.2). Geen naam van een kandidaat of vacature: de titel komt in de geschiedenis van de browser.
export const metadata: Metadata = { title: "Exporteren naar Word" };

// Scherm 7 · featurekaart: docs/ai-workflow/features/scherm-7-export.md (issue #163)
export default async function ExportPage({ params }: PageProps<"/searches/[id]/export">) {
  const { id } = await params;

  return (
    <>
      <SearchPageHeader searchId={id} trail={[{ label: "Exporteren", href: exportHref(id) }]} title="Exporteren naar Word" />
      <ExportOverview searchId={id} />
    </>
  );
}
