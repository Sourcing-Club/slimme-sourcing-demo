import { apiFetch } from "./client";
import type {
  Candidate,
  CandidateUpdate,
  CreatedSearch,
  ErrorLogEntry,
  ExportData,
  ExportLogEntry,
  Health,
  LoginRequest,
  ModelQualityWeek,
  NewSearchRequest,
  Search,
  SearchMethod,
  SearchSummary,
  User,
} from "./types";

// Eén functie per endpoint (01-projectcontext.md §5). Alleen wat een scherm al gebruikt.
// Een nieuw scherm zet zijn eigen endpoints hier, met de routes uit de OpenAPI-spec van de backend (#164).
// ⚠️ Tot die spec er is: elk endpoint hieronder staat met voorbeeld in docs/backend-contract.md (voor Issam).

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

/** Welke zoekmethoden de backend nu heeft (bijv. ORCID, GitHub, een AI-zoekmethode), met hun status. Ook voor scherm 8. */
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

// Beheer (#162), alleen voor de rol beheerder. ⚠️ AANNAME: routes en vorm afstemmen met Issam (#173).
// GET /health gaat hier via /api/v1, zodat het dezelfde weg naar de backend gaat als de rest.

/** Status van de API, de database en het AI-model. De zoekmethoden komen uit getSearchMethods. */
export function getHealth(signal?: AbortSignal) {
  return apiFetch<Health>("/health", { signal });
}

/** Goedgekeurd en matchscore per week (modeldrift), oudste week eerst. */
export function getModelQuality(signal?: AbortSignal) {
  return apiFetch<ModelQualityWeek[]>("/admin/model-quality", { signal });
}

/** De laatste fouten uit de logging van de backend, nieuwste eerst. */
export function getErrorLog(signal?: AbortSignal) {
  return apiFetch<ErrorLogEntry[]>("/admin/errors", { signal });
}

/** Wie wanneer een kandidatenlijst heeft geëxporteerd (AVG), nieuwste eerst. */
export function getExportLog(signal?: AbortSignal) {
  return apiFetch<ExportLogEntry[]>("/admin/exports", { signal });
}

// Scherm 4 t/m 7 (Joran: #159, #160, #161, #163). ⚠️ AANNAME: routes en vorm afstemmen met Issam (#164).
// De routes komen uit 01-projectcontext.md §5 en het plan van de zoekbackend (docs/plannen/issam-zoekbackend.md §2).

/** Status van één zoekopdracht, met de voortgang per zoekmethode. Scherm 4 pollt dit zolang de status "running" is. */
export function getSearch(searchId: string, signal?: AbortSignal) {
  return apiFetch<Search>(`/searches/${encodeURIComponent(searchId)}`, { signal });
}

/** De voorgestelde kandidaten van een zoekopdracht (zonder de afgewezen kandidaten: die zijn verwijderd). */
export function getCandidates(searchId: string, signal?: AbortSignal) {
  return apiFetch<Candidate[]>(`/searches/${encodeURIComponent(searchId)}/candidates`, { signal });
}

/** Eén kandidaat (scherm 6). Geeft een ApiError met status 404 als de kandidaat is afgewezen en verwijderd. */
export function getCandidate(candidateId: string, signal?: AbortSignal) {
  return apiFetch<Candidate>(`/candidates/${encodeURIComponent(candidateId)}`, { signal });
}

/** Besluit of aangepaste mail opslaan. Bij "rejected" verwijdert de backend de kandidaat direct (AOE §5.3). */
export function updateCandidate(candidateId: string, update: CandidateUpdate) {
  return apiFetch<Candidate>(`/candidates/${encodeURIComponent(candidateId)}`, { method: "PATCH", body: update });
}

/**
 * De goedgekeurde kandidaten voor het Word-bestand, als JSON (scherm 7).
 * ⚠️ De backend legt elke aanroep vast als export (contract, endpoint 10). Roep dit dus alleen aan als de recruiter
 * op "downloaden" klikt, niet om het scherm te vullen.
 */
export function getExportData(searchId: string, signal?: AbortSignal) {
  return apiFetch<ExportData>(`/searches/${encodeURIComponent(searchId)}/export`, { signal });
}
