import { Heading, Paragraph } from "@rijkshuisstijl-community/components-react";
import { NewSearchForm } from "@/features/new-search/NewSearchForm";

export default function NewSearchPage() {
  return (
    <>
      <Heading level={1}>Nieuwe zoekopdracht</Heading>
      <Paragraph>Voer de vacature in en kies waar we zoeken. Het systeem stelt kandidaten voor, jij beslist zelf.</Paragraph>
      <NewSearchForm />
    </>
  );
}
