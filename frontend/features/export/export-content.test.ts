import { describe, expect, it } from "vitest";
import type { ExportCandidate, ExportData } from "@/api/types";
import { testCandidates, XSS_PAYLOAD } from "@/mocks/data";
import {
  AI_MARK,
  buildExportContent,
  cleanText,
  contentToPlainText,
  NAME_PLACEHOLDER,
  redactName,
  selectApproved,
} from "./export-content";

function exportCandidate(id: string, decision: ExportCandidate["decision"] = "approved"): ExportCandidate {
  const candidate = testCandidates.find((c) => c.id === id);
  if (!candidate) throw new Error(`testkandidaat ${id} bestaat niet`);
  const { name, headline, country, score, explanation, requirements, sources } = candidate;
  return { id, name, headline, country, score, explanation, requirements, sources, decision };
}

function exportData(candidates: ExportCandidate[]): ExportData {
  return { searchId: "zoek-001", vacancyTitle: "Inspecteur voedselveiligheid", generatedAt: "2026-11-10T09:30:00Z", candidates };
}

const named = { anonymized: false };
const anonymous = { anonymized: true };

describe("selectApproved", () => {
  it("laat alleen goedgekeurde kandidaten door en telt de rest", () => {
    const result = selectApproved([
      exportCandidate("kand-sterk", "approved"),
      exportCandidate("kand-twijfel", "open"),
      exportCandidate("kand-injectie", "rejected"),
    ]);
    expect(result.approved.map((c) => c.id)).toEqual(["kand-sterk"]);
    expect(result.skippedCount).toBe(2);
  });
});

describe("buildExportContent", () => {
  it("zet geen kandidaat zonder goedkeuring in het bestand, ook niet als de backend die toch stuurt", () => {
    const content = buildExportContent(
      exportData([exportCandidate("kand-sterk"), exportCandidate("kand-twijfel", "open"), exportCandidate("kand-injectie", "rejected")]),
      named,
    );
    const text = contentToPlainText(content);

    expect(content.candidateCount).toBe(1);
    expect(content.skippedCount).toBe(2);
    expect(text).toContain("Lotte Voorbeeld");
    expect(text).not.toContain("Pieter Proefpersoon");
    expect(text).not.toContain("Bram Bedenksel");
    expect(text).toContain("Aantal kandidaten: 1.");
  });

  it("geeft een lege export als er niets is goedgekeurd", () => {
    const content = buildExportContent(exportData([exportCandidate("kand-twijfel", "open")]), named);
    expect(content.candidateCount).toBe(0);
    expect(content.blocks.some((block) => block.kind === "heading")).toBe(false);
  });

  it("zet met namen de naam, de functie, de eisen en de https-bronnen in het bestand", () => {
    const text = contentToPlainText(buildExportContent(exportData([exportCandidate("kand-sterk")]), named));

    expect(text).toContain("Kandidaat 1: Lotte Voorbeeld");
    expect(text).toContain("Levensmiddelentechnoloog, voedselveiligheid · België");
    expect(text).toContain("Minstens 3 jaar ervaring met inspecties: Voldaan");
    expect(text).toContain("ORCID-profiel: https://orcid.example/0000-0000-0000-0001");
    expect(text).toContain("Besluit van de recruiter: goedgekeurd");
  });

  it("laat geanonimiseerd de naam (voor- en achternaam) en alle links weg", () => {
    const candidate = { ...exportCandidate("kand-sterk"), explanation: "Lotte Voorbeeld voldoet. Mevrouw Voorbeeld spreekt Nederlands." };
    const text = contentToPlainText(buildExportContent(exportData([candidate]), anonymous));

    expect(text).not.toContain("Voorbeeld");
    expect(text).not.toContain("Lotte");
    expect(text).not.toMatch(/https?:\/\//);
    expect(text).not.toContain("orcid.example");
    expect(text).toContain(`${NAME_PLACEHOLDER} voldoet. Mevrouw ${NAME_PLACEHOLDER} spreekt Nederlands.`);
    expect(text).toContain("Kandidaat 1");
    expect(text).toContain("Dit bestand is geanonimiseerd");
    // De inhoud waar het om gaat staat er nog wel.
    expect(text).toContain("Minstens 3 jaar ervaring met inspecties: Voldaan");
  });

  it("nummert kandidaten in de volgorde van de backend", () => {
    const content = buildExportContent(exportData([exportCandidate("kand-sterk"), exportCandidate("kand-naam-nl")]), anonymous);
    const headings = content.blocks.filter((block) => block.kind === "heading").map((block) => block.text);
    expect(headings).toEqual(["Kandidaat 1", "Kandidaat 2"]);
  });

  it("markeert alle AI-tekst (score, uitleg, uitleg per eis) als AI en de rest niet", () => {
    const content = buildExportContent(exportData([exportCandidate("kand-sterk")]), named);
    const aiTexts = content.blocks.filter((block) => block.kind === "ai").map((block) => block.text);

    expect(aiTexts).toEqual([
      "Matchscore: 91 van 100",
      "Voldoet aan alle harde eisen: passend diploma, 6 jaar ervaring met inspecties en Nederlands als werktaal.",
      "Het diploma staat op het profiel.",
      "6 jaar ervaring volgens het profiel.",
      "Nederlands wordt als werktaal genoemd.",
    ]);
    expect(contentToPlainText(content)).toContain(`${AI_MARK} Matchscore: 91 van 100`);
    expect(content.blocks.find((block) => block.text.includes("Besluit van de recruiter"))?.kind).toBe("text");
  });

  it("laat HTML en code uit een bron letterlijk staan als tekst", () => {
    const text = contentToPlainText(buildExportContent(exportData([exportCandidate("kand-xss")]), named));
    expect(text).toContain(`Voldoet aan de meeste eisen. ${XSS_PAYLOAD}`);
  });

  it("zet een onveilige link (javascript: of http:) niet in het bestand", () => {
    const text = contentToPlainText(buildExportContent(exportData([exportCandidate("kand-links")]), named));

    expect(text).not.toContain("javascript:");
    expect(text).not.toContain("http://");
    expect(text).toContain("GitHub-profiel: bron niet te openen");
    expect(text).toContain("ORCID-profiel: bron niet te openen");
  });

  it("werkt met een kandidaat zonder AI-velden en zonder naam, zonder AI-markering", () => {
    const withoutName = { ...exportCandidate("kand-zonder-ai"), name: "" };
    const content = buildExportContent(exportData([withoutName]), named);
    const text = contentToPlainText(content);

    expect(content.blocks.some((block) => block.kind === "ai")).toBe(false);
    expect(text).toContain("Matchscore: nog niet bekend");
    expect(content.blocks.filter((block) => block.kind === "heading").map((block) => block.text)).toEqual(["Kandidaat 1"]);
    expect(text).not.toContain("Eisen uit de vacature");
  });

  it("zet datum en vacature in de kop en geeft bij een kapotte datum 'onbekend'", () => {
    const text = contentToPlainText(buildExportContent(exportData([exportCandidate("kand-sterk")]), named));
    expect(text).toContain("Goedgekeurde kandidaten: Inspecteur voedselveiligheid");
    expect(text).toContain("Gemaakt op 10 november 2026 om 10:30"); // 09:30 UTC is 10:30 in Nederland

    const broken = buildExportContent({ ...exportData([]), generatedAt: "geen datum" }, named);
    expect(contentToPlainText(broken)).toContain("Gemaakt op onbekend");
  });
});

describe("cleanText", () => {
  it("haalt stuurtekens weg waar een Word-bestand op stukgaat", () => {
    expect(cleanText("a\u0000b\u0008c\u001Fd\u007Fe\uFFFEf")).toBe("abcdef");
  });

  it("maakt van regeleinden en tabs één spatie", () => {
    expect(cleanText("regel 1\r\n\r\nregel 2\tkolom")).toBe("regel 1 regel 2 kolom");
  });

  it("haalt een halve emoji weg en laat een hele emoji en accenten staan", () => {
    expect(cleanText("half \uD83D einde")).toBe("half einde");
    expect(cleanText("heel 😀 café")).toBe("heel 😀 café");
  });

  it("laat HTML-tekens staan en geeft een lege tekst bij null", () => {
    expect(cleanText("<b>vet</b> & meer")).toBe("<b>vet</b> & meer");
    expect(cleanText(null)).toBe("");
    expect(cleanText(undefined)).toBe("");
  });
});

describe("redactName", () => {
  it("vervangt de hele naam en losse delen, ook met andere hoofdletters", () => {
    expect(redactName("Jan Jansen-Fictief werkt hier. JANSEN is inspecteur.", "Jan Jansen-Fictief")).toBe(
      `${NAME_PLACEHOLDER} werkt hier. ${NAME_PLACEHOLDER} is inspecteur.`,
    );
  });

  it("vervangt geen deel van een ander woord", () => {
    expect(redactName("Het voorbeeldige werk van Lotte.", "Lotte Voorbeeld")).toBe(`Het voorbeeldige werk van ${NAME_PLACEHOLDER}.`);
  });

  it("slaat heel korte naamdelen over (zoals 'de') en gaat goed om met tekens die in een regex iets betekenen", () => {
    expect(redactName("De kandidaat de Vries (a+b) solliciteert.", "A. de Vries (a+b)")).toBe(
      `De kandidaat de ${NAME_PLACEHOLDER} ${NAME_PLACEHOLDER} solliciteert.`,
    );
  });

  it("verandert niets als er geen naam is", () => {
    expect(redactName("Tekst zonder naam.", "")).toBe("Tekst zonder naam.");
  });
});
