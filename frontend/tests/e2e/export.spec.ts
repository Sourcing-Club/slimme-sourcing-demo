import { expect, test, type Page } from "@playwright/test";
import { strFromU8, unzipSync } from "fflate";
import { readFile } from "node:fs/promises";
import { decisionButton, expectNoHorizontalScroll, openReview } from "./helpers";

// Scherm 7 (featurekaart scherm-7-export, issue #171 deel Joran). Het Word-bestand wordt in de browser gemaakt;
// hier downloaden we het echt en kijken we in de tekst van het document (word/document.xml).

async function downloadDocumentText(page: Page): Promise<{ fileName: string; text: string }> {
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: "Word-bestand downloaden" }).click();
  const download = await downloadPromise;
  const files = unzipSync(new Uint8Array(await readFile(await download.path())));
  return { fileName: download.suggestedFilename(), text: strFromU8(files["word/document.xml"]) };
}

async function approveAndOpenExport(page: Page, names: string[]) {
  await openReview(page);
  for (const name of names) await decisionButton(page, "Goedkeuren", name).click();
  await page.getByRole("link", { name: `Naar export (${names.length})` }).click();
  await expect(page.getByRole("heading", { level: 2, name: "Deze kandidaten komen in het bestand" })).toBeVisible();
}

test.describe("Exporteren naar Word", () => {
  test("toont wie er in het bestand komt en waarschuwt voor wie nog open staat", async ({ page }) => {
    await approveAndOpenExport(page, ["Lotte Voorbeeld", "Pieter Proefpersoon"]);

    const list = page.getByRole("list").filter({ hasText: "Lotte Voorbeeld" });
    await expect(list.getByRole("listitem")).toHaveCount(2);
    await expect(page.getByText("Nog 7 kandidaten te beoordelen. Die komen niet in het bestand.")).toBeVisible();
    await expect(page.getByRole("checkbox", { name: "Namen en links naar profielen meenemen" })).not.toBeChecked();
    await expectNoHorizontalScroll(page);
  });

  test("downloadt standaard een geanonimiseerd bestand met alleen de goedgekeurde kandidaten", async ({ page }) => {
    await approveAndOpenExport(page, ["Lotte Voorbeeld"]);

    const { fileName, text } = await downloadDocumentText(page);

    expect(fileName).toMatch(/\.docx$/);
    expect(text).toContain("Dit bestand is geanonimiseerd");
    expect(text).toContain("Kandidaat 1");
    expect(text).toContain("[Gemaakt door AI]");
    expect(text).not.toContain("Lotte Voorbeeld");
    expect(text).not.toContain("orcid.example");
    // Niet goedgekeurd = niet in het bestand.
    expect(text).not.toContain("Pieter Proefpersoon");
    await expect(page.getByText("Het Word-bestand met 1 kandidaat is gedownload.", { exact: false })).toBeVisible();
    await expect(page.getByRole("link", { name: "Terug naar mijn zoekopdrachten" })).toBeVisible();
  });

  test("neemt namen en links alleen mee als je dat aanzet", async ({ page }) => {
    await approveAndOpenExport(page, ["Lotte Voorbeeld"]);
    await page.getByRole("checkbox", { name: "Namen en links naar profielen meenemen" }).check();

    const { text } = await downloadDocumentText(page);

    expect(text).toContain("Lotte Voorbeeld");
    expect(text).toContain("https://orcid.example/0000-0000-0000-0001");
    expect(text).not.toContain("Dit bestand is geanonimiseerd");
  });

  test("HTML uit de bron staat als gewone tekst in het bestand", async ({ page }) => {
    await approveAndOpenExport(page, ["Sanne Testgeval"]);
    await page.getByRole("checkbox", { name: "Namen en links naar profielen meenemen" }).check();

    const { text } = await downloadDocumentText(page);

    // In document.xml is de payload ge-escaped (&lt;img …): Word toont het als tekens, niet als opmaak.
    expect(text).toContain("&lt;img src=x onerror=");
    expect(text).not.toContain("<img");
    expect(text).not.toContain("<script");
  });

  test("een afgewezen kandidaat staat niet meer in de export", async ({ page }) => {
    await openReview(page);
    await decisionButton(page, "Goedkeuren", "Lotte Voorbeeld").click();
    await decisionButton(page, "Goedkeuren", "Pieter Proefpersoon").click();
    await decisionButton(page, "Toch afwijzen", "Lotte Voorbeeld").click();
    await expect(page.getByText("Lotte Voorbeeld is afgewezen en verwijderd.")).toBeVisible();
    await page.getByRole("link", { name: "Naar export (1)" }).click();

    const list = page.getByRole("list").filter({ hasText: "Pieter Proefpersoon" });
    await expect(list.getByRole("listitem")).toHaveCount(1);
    await expect(list).not.toContainText("Lotte Voorbeeld");
  });
});
