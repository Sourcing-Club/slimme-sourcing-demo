import { expect, test } from "@playwright/test";
import { admin, expectNoAxeViolations, login, recruiter } from "./helpers";

// Issue #172: WCAG 2.2 AA op scherm 1 (inloggen), 2 (overzicht), 3 (vacature) en 8 (beheer). axe draait in elke
// browser uit playwright.config.ts, dus ook op 320 px. Fouten en meldingen tellen mee: die zie je alleen na een actie.
test.describe("Toegankelijkheid inloggen", () => {
  test("het lege inlogscherm", async ({ page }) => {
    await page.goto("/login");
    await expect(page.getByRole("heading", { level: 1, name: "Inloggen" })).toBeVisible();
    await expectNoAxeViolations(page);
  });

  test("met fouten bij de velden", async ({ page }) => {
    await page.goto("/login");
    await page.getByRole("button", { name: "Inloggen" }).click();
    await expect(page.getByText("Vul je e-mailadres in.")).toBeVisible();
    await expectNoAxeViolations(page);
  });

  test("met een melding van de server", async ({ page }) => {
    await page.goto("/login");
    await page.getByLabel("E-mailadres").fill(recruiter.email);
    await page.getByLabel("Wachtwoord").fill("fout-wachtwoord");
    await page.getByRole("button", { name: "Inloggen" }).click();
    await expect(page.getByRole("alert").filter({ hasText: "E-mailadres of wachtwoord klopt niet" })).toBeVisible();
    await expectNoAxeViolations(page);
  });

  test("is helemaal met het toetsenbord te doen", async ({ page, isMobile }) => {
    test.skip(isMobile, "Een telefoon heeft geen Tab-toets.");
    await page.goto("/login");
    // Met de nep-backend staat het scherm er pas als MSW draait (app/providers.tsx).
    await expect(page.getByRole("heading", { level: 1, name: "Inloggen" })).toBeVisible();

    // Eerste Tab: de skiplink (WCAG 2.4.1). Daarna de velden en de knop, in de volgorde van het scherm.
    await page.keyboard.press("Tab");
    await expect(page.getByRole("link", { name: "Naar de inhoud" })).toBeFocused();
    await page.keyboard.press("Enter");
    await page.keyboard.press("Tab");
    await expect(page.getByLabel("E-mailadres")).toBeFocused();
    await page.keyboard.type(recruiter.email);
    await page.keyboard.press("Tab");
    await expect(page.getByLabel("Wachtwoord")).toBeFocused();
    await page.keyboard.type("fout-wachtwoord");
    await page.keyboard.press("Enter");

    await expect(page.getByRole("alert").filter({ hasText: "E-mailadres of wachtwoord klopt niet" })).toBeVisible();
  });
});

test.describe("Toegankelijkheid overzicht en beheer", () => {
  test("mijn zoekopdrachten", async ({ page }) => {
    await login(page);
    await expect(page.getByRole("region", { name: "Mijn zoekopdrachten" }).getByRole("rowheader").first()).toBeVisible();
    await expectNoAxeViolations(page);
  });

  test("het beheerscherm", async ({ page }) => {
    await login(page, admin);
    await page.getByRole("link", { name: "Beheer" }).click();
    await expect(page.getByRole("heading", { level: 2, name: "Exports van kandidatenlijsten" })).toBeVisible();
    // Wachten tot alle tabellen geladen zijn (de laadteksten eindigen op "…").
    await expect(page.getByRole("status").filter({ hasText: "…" })).toHaveCount(0);
    await expectNoAxeViolations(page);
  });
});

test.describe("Toegankelijkheid vacature invoeren", () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole("link", { name: "Nieuwe zoekopdracht" }).click();
    // Wachten op de zoekmethoden uit de nep-backend, anders scant axe een half geladen formulier.
    await expect(page.getByRole("checkbox").first()).toBeVisible();
  });

  test("het lege formulier", async ({ page }) => {
    await expectNoAxeViolations(page);
  });

  test("met fouten bij de velden", async ({ page }) => {
    await page.getByRole("button", { name: "Zoeken starten" }).click();
    await expect(page.getByText("Plak de tekst van de vacature.")).toBeVisible();
    await expectNoAxeViolations(page);
  });

  test("met een link en met een bestand", async ({ page }) => {
    await page.getByRole("radio", { name: "Link naar de vacature" }).check();
    await expect(page.getByRole("textbox", { name: "Link naar de vacature" })).toBeVisible();
    await expectNoAxeViolations(page);

    await page.getByLabel("Bestand uploaden").check();
    await expect(page.getByLabel("Vacaturebestand")).toBeAttached();
    await expectNoAxeViolations(page);
  });

  test("is helemaal met het toetsenbord te doen", async ({ page, isMobile }) => {
    test.skip(isMobile, "Een telefoon heeft geen Tab-toets.");

    // Invoersoort kiezen met de pijltjes (radiogroep), dan de tekst. Het eerste veld krijgt de focus na de fout.
    await page.getByRole("radio", { name: "Tekst plakken" }).focus();
    await page.keyboard.press("ArrowDown");
    await expect(page.getByRole("radio", { name: "Link naar de vacature" })).toBeChecked();
    await page.keyboard.press("ArrowUp");
    await expect(page.getByRole("radio", { name: "Tekst plakken" })).toBeChecked();

    await page.keyboard.press("Tab");
    await expect(page.getByLabel("Vacaturetekst")).toBeFocused();
    await page.keyboard.type("Toezichthoudend dierenarts");
    await page.keyboard.press("Tab");
    await expect(page.getByLabel("Nederland")).toBeFocused();
    await page.keyboard.press("Space");
    await expect(page.getByLabel("Nederland")).toBeChecked();

    await page.getByRole("button", { name: "Zoeken starten" }).focus();
    await page.keyboard.press("Enter");
    await expect(page).toHaveURL(/\/searches\/zoek-001$/);
  });
});
