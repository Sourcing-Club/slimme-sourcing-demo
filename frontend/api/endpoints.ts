import { apiFetch } from "./client";
import type { Candidate, CandidateUpdate, ExportData, LoginRequest, Search, SearchSummary, User } from "./types";

// Eén functie per endpoint (01-projectcontext.md §5). Routes zijn een AANNAME tot de OpenAPI-spec er is (#164).

export function getSearches(signal?: AbortSignal) {
  return apiFetch<SearchSummary[]>("/searches", { signal });
}

export function getSearch(searchId: string, signal?: AbortSignal) {
  return apiFetch<Search>(`/searches/${encodeURIComponent(searchId)}`, { signal });
}

export function getCandidates(searchId: string, signal?: AbortSignal) {
  return apiFetch<Candidate[]>(`/searches/${encodeURIComponent(searchId)}/candidates`, { signal });
}

export function getCandidate(candidateId: string, signal?: AbortSignal) {
  return apiFetch<Candidate>(`/candidates/${encodeURIComponent(candidateId)}`, { signal });
}

/** Besluit of aangepaste mail opslaan. Bij "rejected" verwijdert de backend de kandidaat (AOE §5.3). */
export function updateCandidate(candidateId: string, update: CandidateUpdate) {
  return apiFetch<Candidate>(`/candidates/${encodeURIComponent(candidateId)}`, { method: "PATCH", body: update });
}

/** Alleen goedgekeurde kandidaten, als JSON. De frontend maakt het Word-bestand (besluit 27-10-2026). */
export function getExportData(searchId: string, signal?: AbortSignal) {
  return apiFetch<ExportData>(`/searches/${encodeURIComponent(searchId)}/export`, { signal });
}

// Inloggen (#156). De backend zet de sessie in een HTTPOnly-cookie; de frontend ziet die cookie nooit.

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
