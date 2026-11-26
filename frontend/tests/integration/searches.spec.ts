import { expect, test } from "@playwright/test";
import { expectLoadedWithoutErrors, login } from "./helpers";

// Schermen 2, 3 en 4 met de echte backend. Wachten tot een zoekopdracht klaar is doen we hier niet: de bron zoekt
// via SearXNG op internet, en dat is traag en elke keer anders. Het pollen tot "klaar" testen de e2e-tests.
test.describe("Zoekopdrachten", () => {
  test("laadt het overzicht en de zoekmethoden uit de backend", async ({ page }) => {
    await login(page);
    await expectLoadedWithoutErrors(page);

    await page.getByRole("link", { name: "Nieuwe zoekopdracht" }).click();
    await expect(page.getByRole("checkbox", { name: /LinkedIn/ })).toBeChecked();
    await expectLoadedWithoutErrors(page);
  });

  test("start een zoekopdracht (202) en toont de status uit de backend", async ({ page }) => {
    await login(page);
    await page.getByRole("link", { name: "Nieuwe zoekopdracht" }).click();

    // De backend haalt de functietitel uit de eerste regel (backend/app/services/vacancy.py).
    await page.getByLabel("Vacaturetekst").fill("Toezichthoudend dierenarts\nDiploma diergeneeskunde verplicht.");
    await page.getByLabel("Nederland").check();
    await page.getByRole("button", { name: "Zoeken starten" }).click();

    await expect(page).toHaveURL(/\/searches\/(?!new$)[^/]+$/);
    await expect(page.getByText("Vacature: Toezichthoudend dierenarts")).toBeVisible();
    await expect(page.getByRole("heading", { level: 2, name: "Status per bron" })).toBeVisible();
    await expectLoadedWithoutErrors(page);
  });

  // Issue #172: opgeslagen XSS. De backend bewaart de titel zoals hij is; de frontend moet hem als tekst tonen.
  test("toont HTML uit de vacaturetekst als tekst op de status en in het overzicht", async ({ page }) => {
    const title = `Inspecteur <img src=x onerror="alert('xss')">`;
    const dialogs: string[] = [];
    page.on("dialog", (dialog) => {
      dialogs.push(dialog.message());
      void dialog.dismiss();
    });

    await login(page);
    await page.getByRole("link", { name: "Nieuwe zoekopdracht" }).click();
    await page.getByLabel("Vacaturetekst").fill(`${title}\nDiploma verplicht.`);
    await page.getByLabel("Nederland").check();
    await page.getByRole("button", { name: "Zoeken starten" }).click();

    await expect(page.getByText(`Vacature: ${title}`)).toBeVisible();
    await page.getByRole("link", { name: "Slimme Sourcing" }).click();
    await expect(page.getByRole("link", { name: title }).first()).toBeVisible();

    await expect(page.locator('img[src="x"]')).toHaveCount(0);
    expect(dialogs).toEqual([]);
  });
});
