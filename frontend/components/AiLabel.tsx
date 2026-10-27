import { VisuallyHidden } from "@rijkshuisstijl-community/components-react";

// Elke tekst die door AI is gemaakt krijgt dit label (AI-verordening, AGENTS.md §3).
// Norm (AOE §6.1): AI-label op 100% van de AI-tekst.
// Geen `title`-tooltip: die werkt niet met toetsenbord of op een telefoon (WCAG).
// De uitleg staat daarom als verborgen tekst voor schermlezers in het label zelf.
export function AiLabel() {
  return (
    <span className="ai-label" data-ai-label="">
      Gemaakt door AI
      <VisuallyHidden>. Controleer deze tekst zelf.</VisuallyHidden>
    </span>
  );
}
