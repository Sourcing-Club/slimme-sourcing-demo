import { expect, type Page } from "@playwright/test";
import type { User } from "@/api/types";
import { TEST_PASSWORD, testUsers } from "@/mocks/data";

export const [recruiter, admin] = testUsers;

/**
 * Inloggen via het scherm. De nep-backend onthoudt de sessie alleen in de geopende pagina:
 * na `page.goto` ben je weer uitgelogd. Ga na het inloggen dus verder door te klikken.
 */
export async function login(page: Page, user: User = recruiter) {
  await page.goto("/login");
  await page.getByLabel("E-mailadres").fill(user.email);
  await page.getByLabel("Wachtwoord").fill(TEST_PASSWORD);
  await page.getByRole("button", { name: "Inloggen" }).click();
  await expect(page).toHaveURL(/\/searches$/);
}

/** Werkt vanaf 320 px: de pagina past in de breedte en je hoeft niet opzij te scrollen (WCAG 1.4.10). */
export async function expectNoHorizontalScroll(page: Page) {
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(0);
}
