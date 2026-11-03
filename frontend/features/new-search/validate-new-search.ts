import type { NewSearchRequest, SearchRegion, VacancyInput } from "@/api/types";
import { toSafeHttpsUrl } from "@/lib/safe-url";

export type VacancyInputType = VacancyInput["type"];

/** Wat er in het formulier staat, nog niet gecontroleerd. */
export type NewSearchValues = {
  inputType: VacancyInputType;
  text: string;
  url: string;
  file: File | null;
  region: string;
  methodIds: string[];
};

export type NewSearchErrors = { vacancy?: string; region?: string; methods?: string };

// De backend controleert dit ook; dit is alleen om de gebruiker snel te helpen.
export const MAX_FILE_SIZE_MB = 5;
const ALLOWED_EXTENSIONS = [".pdf", ".docx"];
export const ACCEPTED_FILE_TYPES = ALLOWED_EXTENSIONS.join(",");

function isSearchRegion(value: string): value is SearchRegion {
  return value === "nl" || value === "eu";
}

function validateVacancy({ inputType, text, url, file }: NewSearchValues): string | undefined {
  if (inputType === "text") {
    return text.trim() === "" ? "Plak de tekst van de vacature." : undefined;
  }
  if (inputType === "url") {
    if (url.trim() === "") return "Vul de link naar de vacature in.";
    return toSafeHttpsUrl(url) ? undefined : "Vul een geldige link in. De link begint met https://.";
  }
  if (!file) return "Kies een bestand met de vacature.";
  if (!ALLOWED_EXTENSIONS.some((extension) => file.name.toLowerCase().endsWith(extension))) {
    return "Kies een pdf- of docx-bestand.";
  }
  if (file.size > MAX_FILE_SIZE_MB * 1024 * 1024) {
    return `Het bestand is te groot. Kies een bestand van maximaal ${MAX_FILE_SIZE_MB} MB.`;
  }
  return undefined;
}

/** Controleert de invoer. Geeft per onderdeel een foutmelding, of een leeg object als alles klopt. */
export function validateNewSearch(values: NewSearchValues): NewSearchErrors {
  const errors: NewSearchErrors = {};
  const vacancyError = validateVacancy(values);
  if (vacancyError) errors.vacancy = vacancyError;
  if (!isSearchRegion(values.region)) errors.region = "Kies waar we zoeken: in Nederland of in de hele EU.";
  if (values.methodIds.length === 0) errors.methods = "Kies minstens één zoekmethode.";
  return errors;
}

/** Maakt van gecontroleerde invoer de aanvraag voor de backend. Roep eerst `validateNewSearch` aan. */
export function toNewSearchRequest(values: NewSearchValues): NewSearchRequest {
  const vacancy: VacancyInput =
    values.inputType === "text"
      ? { type: "text", text: values.text.trim() }
      : values.inputType === "url"
        ? { type: "url", url: values.url.trim() }
        : { type: "file", file: values.file as File };

  return { vacancy, region: values.region as SearchRegion, methodIds: values.methodIds };
}
