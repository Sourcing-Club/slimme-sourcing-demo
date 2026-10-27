// Opzet: Joran werkt dit verder uit in zijn issue voor beoordelen (FAD 2).
// Elke tekst die door AI is gemaakt krijgt dit label (AI-verordening, AGENTS.md §3).
export function AiLabel() {
  return (
    <span className="ai-label" title="Deze tekst is gemaakt door AI. Controleer hem zelf.">
      Gemaakt door AI
    </span>
  );
}
