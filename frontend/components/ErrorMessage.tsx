import { Alert, Heading, Paragraph } from "@rijkshuisstijl-community/components-react";

type ErrorMessageProps = {
  title: string;
  detail?: string;
  // Uit de problem+json-fout van de backend, zodat de beheerder de fout in de logs terugvindt.
  correlationId?: string;
  /** Niveau van de kop. Standaard 2; binnen een blok met een eigen h2 (bijv. een kandidaatkaart) een 3. */
  headingLevel?: 2 | 3 | 4;
};

export function ErrorMessage({ title, detail, correlationId, headingLevel = 2 }: ErrorMessageProps) {
  return (
    <Alert type="error" role="alert">
      <Heading level={headingLevel} appearanceLevel={4}>
        {title}
      </Heading>
      {detail && <Paragraph>{detail}</Paragraph>}
      {correlationId && <Paragraph>Foutcode: {correlationId}</Paragraph>}
    </Alert>
  );
}
