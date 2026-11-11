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
