import { apiFetch } from "./client";
import type { CreatedSearch, Health, LoginRequest, NewSearchRequest, SearchMethod, SearchSummary, User } from "./types";

// Eén functie per endpoint (01-projectcontext.md §5). Alleen wat een scherm al gebruikt.
// Een nieuw scherm zet zijn eigen endpoints hier, met de routes uit de OpenAPI-spec van de backend (#164).

// Inloggen (#156). De backend zet de sessie in een HTTPOnly-cookie; de frontend ziet die cookie nooit.
// routes afgesproken in #156,

export function login(credentials: LoginRequest) {
  return apiFetch<User>("/auth/login", { method: "POST", body: credentials });
}

export function logout() {
  return apiFetch<void>("/auth/logout", { method: "POST" });
}

/** Wie is er ingelogd? Geeft een ApiError met status 401 als er geen geldige sessie is. */
export function getCurrentUser(signal?: AbortSignal) {
  return apiFetch<User>("/auth/me", { signal });
}

// Overzicht zoekopdrachten (#157). ⚠️ AANNAME: vorm van het antwoord nog afstemmen met Issam (#164).

/** De eigen zoekopdrachten van de ingelogde gebruiker. De backend filtert op gebruiker, niet de frontend. */
export function getSearches(signal?: AbortSignal) {
  return apiFetch<SearchSummary[]>("/searches", { signal });
}

// Nieuwe zoekopdracht (#158). ⚠️ AANNAME: routes en veldnamen nog afstemmen met Issam (#164).

/** Welke zoekmethoden de backend nu heeft (bijv. ORCID, GitHub, een AI-zoekmethode). */
export function getSearchMethods(signal?: AbortSignal) {
  return apiFetch<SearchMethod[]>("/search-methods", { signal });
}

/** Velden voor POST /searches. Multipart, omdat de vacature ook een bestand kan zijn. Alleen de gekozen invoer gaat mee. */
export function toSearchFormData({ vacancy, region, methodIds }: NewSearchRequest): FormData {
  const form = new FormData();
  if (vacancy.type === "text") form.append("vacancyText", vacancy.text);
  if (vacancy.type === "url") form.append("vacancyUrl", vacancy.url);
  if (vacancy.type === "file") form.append("vacancyFile", vacancy.file);
  form.append("region", region);
  for (const id of methodIds) form.append("methodIds", id);
  return form;
}

/** Start een zoekopdracht. De backend antwoordt met 202 + id en zoekt op de achtergrond verder. */
export function createSearch(request: NewSearchRequest) {
  return apiFetch<CreatedSearch>("/searches", { method: "POST", body: toSearchFormData(request) });
}

// Beheer (#162). ⚠️ AANNAME: route en vorm nog afstemmen met Issam (#173). Hier via /api/v1, zodat het
// verzoek dezelfde weg naar de backend gaat als de rest.

/** Status van de API, de database, het AI-model en de bronnen. */
export function getHealth(signal?: AbortSignal) {
  return apiFetch<Health>("/health", { signal });
}
