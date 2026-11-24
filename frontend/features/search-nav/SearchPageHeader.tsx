"use client";

import { PageHeading } from "@/components/PageHeading";
import { useSearchStatus } from "@/features/search-status/useSearchStatus";
import { type Crumb, SearchBreadcrumb } from "./SearchBreadcrumb";

type SearchPageHeaderProps = {
  searchId: string;
  /** Stappen na de vacature; de laatste is deze pagina. */
  trail: Crumb[];
  /** De kop (h1). */
  title: string;
};

/** Kruimelpad + kop met de vacature erboven, voor scherm 5 (beoordelen) en 7 (exporteren). */
export function SearchPageHeader({ searchId, trail, title }: SearchPageHeaderProps) {
  const { data } = useSearchStatus(searchId);

  return (
    <>
      <SearchBreadcrumb searchId={searchId} trail={trail} />
      <PageHeading title={title} context={data?.vacancyTitle ? `Vacature: ${data.vacancyTitle}` : undefined} />
    </>
  );
}
