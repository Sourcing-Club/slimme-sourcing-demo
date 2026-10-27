import { Alert, Heading, Paragraph } from "@rijkshuisstijl-community/components-react";

type ErrorMessageProps = {
  title: string;
  detail?: string;
  // Uit de problem+json-fout van de backend, zodat de beheerder de fout in de logs terugvindt.
  correlationId?: string;
};

export function ErrorMessage({ title, detail, correlationId }: ErrorMessageProps) {
  return (
    <Alert type="error" role="alert">
      <Heading level={2} appearanceLevel={4}>
        {title}
      </Heading>
      {detail && <Paragraph>{detail}</Paragraph>}
      {correlationId && <Paragraph>Foutcode: {correlationId}</Paragraph>}
    </Alert>
  );
}
