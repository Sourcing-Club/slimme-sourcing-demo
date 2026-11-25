import { expect, test } from "@playwright/test";
import { expectNoHorizontalScroll, login } from "./helpers";

// Scherm 2 (featurekaart scherm-2-overzicht).
test.describe("Mijn zoekopdrachten", () => {
  test("toont de zoekopdrachten met hun status, zonder dat de pagina opzij schuift", async ({ page }) => {
    await login(page);

    const overview = page.getByRole("region", { name: "Mijn zoekopdrachten" });
    await expect(overview.getByRole("rowheader")).toHaveText([
      "Inspecteur voedselveiligheid",
      "Dierenarts toezicht",
      "Data-analist",
    ]);
    await expect(overview.getByText("Klaar")).toBeVisible();
    await expect(overview.getByText("Bezig")).toBeVisible();
    await expect(page.getByText("Zoekopdrachten worden na 30 dagen automatisch verwijderd.")).toBeVisible();
    // Op 320 px mag alleen de tabel opzij schuiven, niet de hele pagina.
    await expectNoHorizontalScroll(page);
  });

  test("gaat naar een nieuwe zoekopdracht en weer terug", async ({ page }) => {
    await login(page);
    await page.getByRole("link", { name: "Nieuwe zoekopdracht" }).click();
    await expect(page).toHaveURL(/\/searches\/new$/);

    await page.getByRole("link", { name: "Annuleren" }).click();

    await expect(page).toHaveURL(/\/searches$/);
    await expect(page.getByRole("heading", { level: 1, name: "Mijn zoekopdrachten" })).toBeVisible();
  });
});
