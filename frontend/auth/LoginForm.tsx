"use client";

import { useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { FormFieldTextInput, PrimaryActionButton } from "@rijkshuisstijl-community/components-react";
import { isApiError, toErrorMessageProps } from "@/api/client";
import { login } from "@/api/endpoints";
import { ErrorMessage } from "@/components/ErrorMessage";
import { useUserStore } from "./user-store";

type FieldErrors = { email?: string; password?: string };

function validateLogin(email: string, password: string): FieldErrors {
  const errors: FieldErrors = {};
  if (email === "") errors.email = "Vul je e-mailadres in.";
  else if (!email.includes("@")) errors.email = "Vul een geldig e-mailadres in, bijvoorbeeld naam@nvwa.nl.";
  if (password === "") errors.password = "Vul je wachtwoord in.";
  return errors;
}

// Bij 401 een vaste tekst: de melding mag niet verraden óf een e-mailadres bestaat.
function loginErrorProps(error: unknown) {
  if (isApiError(error) && error.status === 401) {
    return { title: "E-mailadres of wachtwoord klopt niet", detail: "Controleer wat je hebt ingevuld en probeer het opnieuw." };
  }
  if (isApiError(error) && error.status === 429) {
    return { title: "Te vaak geprobeerd", detail: "Wacht een paar minuten en probeer het daarna opnieuw." };
  }
  return toErrorMessageProps(error, "Inloggen is niet gelukt");
}

export function LoginForm() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const setUser = useUserStore((state) => state.setUser);
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const emailRef = useRef<HTMLInputElement>(null);
  const passwordRef = useRef<HTMLInputElement>(null);

  const loginMutation = useMutation({
    mutationFn: login,
    onSuccess: (user) => {
      // Gegevens van een vorige gebruiker (bijv. na een verlopen sessie) niet laten zien aan de nieuwe.
      queryClient.clear();
      setUser(user);
      router.replace("/searches");
    },
  });

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const email = String(form.get("email") ?? "").trim();
    const password = String(form.get("password") ?? "");

    const errors = validateLogin(email, password);
    setFieldErrors(errors);
    if (errors.email || errors.password) {
      // Oude melding van de server weg, anders staan er twee verschillende fouten tegelijk.
      loginMutation.reset();
      // Focus naar het eerste foute veld, zodat toetsenbord- en schermlezergebruikers direct de fout horen.
      (errors.email ? emailRef : passwordRef).current?.focus();
      return;
    }

    loginMutation.mutate({ email, password });
  }

  return (
    // noValidate: onze eigen foutmeldingen (gekoppeld aan het veld) in plaats van de pop-ups van de browser.
    <form onSubmit={handleSubmit} noValidate className="login-form">
      {loginMutation.isError && <ErrorMessage {...loginErrorProps(loginMutation.error)} />}

      <FormFieldTextInput
        label="E-mailadres"
        name="email"
        type="email"
        autoComplete="username"
        required
        invalid={Boolean(fieldErrors.email)}
        errorMessage={fieldErrors.email}
        inputRef={emailRef}
      />
      <FormFieldTextInput
        label="Wachtwoord"
        name="password"
        type="password"
        autoComplete="current-password"
        required
        invalid={Boolean(fieldErrors.password)}
        errorMessage={fieldErrors.password}
        inputRef={passwordRef}
      />

      <PrimaryActionButton type="submit" disabled={loginMutation.isPending}>
        {loginMutation.isPending ? "Bezig met inloggen…" : "Inloggen"}
      </PrimaryActionButton>
    </form>
  );
}
