import { apiFetch } from "./client";
import type { LoginRequest, SearchSummary, User } from "./types";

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
