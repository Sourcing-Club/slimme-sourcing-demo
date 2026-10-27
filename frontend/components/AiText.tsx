import { AiLabel } from "./AiLabel";
import { SafeText } from "./SafeText";

type AiTextProps = {
  /** Tekst die het taalmodel maakte (uitleg, samenvatting, mailvoorstel). */
  text: string | null | undefined;
  /** Korte titel boven de tekst, bijvoorbeeld "Waarom voorgesteld". */
  title?: string;
  emptyText?: string;
};

// Toont AI-tekst altijd met AI-label én veilig (als platte tekst).
// Gebruik dit in plaats van losse AiLabel + SafeText, dan kan het label niet vergeten worden.
export function AiText({ text, title, emptyText }: AiTextProps) {
  return (
    <div className="ai-text">
      <div className="ai-text__meta">
        {title && <span className="ai-text__title">{title}</span>}
        <AiLabel />
      </div>
      <SafeText text={text} emptyText={emptyText} />
    </div>
  );
}
