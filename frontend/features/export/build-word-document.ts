import { Document, HeadingLevel, Packer, Paragraph, TextRun } from "docx";
import { AI_MARK, type ExportBlock, type ExportContent } from "./export-content";

// Zet de inhoud (export-content.ts) om naar een Word-bestand, in de browser (teambesluit 27-10-2026).
// Bibliotheek: `docx` (MIT, geen externe dienst, werkt in de browser). Zie het besluit in het AI-log (#163).
// Alle tekst gaat als platte tekst-run het bestand in. Er is hier bewust geen functie die HTML omzet naar Word:
// dan zou HTML uit een bron alsnog in het bestand komen.

function toParagraph(block: ExportBlock): Paragraph {
  switch (block.kind) {
    case "title":
      return new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun(block.text)] });
    case "heading":
      return new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(block.text)] });
    case "subheading":
      return new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(block.text)] });
    case "ai":
      return new Paragraph({ children: [new TextRun({ text: `${AI_MARK} `, bold: true }), new TextRun(block.text)] });
    case "text":
      return new Paragraph({ children: [new TextRun(block.text)] });
  }
}

export function buildWordDocument(content: ExportContent): Document {
  return new Document({
    // Geen naam van de recruiter of van kandidaten in de eigenschappen van het bestand.
    creator: "Slimme Sourcing",
    title: "Goedgekeurde kandidaten",
    description: "Export van goedgekeurde kandidaten",
    sections: [{ children: content.blocks.map(toParagraph) }],
  });
}

/** Het Word-bestand als Blob, klaar om te downloaden. Er gaat niets naar de server. */
export function buildWordBlob(content: ExportContent): Promise<Blob> {
  return Packer.toBlob(buildWordDocument(content));
}
