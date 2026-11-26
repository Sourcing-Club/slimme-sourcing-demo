import { expect, test } from "@playwright/test";
import { admin, candidateCard, decisionButton, expectNoAxeViolations, login, openReview, recruiter } from "./helpers";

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

// Issue #172 (deel Joran): WCAG 2.2 AA op scherm 4 (zoekopdracht), 5 (beoordelen), 6 (kandidaat) en 7 (export).
// Ook na een besluit: dan verschijnen het mailvoorstel, een melding op de plek van de kaart of het blok "afgewezen".
test.describe("Toegankelijkheid kandidaatschermen", () => {
  test("een klare zoekopdracht", async ({ page }) => {
    await login(page);
    await page.getByRole("link", { name: "Inspecteur voedselveiligheid" }).click();
    await expect(page.getByRole("link", { name: "Kandidaten beoordelen" })).toBeVisible();
    await expect(page).toHaveTitle("Zoekopdracht · Slimme Sourcing");
    await expectNoAxeViolations(page);
  });

  test("de lijst met kandidaten, ook na goedkeuren en afwijzen", async ({ page }) => {
    await openReview(page);
    await expect(page).toHaveTitle("Kandidaten beoordelen · Slimme Sourcing");
    await expectNoAxeViolations(page);

    // Goedkeuren: het mailvoorstel klapt open.
    const strongCard = candidateCard(page, "Lotte Voorbeeld");
    await decisionButton(page, "Goedkeuren", "Lotte Voorbeeld").click();
    await expect(strongCard.getByLabel("Mailvoorstel")).toBeVisible();
    await expectNoAxeViolations(page);

    // Afwijzen: op de plek van de kaart staat een melding.
    await decisionButton(page, "Afwijzen", "Bram Bedenksel").click();
    await expect(page.getByText("Bram Bedenksel is afgewezen en verwijderd.")).toBeVisible();
    await expectNoAxeViolations(page);
  });

  test("het filter Te beoordelen", async ({ page }) => {
    await openReview(page);
    await page.getByRole("radio", { name: /^Te beoordelen/ }).check();
    await expect(page.getByRole("radio", { name: /^Te beoordelen/ })).toBeChecked();
    await expectNoAxeViolations(page);
  });

  test("de details van een kandidaat, ook na afwijzen", async ({ page }) => {
    await openReview(page);
    await page.getByRole("link", { name: "Bekijk het hele profiel van Lotte Voorbeeld" }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Lotte Voorbeeld" })).toBeVisible();
    // Bij het wisselen van pagina zet Next de titel net na de inhoud; zonder te wachten meldt axe soms "geen titel".
    await expect(page).toHaveTitle("Kandidaat · Slimme Sourcing");
    await expectNoAxeViolations(page);

    await decisionButton(page, "Afwijzen", "Lotte Voorbeeld").click();
    await expect(page.getByText("Lotte Voorbeeld is afgewezen en verwijderd.")).toBeVisible();
    await expectNoAxeViolations(page);
  });

  test("de details van een kandidaat zonder AI-velden", async ({ page }) => {
    await openReview(page);
    await page.getByRole("link", { name: "Bekijk het hele profiel van Noor Neppers" }).click();
    await expect(page.getByText("Nog niet beoordeeld door AI.")).toBeVisible();
    await expect(page).toHaveTitle("Kandidaat · Slimme Sourcing");
    await expectNoAxeViolations(page);
  });

  test("export met goedgekeurde kandidaten, voor en na de download", async ({ page }) => {
    await openReview(page);
    await decisionButton(page, "Goedkeuren", "Lotte Voorbeeld").click();
    await page.getByRole("link", { name: "Naar export (1)" }).click();
    await expect(page.getByRole("heading", { level: 2, name: "Deze kandidaten komen in het bestand" })).toBeVisible();
    await expect(page).toHaveTitle("Exporteren naar Word · Slimme Sourcing");
    await expectNoAxeViolations(page);

    await page.getByRole("button", { name: "Word-bestand downloaden" }).click();
    await expect(page.getByText(/Het Word-bestand met 1 kandidaat is gedownload/)).toBeVisible();
    await expectNoAxeViolations(page);
  });

  test("beoordelen is helemaal met het toetsenbord te doen", async ({ page, isMobile }) => {
    test.skip(isMobile, "Een telefoon heeft geen Tab-toets.");
    await openReview(page);

    // Goedkeuren met Enter: de focus gaat naar "Goedgekeurd", zodat een schermlezer hoort dat het gelukt is.
    await decisionButton(page, "Goedkeuren", "Lotte Voorbeeld").focus();
    await page.keyboard.press("Enter");
    await expect(candidateCard(page, "Lotte Voorbeeld").locator(".decision-buttons__status")).toBeFocused();

    // De volgende Tab blijft bij dezelfde kandidaat: de knop om het besluit terug te draaien. Tijdens het opslaan
    // staat die knop even uit; wacht daarop, anders slaat Tab hem over.
    await expect(decisionButton(page, "Toch afwijzen", "Lotte Voorbeeld")).toBeEnabled();
    await page.keyboard.press("Tab");
    await expect(decisionButton(page, "Toch afwijzen", "Lotte Voorbeeld")).toBeFocused();

    // Afwijzen met Enter: de kaart verdwijnt en de focus staat op de melding op die plek.
    await decisionButton(page, "Afwijzen", "Bram Bedenksel").focus();
    await page.keyboard.press("Enter");
    await expect(page.getByText("Bram Bedenksel is afgewezen en verwijderd.")).toBeFocused();

    // Het filter met de pijltjes (radiogroep).
    await page.getByRole("radio", { name: /^Alle/ }).focus();
    await page.keyboard.press("ArrowDown");
    await expect(page.getByRole("radio", { name: /^Te beoordelen/ })).toBeChecked();
  });

  test("exporteren is helemaal met het toetsenbord te doen", async ({ page, isMobile }) => {
    test.skip(isMobile, "Een telefoon heeft geen Tab-toets.");
    await openReview(page);
    await decisionButton(page, "Goedkeuren", "Lotte Voorbeeld").click();
    await page.getByRole("link", { name: "Naar export (1)" }).focus();
    await page.keyboard.press("Enter");

    const names = page.getByRole("checkbox", { name: "Namen en links naar profielen meenemen" });
    await names.focus();
    await page.keyboard.press("Space");
    await expect(names).toBeChecked();
    await page.keyboard.press("Tab");
    await expect(page.getByRole("button", { name: "Word-bestand downloaden" })).toBeFocused();

    const download = page.waitForEvent("download");
    await page.keyboard.press("Enter");
    expect((await download).suggestedFilename()).toMatch(/\.docx$/);
  });
});
