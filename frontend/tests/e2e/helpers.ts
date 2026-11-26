import AxeBuilder from "@axe-core/playwright";
import { expect, type Page } from "@playwright/test";
import type { User } from "@/api/types";
import { TEST_PASSWORD } from "@/mocks/data";
import { loginWithPassword, recruiter } from "../shared";

export { admin, recruiter } from "../shared";

/**
 * Inloggen via het scherm, met het wachtwoord van de nep-backend. De nep-backend onthoudt de sessie alleen in de
 * geopende pagina: na `page.goto` ben je weer uitgelogd. Ga na het inloggen dus verder door te klikken.
 */
export function login(page: Page, user: User = recruiter) {
  return loginWithPassword(page, user, TEST_PASSWORD);
}

/** Werkt vanaf 320 px: de pagina past in de breedte en je hoeft niet opzij te scrollen (WCAG 1.4.10). */
export async function expectNoHorizontalScroll(page: Page) {
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(0);
}

/** 0 axe-fouten op WCAG 2.2 AA (testplan R7). axe vindt niet alles: de toetsenbordtests en een handmatige check blijven nodig. */
export async function expectNoAxeViolations(page: Page) {
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  // Alleen id, uitleg en de elementen: dan zie je in de testuitvoer direct wat er mis is.
  const violations = results.violations.map(({ id, help, nodes }) => ({ id, help, targets: nodes.map((n) => n.target) }));
  expect(violations).toEqual([]);
}

/** Na het inloggen naar scherm 5 (kandidaten beoordelen) van de zoekopdracht met de fictieve kandidaten, via de knoppen. */
export async function openReview(page: Page) {
  await login(page);
  await page.getByRole("link", { name: "Inspecteur voedselveiligheid" }).click();
  await page.getByRole("link", { name: "Kandidaten beoordelen" }).click();
  await expect(page.getByRole("article").first()).toBeVisible();
}

/** De kaart van één kandidaat op scherm 5, gevonden via de naam (h2). */
export function candidateCard(page: Page, name: string) {
  return page.locator("article").filter({ has: page.getByRole("heading", { level: 2, name, exact: true }) });
}

/**
 * Een knop met de naam van de kandidaat erachter, zoals "Goedkeuren: Lotte Voorbeeld". Chrome zet een spatie vóór de
 * dubbele punt, omdat de naam in een verborgen <span> staat; daarom een reguliere expressie.
 */
export function decisionButton(page: Page, action: "Goedkeuren" | "Afwijzen" | "Toch afwijzen", name: string) {
  return page.getByRole("button", { name: new RegExp(`^${action}\\s?: ${name}$`) });
}
