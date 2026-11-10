import type { ExportCandidate, ExportData, RequirementStatus } from "@/api/types";
import { toSafeHttpsUrl } from "@/lib/safe-url";

// De inhoud van het Word-bestand als gewone gegevens (koppen en regels platte tekst).
// Dit bestand weet niets van Word: zo is in een test precies te zien wat er wel en niet in de export komt.
// build-word-document.ts zet deze inhoud daarna om naar een .docx.

/** Markering bij tekst die van het taalmodel komt (AI-label, ook in het Word-bestand). */
export const AI_MARK = "[Gemaakt door AI]";
/** Wat er in een geanonimiseerde export op de plek van de naam komt. */
export const NAME_PLACEHOLDER = "[naam]";

export type ExportOptions = {
  /** Standaard aan: geen naam en geen links naar profielen in het bestand (featurekaart scherm 7). */
  anonymized: boolean;
};

export type ExportBlock =
  | { kind: "title"; text: string }
  | { kind: "heading"; text: string }
  | { kind: "subheading"; text: string }
  | { kind: "text"; text: string }
  /** Tekst van het taalmodel: krijgt in het document de AI-markering ervoor. */
  | { kind: "ai"; text: string };

export type ExportContent = {
  blocks: ExportBlock[];
  /** Hoeveel kandidaten er in het bestand staan. */
  candidateCount: number;
  /** Kandidaten die de backend stuurde maar die niet goedgekeurd zijn. Die staan NIET in het bestand. */
  skippedCount: number;
};

const STATUS_LABELS: Record<RequirementStatus, string> = {
  met: "Voldaan",
  partial: "Deels",
  unknown: "Onbekend",
  not_met: "Niet voldaan",
};

/**
 * Maakt van tekst uit een bron of van de AI veilige platte tekst voor het bestand:
 * - stuurtekens die in XML niet mogen (en waar Word het bestand op afkeurt) gaan eruit;
 * - regeleinden en tabs worden een spatie, zodat de tekst op één regel past.
 * HTML of code in de tekst blijft gewoon staan als tekens: het wordt nergens uitgevoerd.
 */
export function cleanText(value: string | null | undefined): string {
  return (value ?? "")
    .replace(/[\r\n\t]+/g, " ")
    .replace(/[\u0000-\u001F\u007F-\u009F\uFFFE\uFFFF]/g, "")
    // Een losse helft van een teken-paar (kapotte emoji) is ook ongeldig in XML.
    .replace(/[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?<![\uD800-\uDBFF])[\uDC00-\uDFFF]/g, "")
    .replace(/ {2,}/g, " ")
    .trim();
}

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

/**
 * Haalt de naam van de kandidaat uit een tekst (voor de geanonimiseerde export): de hele naam en elk los deel
 * van 3 letters of meer. De uitleg van de AI noemt de kandidaat soms bij naam.
 */
export function redactName(text: string, name: string): string {
  const parts = name
    .split(/[\s-]+/)
    .map((part) => part.trim())
    .filter((part) => part.length >= 3);
  const patterns = [name.trim(), ...parts].filter(Boolean).map(escapeRegExp);
  if (patterns.length === 0) return text;
  // Langste eerst, zodat de hele naam in één keer wordt vervangen.
  patterns.sort((a, b) => b.length - a.length);
  const boundary = "(?<![\\p{L}\\p{N}])";
  const boundaryEnd = "(?![\\p{L}\\p{N}])";
  return text.replace(new RegExp(`${boundary}(?:${patterns.join("|")})${boundaryEnd}`, "giu"), NAME_PLACEHOLDER);
}

function candidateBlocks(candidate: ExportCandidate, index: number, options: ExportOptions): ExportBlock[] {
  const name = cleanText(candidate.name);
  // Geanonimiseerd: ook de naam uit de teksten halen, en geen functie-omschrijving met de naam erin.
  const safe = (value: string | null | undefined) =>
    options.anonymized ? redactName(cleanText(value), name) : cleanText(value);

  const blocks: ExportBlock[] = [];
  blocks.push({
    kind: "heading",
    text: options.anonymized || name === "" ? `Kandidaat ${index + 1}` : `Kandidaat ${index + 1}: ${name}`,
  });

  const meta = [safe(candidate.headline), safe(candidate.country)].filter(Boolean).join(" · ");
  if (meta) blocks.push({ kind: "text", text: meta });

  blocks.push(
    candidate.score === null
      ? { kind: "text", text: "Matchscore: nog niet bekend" }
      : { kind: "ai", text: `Matchscore: ${Math.round(candidate.score)} van 100` },
  );
  // Zonder goedkeuring komt een kandidaat hier nooit (zie selectApproved). Dit zegt wie het besluit nam: de recruiter.
  blocks.push({ kind: "text", text: "Besluit van de recruiter: goedgekeurd" });

  if (candidate.explanation !== null && cleanText(candidate.explanation) !== "") {
    blocks.push({ kind: "subheading", text: "Waarom voorgesteld" });
    blocks.push({ kind: "ai", text: safe(candidate.explanation) });
  }

  if (candidate.requirements && candidate.requirements.length > 0) {
    blocks.push({ kind: "subheading", text: "Eisen uit de vacature" });
    for (const requirement of candidate.requirements) {
      const status = STATUS_LABELS[requirement.status] ?? STATUS_LABELS.unknown;
      blocks.push({ kind: "text", text: `${cleanText(requirement.label)}: ${status}` });
      const explanation = safe(requirement.explanation);
      if (explanation) blocks.push({ kind: "ai", text: explanation });
    }
  }

  blocks.push({ kind: "subheading", text: "Bronnen" });
  if (options.anonymized) {
    // Een link naar het profiel laat zien wie het is. Die hoort niet in een geanonimiseerd bestand.
    blocks.push({ kind: "text", text: "Weggelaten: dit bestand is geanonimiseerd. De bronnen staan in de applicatie." });
  } else if (candidate.sources.length === 0) {
    blocks.push({ kind: "text", text: "Geen bronnen bekend." });
  } else {
    for (const source of candidate.sources) {
      // Zelfde controle als in de interface: alleen https-links. De link staat er als tekst, niet als klikbare link.
      const url = toSafeHttpsUrl(source.url);
      blocks.push({ kind: "text", text: `${cleanText(source.label)}: ${url ?? "bron niet te openen"}` });
    }
  }

  return blocks;
}

/** Alleen goedgekeurde kandidaten. De backend hoort er geen andere te sturen; dit is de tweede controle. */
export function selectApproved(candidates: ExportCandidate[]): { approved: ExportCandidate[]; skippedCount: number } {
  const approved = candidates.filter((candidate) => candidate.decision === "approved");
  return { approved, skippedCount: candidates.length - approved.length };
}

function formatDateTime(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "onbekend";
  return new Intl.DateTimeFormat("nl-NL", { dateStyle: "long", timeStyle: "short", timeZone: "Europe/Amsterdam" }).format(date);
}

/** De hele inhoud van het Word-bestand. Pure functie: zelfde invoer geeft dezelfde uitvoer. */
export function buildExportContent(data: ExportData, options: ExportOptions): ExportContent {
  const { approved, skippedCount } = selectApproved(data.candidates);

  const blocks: ExportBlock[] = [
    { kind: "title", text: `Goedgekeurde kandidaten: ${cleanText(data.vacancyTitle) || "vacature zonder titel"}` },
    { kind: "text", text: `Gemaakt op ${formatDateTime(data.generatedAt)} met Slimme Sourcing (proof of concept).` },
    { kind: "text", text: `Aantal kandidaten: ${approved.length}. Alle kandidaten in dit bestand zijn goedgekeurd door een recruiter.` },
    {
      kind: "text",
      text: `Tekst met ${AI_MARK} ervoor is gemaakt door een taalmodel. Controleer die tekst zelf voordat je hem gebruikt.`,
    },
    {
      kind: "text",
      text: options.anonymized
        ? "Dit bestand is geanonimiseerd: namen en links naar profielen zijn weggelaten."
        : "Dit bestand bevat persoonsgegevens. Deel het alleen met wie het nodig heeft en verwijder het als je klaar bent.",
    },
  ];

  approved.forEach((candidate, index) => blocks.push(...candidateBlocks(candidate, index, options)));

  return { blocks, candidateCount: approved.length, skippedCount };
}

/** Alle tekst van de inhoud achter elkaar, zoals hij in het document komt (met AI-markering). Handig voor tests. */
export function contentToPlainText(content: ExportContent): string {
  return content.blocks.map((block) => (block.kind === "ai" ? `${AI_MARK} ${block.text}` : block.text)).join("\n");
}
