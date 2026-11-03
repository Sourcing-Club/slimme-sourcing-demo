"use client";

import { useEffect, useId, useRef, useState, type DragEvent, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ActionGroup,
  Alert,
  Fieldset,
  FormFieldCheckboxOption,
  FormFieldErrorMessage,
  FormFieldRadio,
  FormFieldTextarea,
  FormFieldTextInput,
  Paragraph,
  PrimaryActionButton,
} from "@rijkshuisstijl-community/components-react";
import { toErrorMessageProps } from "@/api/client";
import { createSearch, getSearchMethods } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";
import type { SearchRegion } from "@/api/types";
import { ErrorMessage } from "@/components/ErrorMessage";
import { LoadingStatus } from "@/components/LoadingStatus";
import {
  ACCEPTED_FILE_TYPES,
  MAX_FILE_SIZE_MB,
  toNewSearchRequest,
  validateNewSearch,
  type NewSearchErrors,
  type VacancyInputType,
} from "./validate-new-search";

const INPUT_TYPES: { value: VacancyInputType; label: string }[] = [
  { value: "text", label: "Tekst plakken" },
  { value: "url", label: "Link naar de vacature" },
  { value: "file", label: "Bestand uploaden" },
];

const REGIONS: { value: SearchRegion; label: string; }[] = [
  { value: "nl", label: "Nederland" },
  { value: "eu", label: "Hele EU" },
];

// Het `name` van het veld per invoersoort. Gebruikt om de focus op het foute veld te zetten.
const VACANCY_FIELD_NAME: Record<VacancyInputType, string> = {
  text: "vacancyText",
  url: "vacancyUrl",
  file: "vacancyFile",
};

export function NewSearchForm() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const [inputType, setInputType] = useState<VacancyInputType>("text");
  const [errors, setErrors] = useState<NewSearchErrors>({});
  const regionErrorId = useId();
  const methodsErrorId = useId();

  // De zoekmethoden komen uit de backend, zodat er methoden bij kunnen komen zonder de frontend aan te passen.
  const methodsQuery = useQuery({
    queryKey: queryKeys.searchMethods,
    queryFn: ({ signal }) => getSearchMethods(signal),
  });

  const createMutation = useMutation({
    mutationFn: createSearch,
    // 202 + id: de backend zoekt op de achtergrond. Scherm 4 laat de voortgang zien.
    onSuccess: ({ id }) => {
      // Het overzicht (scherm 2) opnieuw laden als je er terugkomt. Anders mist de nieuwe zoekopdracht
      // tot `staleTime` (30 s) voorbij is, omdat Next de pagina bewaart (React Activity).
      void queryClient.invalidateQueries({ queryKey: queryKeys.searches });
      router.push(`/searches/${encodeURIComponent(id)}`);
    },
  });
  // Knop uit zolang de zoekopdracht start (dubbel klikken) én na succes, anders kun je tijdens het doorsturen
  // nog een keer starten. Met een uitgeschakelde knop werkt Enter in een veld ook niet (HTML-standaard).
  const isStarting = createMutation.isPending || createMutation.isSuccess;

  // Next bewaart de pagina als je weggaat (React Activity) en zet hem terug als je terugkomt.
  // Bij het weggaan alles leegmaken, zodat je de volgende keer met een nieuw formulier begint.
  const formRef = useRef<HTMLFormElement>(null);
  const resetMutation = createMutation.reset;
  useEffect(() => {
    const form = formRef.current;
    return () => {
      form?.reset();
      resetMutation();
      setErrors({});
      setInputType("text");
    };
  }, [resetMutation]);

  function changeInputType(type: VacancyInputType) {
    setInputType(type);
    // De melding hoorde bij het vorige veld.
    setErrors((current) => ({ ...current, vacancy: undefined }));
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    const fileInput = formElement.elements.namedItem("vacancyFile");
    const values = {
      inputType,
      text: String(form.get("vacancyText") ?? ""),
      url: String(form.get("vacancyUrl") ?? ""),
      file: fileInput instanceof HTMLInputElement ? (fileInput.files?.[0] ?? null) : null,
      region: String(form.get("region") ?? ""),
      methodIds: form.getAll("methodIds").map(String),
    };

    const newErrors = validateNewSearch(values);
    setErrors(newErrors);
    if (newErrors.vacancy || newErrors.region || newErrors.methods) {
      // Oude melding van de server weg, anders staan er twee verschillende fouten tegelijk.
      createMutation.reset();
      // Focus naar het eerste foute veld, zodat toetsenbord- en schermlezergebruikers de fout direct horen.
      const fieldName = newErrors.vacancy ? VACANCY_FIELD_NAME[inputType] : newErrors.region ? "region" : "methodIds";
      formElement.querySelector<HTMLElement>(`[name="${fieldName}"]`)?.focus();
      return;
    }

    createMutation.mutate(toNewSearchRequest(values));
  }

  return (
    // noValidate: onze eigen foutmeldingen (gekoppeld aan het veld) in plaats van de pop-ups van de browser.
    <form ref={formRef} onSubmit={handleSubmit} noValidate className="new-search-form">
      {createMutation.isError && (
        <ErrorMessage {...toErrorMessageProps(createMutation.error, "De zoekopdracht is niet gestart")} />
      )}

      <Fieldset legend="Hoe wil je de vacature invoeren?">
        {INPUT_TYPES.map((option) => (
          <FormFieldRadio
            key={option.value}
            name="inputType"
            value={option.value}
            label={option.label}
            checked={inputType === option.value}
            onChange={() => changeInputType(option.value)}
          />
        ))}
      </Fieldset>

      {/* De vacature gaat naar het taalmodel (featurekaart 3, "Let op").
          role="note": vaste uitleg, geen melding die een schermlezer direct moet voorlezen. */}
      <Alert type="warning" role="note">
        <Paragraph>
          Zet geen persoonsgegevens in de vacature, zoals de naam, het e-mailadres of het telefoonnummer van een
          contactpersoon. De vacature wordt gelezen door het taalmodel.
        </Paragraph>
      </Alert>

      {inputType === "text" && (
        <FormFieldTextarea
          label="Vacaturetekst"
          name="vacancyText"
          description="Plak de volledige tekst van de vacature."
          // Het sleepveld voor een bestand is even hoog (globals.css, .file-drop). Pas je dit aan, pas dat dan ook aan.
          rows={12}
          invalid={Boolean(errors.vacancy)}
          errorMessage={errors.vacancy}
        />
      )}
      {inputType === "url" && (
        <FormFieldTextInput
          label="Link naar de vacature"
          name="vacancyUrl"
          type="url"
          description="De link begint met https://."
          invalid={Boolean(errors.vacancy)}
          errorMessage={errors.vacancy}
        />
      )}
      {inputType === "file" && <VacancyFileField error={errors.vacancy} />}

      <Fieldset legend="Waar zoeken we?" aria-describedby={errors.region ? regionErrorId : undefined}>
        {errors.region && <FormFieldErrorMessage id={regionErrorId}>{errors.region}</FormFieldErrorMessage>}
        {REGIONS.map((region) => (
          <FormFieldRadio
            key={region.value}
            name="region"
            value={region.value}
            label={region.label}
            inputInvalid={Boolean(errors.region)}
          />
        ))}
      </Fieldset>

      <Fieldset legend="Zoekmethoden" aria-describedby={errors.methods ? methodsErrorId : undefined}>
        {errors.methods && <FormFieldErrorMessage id={methodsErrorId}>{errors.methods}</FormFieldErrorMessage>}
        {methodsQuery.isPending && <LoadingStatus text="Zoekmethoden laden…" />}
        {methodsQuery.isError && (
          <ErrorMessage {...toErrorMessageProps(methodsQuery.error, "De zoekmethoden konden niet worden geladen")} />
        )}
        {methodsQuery.data?.length === 0 && (
          <Paragraph>Er zijn nu geen zoekmethoden beschikbaar. Probeer het later opnieuw.</Paragraph>
        )}
        {methodsQuery.data?.map((method) => (
          <FormFieldCheckboxOption
            key={method.id}
            name="methodIds"
            value={method.id}
            label={method.name}
            description={method.description}
            defaultChecked
            inputInvalid={Boolean(errors.methods)}
          />
        ))}
      </Fieldset>

      <ActionGroup>
        <PrimaryActionButton type="submit" disabled={isStarting}>
          {isStarting ? "Bezig met starten…" : "Zoeken starten"}
        </PrimaryActionButton>
        <Link href="/searches" className="nl-link">
          Annuleren
        </Link>
      </ActionGroup>
    </form>
  );
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} kB`;
  return `${(bytes / (1024 * 1024)).toLocaleString("nl-NL", { maximumFractionDigits: 1 })} MB`;
}

// NL Design System heeft (nog) geen bestandsveld voor één bestand met een sleepveld; daarom een gewoon
// <input type="file"> met een eigen sleepveld ernaast. Het sleepveld is even groot als het tekstvak,
// zodat het formulier niet verspringt als je een andere invoersoort kiest.
function VacancyFileField({ error }: { error?: string }) {
  const inputId = useId();
  const descriptionId = useId();
  const errorId = useId();
  const inputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  function handleDragOver(event: DragEvent<HTMLDivElement>) {
    // Zonder preventDefault opent de browser het bestand, in plaats van het hier neer te zetten.
    event.preventDefault();
    setIsDragging(true);
  }

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setIsDragging(false);
    const dropped = event.dataTransfer.files;
    if (!inputRef.current || dropped.length === 0) return;
    // In het bestandsveld zetten: het formulier leest het bestand daar uit, net als bij "Kies een bestand".
    // Sleep je er meer dan één, dan gebruiken we de eerste (die staat ook in het veld).
    inputRef.current.files = dropped;
    setFile(dropped[0]);
  }

  return (
    <div className="utrecht-form-field rhc-form-field">
      <label htmlFor={inputId} className="utrecht-form-label">
        Vacaturebestand
      </label>
      <div id={descriptionId} className="utrecht-form-field-description">
        Pdf of docx, maximaal {MAX_FILE_SIZE_MB} MB.
      </div>
      {error && <FormFieldErrorMessage id={errorId}>{error}</FormFieldErrorMessage>}
      {/* Onzichtbaar, maar wel met Tab te bereiken. Enter of spatie opent de bestandskiezer. */}
      <input
        ref={inputRef}
        id={inputId}
        className="rhc-visually-hidden file-drop__input"
        type="file"
        name="vacancyFile"
        accept={ACCEPTED_FILE_TYPES}
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? `${descriptionId} ${errorId}` : descriptionId}
        onChange={(event) => setFile(event.currentTarget.files?.[0] ?? null)}
      />
      {/* Het sleepveld is voor de muis. Toetsenbord en schermlezer gebruiken het bestandsveld hierboven,
          dat zelf al zegt welk bestand er gekozen is. */}
      <div
        className={["file-drop", isDragging && "file-drop--dragging", error && "file-drop--invalid"]
          .filter(Boolean)
          .join(" ")}
        aria-hidden="true"
        onClick={() => inputRef.current?.click()}
        onDragEnter={handleDragOver}
        onDragOver={handleDragOver}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
      >
        {file ? (
          <>
            <span className="file-drop__title">{file.name}</span>
            <span>{formatFileSize(file.size)}</span>
          </>
        ) : (
          <>
            <span className="file-drop__title">Sleep het bestand hierheen</span>
            <span>of</span>
          </>
        )}
        <span className="utrecht-button utrecht-button--secondary-action rhc-button">
          {file ? "Ander bestand kiezen" : "Kies een bestand"}
        </span>
      </div>
    </div>
  );
}
