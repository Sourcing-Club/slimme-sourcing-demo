import { expect, test } from "@playwright/test";
import { expectNoHorizontalScroll, login, recruiter } from "./helpers";

// Scherm 1 (featurekaart scherm-1-inloggen).
test.describe("Inloggen", () => {
  test("stuurt je zonder sessie door naar de inlogpagina", async ({ page }) => {
    await page.goto("/searches");

    await expect(page).toHaveURL(/\/login$/);
    await expect(page.getByRole("heading", { level: 1, name: "Inloggen" })).toBeVisible();
    await expectNoHorizontalScroll(page);
  });

  test("zegt bij een verkeerd wachtwoord niet of het e-mailadres bestaat", async ({ page }) => {
    await page.goto("/login");
    await page.getByLabel("E-mailadres").fill(recruiter.email);
    await page.getByLabel("Wachtwoord").fill("fout-wachtwoord");
    await page.getByRole("button", { name: "Inloggen" }).click();

    // Filter op tekst: Next heeft zelf ook een (lege) role="alert" voor het voorlezen van een nieuwe pagina.
    await expect(page.getByRole("alert").filter({ hasText: "E-mailadres of wachtwoord klopt niet" })).toBeVisible();
    await expect(page).toHaveURL(/\/login$/);
  });

  test("logt in en weer uit", async ({ page }) => {
    await login(page);
    await expect(page.getByText(`Ingelogd als ${recruiter.email}`)).toBeVisible();
    await expectNoHorizontalScroll(page);

    await page.getByRole("button", { name: "Uitloggen" }).click();

    await expect(page).toHaveURL(/\/login$/);
    await expect(page.getByRole("button", { name: "Uitloggen" })).toHaveCount(0);
  });
});
