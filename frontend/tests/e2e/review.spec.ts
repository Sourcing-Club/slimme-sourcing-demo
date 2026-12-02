import { expect, test } from "@playwright/test";
import { candidateCard, decisionButton, expectNoHorizontalScroll, login, openReview } from "./helpers";

// Scherm 5 (featurekaart scherm-5-beoordelen, issue #171 deel Joran). De kernflow in Chrome, Edge en op 320 px:
// de lijst, goedkeuren en afwijzen en het filter. De nep-backend verwijdert een afgewezen
// kandidaat direct, net als de echte backend (AOE §5.3).
test.describe("Kandidaten beoordelen", () => {
  test("komt vanaf de zoekopdracht bij de lijst, de hoogste matchscore bovenaan", async ({ page }) => {
    await openReview(page);

    await expect(page.getByRole("heading", { level: 1, name: "Kandidaten beoordelen" })).toBeVisible();
    await expect(page.getByRole("article")).toHaveCount(9);
    await expect(page.getByRole("article").first().getByRole("heading", { level: 2 })).toHaveText("Lotte Voorbeeld");
    // Mens beslist: geen knop om iedereen tegelijk goed te keuren.
    await expect(page.getByRole("button", { name: /alle/i })).toHaveCount(0);
    await expectNoHorizontalScroll(page);
  });

  test("goedkeuren opent het mailvoorstel en telt mee in het filter", async ({ page }) => {
    await openReview(page);
    const card = candidateCard(page, "Lotte Voorbeeld");

    await decisionButton(page, "Goedkeuren", "Lotte Voorbeeld").click();

    await expect(card.getByText("Goedgekeurd", { exact: false }).first()).toBeVisible();
    await expect(card.getByLabel("Mailvoorstel")).toHaveValue(/Beste kandidaat/);
    // De app verstuurt nooit zelf een mail: er is geen verzendknop.
    await expect(card.getByRole("button", { name: /versturen|verzenden/i })).toHaveCount(0);
    await expect(page.getByRole("radio", { name: "Goedgekeurd (1)" })).toBeVisible();

    await page.getByRole("radio", { name: "Goedgekeurd (1)" }).check();
    await expect(page.getByRole("article")).toHaveCount(1);
    await expectNoHorizontalScroll(page);
  });

  test("afwijzen haalt de kandidaat uit de lijst, ook na verversen", async ({ page }) => {
    await openReview(page);

    await decisionButton(page, "Afwijzen", "Bram Bedenksel").click();

    await expect(page.getByText("Bram Bedenksel is afgewezen en verwijderd.")).toBeVisible();
    await expect(candidateCard(page, "Bram Bedenksel")).toHaveCount(0);
    await expect(page.getByRole("radio", { name: "Alle (8)" })).toBeVisible();

    // Opnieuw ophalen via de kruimel en terug: de nep-backend heeft de kandidaat echt verwijderd.
    await page.getByRole("navigation", { name: "Kruimelpad" }).getByRole("link", { name: "Inspecteur voedselveiligheid" }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Status en resultaten" })).toBeVisible();
    await page.getByRole("main").getByRole("link", { name: "Kandidaten beoordelen", exact: true }).last().click();
    await expect(page.getByRole("article")).toHaveCount(8);
    await expect(candidateCard(page, "Bram Bedenksel")).toHaveCount(0);
  });

  test("een aangepast mailvoorstel wordt opgeslagen", async ({ page }) => {
    await openReview(page);
    const card = candidateCard(page, "Lotte Voorbeeld");
    await decisionButton(page, "Goedkeuren", "Lotte Voorbeeld").click();

    await card.getByLabel("Mailvoorstel").fill("Beste kandidaat, ik vond uw openbare ORCID-profiel. Groet, Team Werving (fictief)");
    await card.getByRole("button", { name: "Wijziging opslaan" }).click();

    await expect(card.getByText("De wijziging is opgeslagen.")).toBeVisible();
    await expect(card.getByRole("button", { name: "Wijziging opslaan" })).toBeDisabled();
  });

  // De Word-export is eruit (26-11-2026): ook na goedkeuren geen knop ernaartoe, en de oude route bestaat niet meer.
  test("na goedkeuren is er geen weg naar een Word-export", async ({ page, request }) => {
    await openReview(page);
    await decisionButton(page, "Goedkeuren", "Pieter Proefpersoon").click();
    await expect(page.getByText("8 te beoordelen · 1 goedgekeurd")).toBeVisible();
    await expect(page.getByRole("link", { name: /export/i })).toHaveCount(0);

    expect((await request.get("/searches/zoek-001/export")).status()).toBe(404);
  });

});

// Scherm 6 (featurekaart scherm-6-kandidaat).
test.describe("Kandidaatdetails", () => {
  test("toont het hele profiel met AI-labels, bronnen en het besluit", async ({ page }) => {
    await openReview(page);
    await page.getByRole("link", { name: "Alle details van Lotte Voorbeeld" }).click();

    await expect(page).toHaveURL(/\/searches\/zoek-001\/candidates\/kand-sterk$/);
    await expect(page.getByRole("heading", { level: 1, name: "Lotte Voorbeeld" })).toBeVisible();
    await expect(page.getByRole("heading", { level: 2, name: "Waarom voorgesteld" })).toBeVisible();
    await expect(page.getByText("Gemaakt door AI").first()).toBeVisible();
    // Bronnen openen in een nieuw venster, alleen via https.
    const source = page.getByRole("link", { name: /^ORCID\W/ }).first();
    await expect(source).toHaveAttribute("href", /^https:\/\//);
    await expect(source).toHaveAttribute("target", "_blank");
    await expectNoHorizontalScroll(page);
  });

  test("na afwijzen is het profiel weg en kun je door naar de volgende", async ({ page }) => {
    await openReview(page);
    await page.getByRole("link", { name: "Alle details van Lotte Voorbeeld" }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Lotte Voorbeeld" })).toBeVisible();

    await decisionButton(page, "Afwijzen", "Lotte Voorbeeld").click();

    await expect(page.getByText("Lotte Voorbeeld is afgewezen en verwijderd.")).toBeVisible();
    await expect(page.getByRole("heading", { level: 2, name: "Waarom voorgesteld" })).toHaveCount(0);
    // Volgende in de volgorde van de lijst (matchscore): Jan Jansen-Fictief (77).
    await page.getByRole("link", { name: "Volgende kandidaat: Jan Jansen-Fictief" }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Jan Jansen-Fictief" })).toBeVisible();
  });

  test("een kandidaat zonder AI-velden toont de gegevens van de bron", async ({ page }) => {
    await openReview(page);
    await page.getByRole("link", { name: "Alle details van Noor Neppers" }).click();

    await expect(page.getByRole("heading", { level: 2, name: "Gegevens" })).toBeVisible();
    // Ook de lijst (scherm 5) toont deze tekst; Next.js houdt die pagina verborgen in de DOM. Alleen de zichtbare telt.
    await expect(page.getByText("Werkt bij een (fictieve) zuivelfabriek aan kwaliteitscontroles.").filter({ visible: true })).toBeVisible();
    await expect(page.getByRole("heading", { level: 2, name: "Waarom voorgesteld" })).toHaveCount(0);
  });
});

test.describe("Kandidaatschermen zonder inloggen", () => {
  test("stuurt je naar het inlogscherm", async ({ page }) => {
    await page.goto("/searches/zoek-001/review");
    await expect(page).toHaveURL(/\/login/);
    await login(page);
  });
});
