import { Paragraph } from "@rijkshuisstijl-community/components-react";

type LoadingStatusProps = {
  text?: string;
};

// role="status" zorgt dat een schermlezer de tekst voorleest zonder de focus te verplaatsen.
export function LoadingStatus({ text = "Bezig met laden…" }: LoadingStatusProps) {
  return (
    <div role="status">
      <Paragraph>{text}</Paragraph>
    </div>
  );
}
