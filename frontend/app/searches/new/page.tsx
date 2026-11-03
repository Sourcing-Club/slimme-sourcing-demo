import { Heading, Paragraph } from "@rijkshuisstijl-community/components-react";
import { NewSearchForm } from "@/features/new-search/NewSearchForm";

export default function NewSearchPage() {
  return (
    <>
      <Heading level={1}>Nieuwe zoekopdracht</Heading>
      <Paragraph>Voer de vacature in en kies waar(mee) we die het beste kunnen vinden. Het systeem stelt kandidaten voor.</Paragraph>
      <NewSearchForm />
    </>
  );
}
