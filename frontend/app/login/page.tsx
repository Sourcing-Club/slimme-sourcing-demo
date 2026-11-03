import { Heading, Paragraph } from "@rijkshuisstijl-community/components-react";
import { LoginForm } from "@/auth/LoginForm";

export default function LoginPage() {
  return (
    <>
      <Heading level={1}>Inloggen</Heading>
      <Paragraph>Log in met het e-mailadres en wachtwoord dat je van de beheerder hebt gekregen.</Paragraph>
      <LoginForm />
    </>
  );
}
