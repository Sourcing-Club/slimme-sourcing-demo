import { http, HttpResponse } from "msw";
import type { Candidate, CandidateUpdate, ExportData, LoginRequest, Search, SearchSummary, User } from "@/api/types";
import {
  SEARCH_ID_SERVER_ERROR,
  TEST_PASSWORD,
  candidates as initialCandidates,
  searches as initialSearches,
  testUsers,
} from "./data";

// Nep-backend voor tests en `npm run dev:mock`. Volgt de AANGENOMEN routes uit api/endpoints.ts.
// Het "*" ervoor laat de handlers werken op elke origin (localhost, jsdom, Dokploy).
const API = "*/api/v1";

/** Na zoveel keer pollen is een lopende zoekopdracht klaar. */
export const POLLS_UNTIL_DONE = 2;
const MAX_MAIL_LENGTH = 5000;

// `user` = wie er is ingelogd. Na herladen van de pagina ben je in `dev:mock` weer uitgelogd.
type MockState = { searches: Search[]; candidates: Candidate[]; polls: Map<string, number>; user: User | null };

const clone = <T,>(value: T): T => structuredClone(value);
let state: MockState = freshState();

function freshState(): MockState {
  return { searches: clone(initialSearches), candidates: clone(initialCandidates), polls: new Map(), user: null };
}

/** Zet de nepdata terug naar het begin (na elke test). */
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

const candidatesOf = (searchId: string) => state.candidates.filter((c) => c.searchId === searchId);

function toSummary(search: Search): SearchSummary {
  const { sources: _sources, ...summary } = search;
  void _sources;
  return summary;
}

// Een lopende zoekopdracht wordt bij elke poll een stap verder.
function advance(search: Search) {
  if (search.status !== "running") return;
  const polls = (state.polls.get(search.id) ?? 0) + 1;
  state.polls.set(search.id, polls);
  if (polls < POLLS_UNTIL_DONE) return;

  const found = candidatesOf(search.id);
  search.status = "done";
  search.candidateCount = found.length;
  for (const source of search.sources) {
    source.status = "done";
    source.candidateCount = found.filter((c) => c.sources.some((s) => s.source === source.source)).length;
  }
}

function isValidUpdate(body: unknown): body is CandidateUpdate {
  if (!body || typeof body !== "object") return false;
  const { decision, mailDraft, ...rest } = body as Record<string, unknown>;
  if (Object.keys(rest).length > 0) return false;
  if (decision === undefined && mailDraft === undefined) return false;
  if (decision !== undefined && decision !== "approved" && decision !== "rejected") return false;
  if (mailDraft !== undefined && (typeof mailDraft !== "string" || mailDraft.length > MAX_MAIL_LENGTH)) return false;
  return true;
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

  http.get(`${API}/searches`, () => HttpResponse.json(state.searches.map(toSummary))),

  http.get(`${API}/searches/:searchId`, ({ params }) => {
    if (params.searchId === SEARCH_ID_SERVER_ERROR) {
      return problem(500, "Er ging iets mis bij het zoeken", "Probeer het later opnieuw.");
    }
    const search = state.searches.find((s) => s.id === params.searchId);
    if (!search) return problem(404, "Zoekopdracht niet gevonden");
    advance(search);
    return HttpResponse.json(search);
  }),

  http.get(`${API}/searches/:searchId/candidates`, ({ params }) => {
    const search = state.searches.find((s) => s.id === params.searchId);
    if (!search) return problem(404, "Zoekopdracht niet gevonden");
    if (search.status === "running") return HttpResponse.json([]);
    return HttpResponse.json(candidatesOf(search.id));
  }),

  http.get(`${API}/candidates/:candidateId`, ({ params }) => {
    const candidate = state.candidates.find((c) => c.id === params.candidateId);
    if (!candidate) return problem(404, "Kandidaat niet gevonden", "Misschien is de kandidaat al afgewezen en verwijderd.");
    return HttpResponse.json(candidate);
  }),

  http.patch(`${API}/candidates/:candidateId`, async ({ params, request }) => {
    const index = state.candidates.findIndex((c) => c.id === params.candidateId);
    if (index === -1) return problem(404, "Kandidaat niet gevonden");

    const body: unknown = await request.json().catch(() => null);
    if (!isValidUpdate(body)) return problem(422, "De gegevens kloppen niet");

    const candidate = state.candidates[index];
    if (body.mailDraft !== undefined) {
      candidate.mailDraft = body.mailDraft;
      candidate.mailDraftEditedByUser = true;
    }
    if (body.decision) candidate.decision = body.decision;

    // Afgewezen kandidaten worden direct verwijderd (AOE §5.3).
    if (candidate.decision === "rejected") state.candidates.splice(index, 1);
    return HttpResponse.json(candidate);
  }),

  http.get(`${API}/searches/:searchId/export`, ({ params }) => {
    const search = state.searches.find((s) => s.id === params.searchId);
    if (!search) return problem(404, "Zoekopdracht niet gevonden");

    const data: ExportData = {
      searchId: search.id,
      vacancyTitle: search.vacancyTitle,
      generatedAt: new Date().toISOString(),
      candidates: candidatesOf(search.id)
        .filter((c) => c.decision === "approved")
        .map(({ id, name, headline, country, score, explanation, requirements, sources, decision }) => ({
          id, name, headline, country, score, explanation, requirements, sources, decision,
        })),
    };
    return HttpResponse.json(data);
  }),
];
