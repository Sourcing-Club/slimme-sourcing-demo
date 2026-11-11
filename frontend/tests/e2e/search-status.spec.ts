import { expect, test } from "@playwright/test";
import { expectNoHorizontalScroll, login } from "./helpers";

// Scherm 4 (featurekaart scherm-4-status). De nep-backend zet een lopende zoekopdracht bij elke poll
// een stap verder (mocks/data.ts, runningSearchSteps): bezig → één bron klaar → klaar, met één uitgevallen bron.
test.describe("Status van een zoekopdracht", () => {
  test("volgt een lopende zoekopdracht tot hij klaar is en waarschuwt voor de uitgevallen bron", async ({ page }) => {
    await login(page);
    await page.getByRole("link", { name: "Dierenarts toezicht" }).click();

    await expect(page.getByText(/^De zoekopdracht is bezig/)).toBeVisible();

    // Elke 3 s een poll; na twee polls is hij klaar.
    await expect(page.getByText("De zoekopdracht is klaar.", { exact: false })).toBeVisible({ timeout: 15_000 });
    await expect(page.getByRole("heading", { name: "Eén bron gaf een fout" })).toBeVisible();
    await expect(page.getByText("De bron reageerde niet op tijd.", { exact: false })).toBeVisible();
    await expectNoHorizontalScroll(page);
  });

  test("toont een mislukte zoekopdracht zonder knop naar beoordelen", async ({ page }) => {
    await login(page);
    await page.getByRole("link", { name: "Data-analist" }).click();

    await expect(page.getByText("De zoekopdracht is mislukt", { exact: false }).first()).toBeVisible();
    await expect(page.getByRole("link", { name: "Kandidaten beoordelen" })).toHaveCount(0);
    await expect(page.getByRole("link", { name: "Nieuwe zoekopdracht starten" })).toBeVisible();
  });
});
