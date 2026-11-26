import { expect, test, type Page } from "@playwright/test";
import { XSS_PAYLOAD } from "@/mocks/data";
import { admin, candidateCard, decisionButton, login, openReview } from "./helpers";

// Issue #172: de beveiligingsheaders uit next.config.ts (tweede verdediging tegen XSS en clickjacking).

/** Verzamelt elke keer dat de Content-Security-Policy iets blokkeert. Zo zie je of de CSP de app zelf breekt. */
async function collectCspViolations(page: Page) {
  const violations: string[] = [];
  await page.exposeFunction("reportCspViolation", (text: string) => violations.push(text));
  await page.addInitScript(() => {
    document.addEventListener("securitypolicyviolation", (event) => {
      (window as unknown as { reportCspViolation: (text: string) => void }).reportCspViolation(
        `${event.violatedDirective} ${event.blockedURI}`,
      );
    });
  });
  return violations;
}

test.describe("Beveiligingsheaders", () => {
  for (const path of ["/login", "/searches/new", "/searches/zoek-001/review", "/searches/zoek-001/candidates/kand-sterk", "/searches/zoek-001/export"]) {
    test(`${path} stuurt de CSP mee en zegt niet welk framework we gebruiken`, async ({ request }) => {
      const response = await request.get(path);
      const headers = response.headers();

      expect(headers["content-security-policy"]).toContain("script-src 'self'");
      expect(headers["content-security-policy"]).toContain("frame-ancestors 'none'");
      expect(headers["x-content-type-options"]).toBe("nosniff");
      expect(headers["strict-transport-security"]).toContain("max-age=");
      expect(headers["x-powered-by"]).toBeUndefined();
    });
  }

  test("de CSP blokkeert niets van de app zelf", async ({ page }) => {
    const violations = await collectCspViolations(page);

    await login(page);
    await page.getByRole("link", { name: "Nieuwe zoekopdracht" }).click();
    await expect(page.getByRole("checkbox").first()).toBeVisible();
    await page.getByRole("button", { name: "Uitloggen" }).click();
    await login(page, admin);
    await page.getByRole("link", { name: "Beheer" }).click();
    await expect(page.getByRole("heading", { level: 2, name: "Laatste fouten" })).toBeVisible();

    expect(violations).toEqual([]);
  });

  test("de CSP blokkeert een script van een ander domein (bijv. na XSS)", async ({ page }) => {
    await page.goto("/login");

    const blocked = await page.evaluate(
      () =>
        new Promise<string>((resolve) => {
          document.addEventListener("securitypolicyviolation", (event) => resolve(event.violatedDirective));
          const script = document.createElement("script");
          script.src = "https://aanvaller.example/steel-sessie.js";
          document.head.append(script);
        }),
    );

    expect(blocked).toMatch(/^script-src/);
  });
});

// Issue #172 (deel Joran): XSS op scherm 5, 6 en 7 in een echte browser. De nep-backend stuurt een kandidaat met
// <img onerror> en <script> in naam-achtige velden, de uitleg van de AI en de profieltekst (mocks/data.ts, kand-xss),
// en een kandidaat met een javascript:-link (kand-links). Unit-tests controleren dit in jsdom; hier telt of de browser
// echt niets uitvoert.
test.describe("XSS op de kandidaatschermen", () => {
  /** Faalt de test als er een alert/confirm opent: dan is er code van de bron uitgevoerd. */
  function failOnDialog(page: Page) {
    const dialogs: string[] = [];
    page.on("dialog", async (dialog) => {
      dialogs.push(dialog.message());
      await dialog.dismiss();
    });
    return dialogs;
  }

  /** Geen <img> of <script> uit de payload in de pagina: alleen als tekst. */
  async function expectNoInjectedElements(page: Page) {
    await expect(page.locator('img[src="x"]')).toHaveCount(0);
    await expect(page.locator("main script")).toHaveCount(0);
  }

  test("scherm 5 toont HTML uit de bron als tekst en voert niets uit", async ({ page }) => {
    const dialogs = failOnDialog(page);
    await openReview(page);

    const card = candidateCard(page, "Sanne Testgeval");
    await expect(card.getByText(`Voldoet aan de meeste eisen. ${XSS_PAYLOAD}`)).toBeVisible();
    await expectNoInjectedElements(page);
    expect(dialogs).toEqual([]);
  });

  test("scherm 6 toont HTML uit de bron als tekst en voert niets uit", async ({ page }) => {
    const dialogs = failOnDialog(page);
    await openReview(page);
    await page.getByRole("link", { name: "Bekijk het hele profiel van Sanne Testgeval" }).click();

    await expect(page.getByRole("heading", { level: 1, name: "Sanne Testgeval" })).toBeVisible();
    await expect(page.getByText(`Over mij: ${XSS_PAYLOAD}`)).toBeVisible();
    // De samenvatting van de AI bevat <b>: die is niet vet gemaakt, maar staat er letterlijk.
    await expect(page.getByText(/<b>Ervaren<\/b> kwaliteitsmedewerker/)).toBeVisible();
    await expect(page.locator("main b")).toHaveCount(0);
    await expectNoInjectedElements(page);
    expect(dialogs).toEqual([]);
  });

  test("een javascript:-link of http-link van de bron is geen klikbare link", async ({ page }) => {
    await openReview(page);
    await page.getByRole("link", { name: "Bekijk het hele profiel van Eva Fictief" }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Eva Fictief" })).toBeVisible();

    await expect(page.locator('a[href^="javascript:"]')).toHaveCount(0);
    await expect(page.locator('main a[href^="http:"]')).toHaveCount(0);
    await expect(page.getByText("(bron niet te openen)").first()).toBeVisible();
  });

  test("het mailvoorstel staat in een tekstvak; HTML die je intypt blijft tekst", async ({ page }) => {
    const dialogs = failOnDialog(page);
    await openReview(page);
    const card = candidateCard(page, "Lotte Voorbeeld");
    await decisionButton(page, "Goedkeuren", "Lotte Voorbeeld").click();

    const mail = card.getByLabel("Mailvoorstel");
    await mail.fill(`Beste kandidaat, ${XSS_PAYLOAD}`);
    await card.getByRole("button", { name: "Wijziging opslaan" }).click();
    await expect(card.getByText("De wijziging is opgeslagen.")).toBeVisible();

    await expect(mail).toHaveValue(`Beste kandidaat, ${XSS_PAYLOAD}`);
    await expectNoInjectedElements(page);
    expect(dialogs).toEqual([]);
  });

  test("de CSP blokkeert niets van beoordelen, details en export", async ({ page }) => {
    const violations = await collectCspViolations(page);
    await openReview(page);
    await decisionButton(page, "Goedkeuren", "Lotte Voorbeeld").click();
    await page.getByRole("link", { name: "Bekijk het hele profiel van Lotte Voorbeeld" }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Lotte Voorbeeld" })).toBeVisible();
    await page.getByRole("link", { name: "Kandidaten beoordelen" }).first().click();
    await page.getByRole("link", { name: "Naar export (1)" }).click();

    // De Word-bibliotheek wordt pas bij de klik geladen (los script): ook dat mag de CSP niet tegenhouden.
    const download = page.waitForEvent("download");
    await page.getByRole("button", { name: "Word-bestand downloaden" }).click();
    await download;

    expect(violations).toEqual([]);
  });
});
