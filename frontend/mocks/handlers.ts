import { http, HttpResponse } from "msw";
import type { Candidate, CandidateUpdate, CreatedSearch, ExportData, LoginRequest, Search, User } from "@/api/types";
import {
  TEST_PASSWORD,
  runningSearchSteps,
  testCandidates,
  testErrorLog,
  testExportLog,
  testHealth,
  testModelQuality,
  testSearchMethods,
  testSearches,
  testSearchSources,
  testUsers,
} from "./data";

// Nep-backend (MSW) voor Vitest, de e2e-tests en `npm run dev:mock`. Volgt de routes uit api/endpoints.ts.
// Zelfde routes en vormen als de echte backend (backend/app/schemas, docs/backend-contract.md): verandert de backend
// iets, pas het hier dan ook aan. Alleen de endpoints die een scherm gebruikt; een nieuw endpoint zet zijn eigen
// handler en fictieve data erbij.
// Het "*" ervoor laat de handlers werken op elke origin (localhost, jsdom).
const API = "*/api/v1";

// `user` = wie er is ingelogd. Na herladen van de pagina ben je in `dev:mock` weer uitgelogd.
// `searchCount` = hoeveel zoekopdrachten er zijn gestart (voor een nieuw id).
// `candidates` = de kandidaten, met de besluiten van de recruiter (scherm 5 en 6). Een kopie, zodat een test de testdata niet verandert.
// `searchPolls` = hoe vaak scherm 4 een zoekopdracht die bezig is al heeft opgehaald (elke keer een stap verder).
type MockState = { user: User | null; searchCount: number; candidates: Candidate[]; searchPolls: Map<string, number> };

let state: MockState = freshState();

function freshState(): MockState {
  return { user: null, searchCount: 0, candidates: structuredClone(testCandidates), searchPolls: new Map() };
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

const MAX_MAIL_LENGTH = 5000;

// Zoals de echte backend (CandidateUpdate): alleen een besluit en/of een mailtekst, niets anders.
// De backend staat langere mails toe (20.000 tekens); hier geldt de grens van het scherm (MailDraft).
function isValidCandidateUpdate(body: unknown): body is CandidateUpdate {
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

  // Overzicht zoekopdrachten (#157). Filteren op gebruiker doet de echte backend.
  http.get(`${API}/searches`, () => HttpResponse.json(testSearches)),

  // Nieuwe zoekopdracht (#158)
  http.get(`${API}/search-methods`, () => HttpResponse.json(testSearchMethods)),

  // 202 Accepted: de zoekopdracht loopt op de achtergrond. Controle van de velden zit in de echte backend.
  http.post(`${API}/searches`, () => {
    state.searchCount += 1;
    const created: CreatedSearch = { id: `zoek-${state.searchCount.toString().padStart(3, "0")}` };
    return HttpResponse.json(created, { status: 202 });
  }),

  // Beheer (#162). De echte backend geeft hier 403 aan een recruiter; de nep-backend controleert dat niet.
  http.get(`${API}/health`, () => HttpResponse.json(testHealth)),
  http.get(`${API}/admin/model-quality`, () => HttpResponse.json(testModelQuality)),
  http.get(`${API}/admin/errors`, () => HttpResponse.json(testErrorLog)),
  http.get(`${API}/admin/exports`, () => HttpResponse.json(testExportLog)),

  // Status en resultaten (#159). Een zoekopdracht die bezig is gaat bij elke keer ophalen een stap verder; de 3e keer is hij klaar.
  http.get(`${API}/searches/:searchId`, ({ params }) => {
    const summary = testSearches.find((search) => search.id === params.searchId);
    if (!summary) return problem(404, "Zoekopdracht niet gevonden");

    if (summary.status === "running") {
      const polls = (state.searchPolls.get(summary.id) ?? 0) + 1;
      state.searchPolls.set(summary.id, polls);
      const step = runningSearchSteps[Math.min(polls, runningSearchSteps.length) - 1];
      const search: Search = { ...summary, status: step.status, sources: step.sources };
      return HttpResponse.json(search);
    }

    // Klaar of fout: het aantal kandidaten is wat er nu nog is (afgewezen kandidaten zijn verwijderd).
    const found = state.candidates.filter((candidate) => candidate.searchId === summary.id);
    const search: Search = {
      ...summary,
      candidateCount: found.length,
      sources: (testSearchSources[summary.id] ?? []).map((source) => ({
        ...source,
        candidateCount: found.filter((candidate) => candidate.sources.some((ref) => ref.methodId === source.methodId)).length,
      })),
    };
    return HttpResponse.json(search);
  }),

  // Kandidaten beoordelen (#160). Afgewezen kandidaten zitten er niet meer in: die zijn verwijderd.
  http.get(`${API}/searches/:searchId/candidates`, ({ params }) => {
    if (!testSearches.some((search) => search.id === params.searchId)) return problem(404, "Zoekopdracht niet gevonden");
    return HttpResponse.json(state.candidates.filter((candidate) => candidate.searchId === params.searchId));
  }),

  // Kandidaatdetails (#161). Een afgewezen kandidaat is verwijderd en geeft dus 404.
  http.get(`${API}/candidates/:candidateId`, ({ params }) => {
    const candidate = state.candidates.find((c) => c.id === params.candidateId);
    if (!candidate) return problem(404, "Kandidaat niet gevonden", "Misschien is de kandidaat al afgewezen en verwijderd.");
    return HttpResponse.json(candidate);
  }),

  http.patch(`${API}/candidates/:candidateId`, async ({ params, request }) => {
    const index = state.candidates.findIndex((candidate) => candidate.id === params.candidateId);
    if (index === -1) return problem(404, "Kandidaat niet gevonden", "Misschien is de kandidaat al afgewezen en verwijderd.");

    const body: unknown = await request.json().catch(() => null);
    if (!isValidCandidateUpdate(body)) return problem(422, "De gegevens kloppen niet");

    const candidate = state.candidates[index];
    if (body.mailDraft !== undefined) {
      candidate.mailDraft = body.mailDraft;
      candidate.mailDraftEditedByUser = true;
    }
    if (body.decision) candidate.decision = body.decision;

    // Afgewezen kandidaten worden direct verwijderd (AOE §5.3). Het antwoord is de kandidaat zoals hij was.
    if (candidate.decision === "rejected") state.candidates.splice(index, 1);
    return HttpResponse.json(candidate);
  }),

  // Word-export (#163): alleen goedgekeurde kandidaten, als JSON. De echte backend legt deze aanroep vast (endpoint 10).
  http.get(`${API}/searches/:searchId/export`, ({ params }) => {
    const search = testSearches.find((s) => s.id === params.searchId);
    if (!search) return problem(404, "Zoekopdracht niet gevonden");

    const data: ExportData = {
      searchId: search.id,
      vacancyTitle: search.vacancyTitle,
      generatedAt: new Date().toISOString(),
      candidates: state.candidates
        .filter((candidate) => candidate.searchId === search.id && candidate.decision === "approved")
        .map(({ id, name, headline, country, score, explanation, requirements, sources, decision }) => ({
          id, name, headline, country, score, explanation, requirements, sources, decision,
        })),
    };
    return HttpResponse.json(data);
  }),
];
