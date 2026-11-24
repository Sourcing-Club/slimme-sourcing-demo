"use client";

import { Fragment, type ComponentProps } from "react";
import NextLink from "next/link";
import { BreadcrumbNav, BreadcrumbNavLink, BreadcrumbNavSeparator } from "@rijkshuisstijl-community/components-react";
import { useSearchStatus } from "@/features/search-status/useSearchStatus";
import { SEARCHES_HREF, searchHref } from "./links";

/** Eén stap in het kruimelpad. */
export type Crumb = { label: string; href: string };

/** Zolang de vacature niet geladen is (of niet te laden is), staat dit op zijn plek. */
export const SEARCH_FALLBACK_LABEL = "Zoekopdracht";

/**
 * De link van NL Design System, maar via next/link: zo blijft de app in de browser (geen nieuwe pagina laden).
 * "nl-link" geeft hem dezelfde opmaak als de andere links in de app.
 */
function BreadcrumbLink({ className, ...props }: ComponentProps<typeof NextLink>) {
  return <NextLink {...props} className={[className, "nl-link"].filter(Boolean).join(" ")} />;
}

type SearchBreadcrumbProps = {
  searchId: string;
  /** Stappen na de vacature. De laatste is de huidige pagina. Leeg: de vacature zelf is de huidige pagina (scherm 4). */
  trail?: Crumb[];
};

/**
 * Kruimelpad op scherm 4 t/m 7: Mijn zoekopdrachten › vacature › … . Zo weet de recruiter altijd bij welke vacature hij
 * is en kan hij met één klik terug. De vacature komt uit GET /searches/{id}: dezelfde query als scherm 4, dus geen
 * extra verzoek als die al geladen is. De titel komt van de recruiter zelf en wordt als platte tekst getoond.
 */
export function SearchBreadcrumb({ searchId, trail = [] }: SearchBreadcrumbProps) {
  const { data } = useSearchStatus(searchId);
  const vacancy = data?.vacancyTitle.trim() || SEARCH_FALLBACK_LABEL;
  const crumbs: Crumb[] = [
    { label: "Mijn zoekopdrachten", href: SEARCHES_HREF },
    { label: vacancy, href: searchHref(searchId) },
    ...trail,
  ];

  return (
    // aria-label in plaats van `label`: dat zou een (verborgen) h2 vóór de h1 van de pagina zetten.
    <BreadcrumbNav aria-label="Kruimelpad" className="search-breadcrumb">
      {crumbs.map((crumb, index) => (
        <Fragment key={crumb.href}>
          {index > 0 && <BreadcrumbNavSeparator>›</BreadcrumbNavSeparator>}
          <BreadcrumbNavLink href={crumb.href} Link={BreadcrumbLink} index={index} current={index === crumbs.length - 1}>
            {crumb.label}
          </BreadcrumbNavLink>
        </Fragment>
      ))}
    </BreadcrumbNav>
  );
}
