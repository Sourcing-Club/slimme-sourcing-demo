import { Packer } from "docx";
import { strFromU8, unzipSync } from "fflate";
import { describe, expect, it } from "vitest";
import { buildWordDocument } from "./build-word-document";
import { AI_MARK, type ExportContent } from "./export-content";

const PAYLOAD = `<script>alert("xss")</script> & <w:t>nep</w:t> ]]> 'aanhaling'`;

const content: ExportContent = {
  candidateCount: 1,
  skippedCount: 0,
  blocks: [
    { kind: "title", text: "Goedgekeurde kandidaten: Inspecteur" },
    { kind: "heading", text: "Kandidaat 1: Lotte Voorbeeld" },
    { kind: "subheading", text: "Waarom voorgesteld" },
    { kind: "ai", text: "Voldoet aan de eisen." },
    { kind: "text", text: PAYLOAD },
    { kind: "text", text: "Café ß 日本語 😀" },
  ],
};

/** Pakt het .docx-bestand uit (het is een zip) en geeft de XML-bestanden als tekst. */
async function unpack(input: ExportContent): Promise<Record<string, string>> {
  const buffer = await Packer.toBuffer(buildWordDocument(input));
  const files = unzipSync(new Uint8Array(buffer));
  return Object.fromEntries(Object.entries(files).map(([name, bytes]) => [name, strFromU8(bytes)]));
}

/** De tekst van het document, zoals Word hem toont: alle <w:t>-stukjes per alinea achter elkaar. */
function paragraphs(documentXml: string): string[] {
  const xml = new DOMParser().parseFromString(documentXml, "application/xml");
  expect(xml.querySelector("parsererror")).toBeNull(); // geldig XML, anders opent Word het bestand niet
  return [...xml.getElementsByTagName("w:p")].map((p) =>
    [...p.getElementsByTagName("w:t")].map((t) => t.textContent).join(""),
  );
}

describe("buildWordDocument", () => {
  it("maakt een geldig Word-bestand met alle tekst in de goede volgorde", async () => {
    const files = await unpack(content);

    expect(Object.keys(files)).toContain("word/document.xml");
    expect(Object.keys(files)).toContain("[Content_Types].xml");
    expect(paragraphs(files["word/document.xml"])).toEqual([
      "Goedgekeurde kandidaten: Inspecteur",
      "Kandidaat 1: Lotte Voorbeeld",
      "Waarom voorgesteld",
      `${AI_MARK} Voldoet aan de eisen.`,
      PAYLOAD,
      "Café ß 日本語 😀",
    ]);
  });

  it("zet HTML en code als tekst in het bestand, niet als opmaak", async () => {
    const xml = (await unpack(content))["word/document.xml"];

    expect(xml).toContain("&lt;script&gt;");
    expect(xml).not.toContain("<script>");
    // De nep-opmaak uit de tekst is geen echte Word-opmaak geworden: er is precies één run met de tekst "nep".
    expect(xml).not.toContain("<w:t>nep</w:t>");
  });

  it("zet de AI-markering vóór AI-tekst en niet voor gewone tekst", async () => {
    const lines = paragraphs((await unpack(content))["word/document.xml"]);

    expect(lines.filter((line) => line.startsWith(AI_MARK))).toEqual([`${AI_MARK} Voldoet aan de eisen.`]);
  });

  it("gebruikt koppen van Word, zodat het bestand met een schermlezer te lezen is", async () => {
    const xml = (await unpack(content))["word/document.xml"];

    expect(xml).toContain('w:val="Title"');
    expect(xml).toContain('w:val="Heading1"');
    expect(xml).toContain('w:val="Heading2"');
  });

  it("zet geen naam van een kandidaat in de eigenschappen van het bestand", async () => {
    const files = await unpack(content);
    const properties = Object.entries(files)
      .filter(([name]) => name.startsWith("docProps/"))
      .map(([, xml]) => xml)
      .join("");

    expect(properties).toContain("Slimme Sourcing");
    expect(properties).not.toContain("Lotte");
    expect(properties).not.toContain("Voorbeeld");
  });

  it("maakt ook van een lege export een geldig bestand", async () => {
    const files = await unpack({ candidateCount: 0, skippedCount: 0, blocks: [] });
    expect(paragraphs(files["word/document.xml"]).filter(Boolean)).toEqual([]);
  });
});
