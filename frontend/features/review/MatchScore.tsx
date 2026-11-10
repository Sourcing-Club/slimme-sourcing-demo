import { Paragraph } from "@rijkshuisstijl-community/components-react";
import { AiLabel } from "@/components/AiLabel";

// De matchscore komt van het taalmodel, dus ook hier een AI-label (norm: 100% van de AI-tekst).
export function MatchScore({ score }: { score: number | null }) {
  if (score === null) return <Paragraph className="match-score">Nog geen matchscore.</Paragraph>;
  return (
    <Paragraph className="match-score">
      Matchscore: <strong>{Math.round(score)} van 100</strong> <AiLabel />
    </Paragraph>
  );
}
