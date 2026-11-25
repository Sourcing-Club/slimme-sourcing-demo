import { expect, test } from "@playwright/test";
import { expectNoHorizontalScroll, login } from "./helpers";

// Scherm 3 (featurekaart scherm-3-vacature).
test.describe("Vacature invoeren", () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole("link", { name: "Nieuwe zoekopdracht" }).click();
    await expect(page).toHaveURL(/\/searches\/new$/);
  });

  test("toont de fouten bij het veld als je niets invult, en start niets", async ({ page }) => {
    await page.getByRole("button", { name: "Zoeken starten" }).click();

    await expect(page.getByText("Plak de tekst van de vacature.")).toBeVisible();
    await expect(page.getByText("Kies waar we zoeken: in Nederland of in de hele EU.")).toBeVisible();
    await expect(page).toHaveURL(/\/searches\/new$/);
    await expectNoHorizontalScroll(page);
  });

  test("start een zoekopdracht en gaat door naar de status", async ({ page }) => {
    await page.getByLabel("Vacaturetekst").fill("Toezichthoudend dierenarts. Diploma diergeneeskunde verplicht.");
    await page.getByLabel("Nederland").check();
    await page.getByRole("button", { name: "Zoeken starten" }).click();

    // De nep-backend geeft 202 met het id van de eerste testzoekopdracht.
    await expect(page).toHaveURL(/\/searches\/zoek-001$/);
    await expect(page.getByRole("heading", { level: 2, name: "Status per bron" })).toBeVisible();
  });
});
