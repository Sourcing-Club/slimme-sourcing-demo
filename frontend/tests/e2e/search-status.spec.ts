import { expect, test } from "@playwright/test";
import { expectNoHorizontalScroll, login } from "./helpers";

// Scherm 4 (featurekaart scherm-4-status). De nep-backend zet een lopende zoekopdracht bij elke keer ophalen
// een stap verder (mocks/data.ts, runningSearchSteps): bezig → één bron klaar → klaar, met één uitgevallen bron.
test.describe("Status van een zoekopdracht", () => {
  test("volgt een lopende zoekopdracht tot hij klaar is en waarschuwt voor de uitgevallen bron", async ({ page }) => {
    await login(page);
    await page.getByRole("link", { name: "Dierenarts toezicht" }).click();

    await expect(page.getByText("De zoekopdracht is bezig")).toBeVisible();

    // Eerste keer ophalen, daarna elke 3 s (`POLL_INTERVAL_MS`); de 3e keer is hij klaar.
    await expect(page.getByText("De zoekopdracht is klaar.")).toBeVisible({ timeout: 15_000 });
    await expect(page.getByRole("heading", { name: "Eén bron gaf een fout" })).toBeVisible();
    await expect(page.getByText("De bron reageerde niet op tijd.")).toBeVisible();
    await expectNoHorizontalScroll(page);
  });

  test("toont een mislukte zoekopdracht zonder knop naar beoordelen", async ({ page }) => {
    await login(page);
    await page.getByRole("link", { name: "Data-analist" }).click();

    await expect(page.getByText("De zoekopdracht is mislukt").first()).toBeVisible();
    await expect(page.getByRole("link", { name: "Kandidaten beoordelen" })).toHaveCount(0);
    await expect(page.getByRole("link", { name: "Nieuwe zoekopdracht starten" })).toBeVisible();
  });
});
