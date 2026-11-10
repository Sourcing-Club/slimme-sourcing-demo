import { Heading } from "@rijkshuisstijl-community/components-react";
import { ExportOverview } from "@/features/export/ExportOverview";

// Scherm 7 · featurekaart: docs/ai-workflow/features/scherm-7-export.md (issue #163)
export default async function ExportPage({ params }: PageProps<"/searches/[id]/export">) {
  const { id } = await params;

  return (
    <>
      <Heading level={1}>Exporteren naar Word</Heading>
      <ExportOverview searchId={id} />
    </>
  );
}
