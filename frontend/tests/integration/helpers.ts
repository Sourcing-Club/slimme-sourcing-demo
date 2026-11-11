import { expect, type Page } from "@playwright/test";
import type { User } from "@/api/types";
import { loginWithPassword, recruiter } from "../shared";

export { admin, recruiter } from "../shared";

/** Het wachtwoord van de testaccounts staat niet in de code: het komt uit SEED_PASSWORD, net als bij de seeder. */
export function seedPassword(): string {
  const password = process.env.SEED_PASSWORD;
  if (!password) throw new Error("Zet SEED_PASSWORD: hetzelfde wachtwoord als bij seed-test-users van de backend.");
  return password;
}

/** Inloggen via het scherm. De echte backend zet een sessiecookie, dus `page.goto` daarna kan gewoon. */
export function login(page: Page, user: User = recruiter) {
  return loginWithPassword(page, user, seedPassword());
}

/** Wacht tot alles geladen is en controleert dat de backend nergens een fout gaf. */
export async function expectLoadedWithoutErrors(page: Page) {
  // Alle laadteksten (components/LoadingStatus.tsx) eindigen op "…", zoals "Fouten laden…". Andere role="status"
  // blijven staan, zoals "Alles werkt." op het beheerscherm.
  await expect(page.getByRole("status").filter({ hasText: "…" })).toHaveCount(0);
  // Elke fout van de backend (problem+json) toont een foutcode (components/ErrorMessage.tsx).
  await expect(page.getByText("Foutcode:")).toHaveCount(0);
}
