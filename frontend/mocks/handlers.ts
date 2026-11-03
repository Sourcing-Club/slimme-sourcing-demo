import { http, HttpResponse } from "msw";
import type { LoginRequest, User } from "@/api/types";
import { TEST_PASSWORD, testSearches, testUsers } from "./data";

// Nep-backend (MSW) voor Vitest en `npm run dev:mock`. Volgt de routes uit api/endpoints.ts.
// Alleen de endpoints die een scherm al gebruikt. Een nieuw scherm zet zijn eigen handlers en
// fictieve data erbij, in dezelfde vorm als de OpenAPI-spec van de backend (#164).
// Het "*" ervoor laat de handlers werken op elke origin (localhost, jsdom).
const API = "*/api/v1";

// `user` = wie er is ingelogd. Na herladen van de pagina ben je in `dev:mock` weer uitgelogd.
type MockState = { user: User | null };

let state: MockState = freshState();

function freshState(): MockState {
  return { user: null };
}

/** Zet de nep-backend terug naar het begin (na elke test). */
export function resetMockState() {
  state = freshState();
}

let correlationCounter = 0;
function problem(status: number, title: string, detail?: string) {
  correlationCounter += 1;
  return HttpResponse.json(
    { type: "about:blank", title, status, detail, correlationId: `mock-${correlationCounter.toString().padStart(4, "0")}` },
    { status, headers: { "Content-Type": "application/problem+json" } },
  );
}

export const handlers = [
  http.post(`${API}/auth/login`, async ({ request }) => {
    const body = (await request.json().catch(() => null)) as Partial<LoginRequest> | null;
    const user = testUsers.find((u) => u.email === body?.email);
    // Zelfde melding bij onbekend e-mailadres en verkeerd wachtwoord (featurekaart 1).
    if (!user || body?.password !== TEST_PASSWORD) return problem(401, "E-mailadres of wachtwoord klopt niet");
    state.user = user;
    return HttpResponse.json(user);
  }),

  http.post(`${API}/auth/logout`, () => {
    state.user = null;
    return new HttpResponse(null, { status: 204 });
  }),

  http.get(`${API}/auth/me`, () => (state.user ? HttpResponse.json(state.user) : problem(401, "Je bent niet ingelogd"))),

  // Overzicht zoekopdrachten (#157). Filteren op gebruiker doet de echte backend.
  http.get(`${API}/searches`, () => HttpResponse.json(testSearches)),
];
