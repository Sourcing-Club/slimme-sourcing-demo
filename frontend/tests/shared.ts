import { expect, type Page } from "@playwright/test";
import type { User } from "@/api/types";
import { testUsers } from "@/mocks/data";

// Dezelfde verzonnen accounts in de nep-backend (mocks/data.ts) en in de seeder van de backend
// (backend/app/cli.py, seed-test-users). Alleen het wachtwoord verschilt.
export const [recruiter, admin] = testUsers;

/** Inloggen via het scherm. Gebruik `login()` uit de helpers van e2e of integratie: die kennen het wachtwoord. */
export async function loginWithPassword(page: Page, user: User, password: string) {
  await page.goto("/login");
  await page.getByLabel("E-mailadres").fill(user.email);
  await page.getByLabel("Wachtwoord").fill(password);
  await page.getByRole("button", { name: "Inloggen" }).click();
  await expect(page).toHaveURL(/\/searches$/);
}
