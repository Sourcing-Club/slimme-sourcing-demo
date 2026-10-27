import { Paragraph } from "@rijkshuisstijl-community/components-react";

type SafeTextProps = {
  /** Tekst van een bron of van het taalmodel. Wordt altijd als platte tekst getoond. */
  text: string | null | undefined;
  /** Wat je toont als er geen tekst is. */
  emptyText?: string;
};

// Harde regel (AGENTS.md §3): tekst van bronnen en AI nooit als HTML tonen.
// React escapet tekst in JSX, dus HTML of <script> in de tekst wordt gewoon zichtbaar
// als tekens en nooit uitgevoerd. Gebruik dit component voor ALLE externe en AI-tekst.
// Lege regels maken een nieuwe alinea; enkele regeleinden blijven staan (CSS pre-line).
export function SafeText({ text, emptyText = "Geen tekst beschikbaar." }: SafeTextProps) {
  const paragraphs = (text ?? "")
    .replace(/\r\n?/g, "\n")
    .split(/\n\s*\n/)
    .map((part) => part.trim())
    .filter((part) => part.length > 0);

  if (paragraphs.length === 0) {
    return <Paragraph className="safe-text safe-text--empty">{emptyText}</Paragraph>;
  }

  return (
    <>
      {paragraphs.map((part, index) => (
        <Paragraph key={index} className="safe-text">
          {part}
        </Paragraph>
      ))}
    </>
  );
}
