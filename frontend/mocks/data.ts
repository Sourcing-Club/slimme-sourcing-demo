import type { Health, SearchMethod, SearchSummary, User } from "@/api/types";

// ⚠️ Alleen VERZONNEN gegevens (AGENTS.md §3, testplan #152).
//
// ⚠️ TIJDELIJK voor `npm run dev:mock`: als de backend er is, komen deze testaccounts in de seeder
// van de backend (gehasht in PostgreSQL, Issam). Voor Vitest blijven ze hier staan.
// Zie "Tijdelijk: weg als de backend er is" in frontend/README.md.

// Testaccounts voor de nep-backend (#156).
export const TEST_PASSWORD = "test-wachtwoord";

export const testUsers: User[] = [
  { id: "gebruiker-001", email: "recruiter@example.org", role: "recruiter" },
  { id: "gebruiker-002", email: "beheerder@example.org", role: "admin" },
];

const DAY_MS = 24 * 60 * 60 * 1000;
const RETENTION_DAYS = 30;

/** Datums ten opzichte van nu, zodat "nog X dagen bewaard" in `dev:mock` en tests altijd klopt. */
function startedDaysAgo(days: number) {
  const createdAt = Date.now() - days * DAY_MS;
  return {
    createdAt: new Date(createdAt).toISOString(),
    expiresAt: new Date(createdAt + RETENTION_DAYS * DAY_MS).toISOString(),
  };
}

// Zoekopdrachten van de nep-backend (#157): klaar, bezig en fout, zoals in de wireframe (AOE Bijlage A).
export const testSearches: SearchSummary[] = [
  { id: "zoek-001", vacancyTitle: "Inspecteur voedselveiligheid", status: "done", candidateCount: 12, ...startedDaysAgo(2) },
  { id: "zoek-002", vacancyTitle: "Dierenarts toezicht", status: "running", candidateCount: 0, ...startedDaysAgo(0) },
  { id: "zoek-003", vacancyTitle: "Data-analist", status: "failed", candidateCount: 0, ...startedDaysAgo(29) },
];

// Zoekmethoden van de nep-backend (#158). Geen persoonsgegevens; de echte lijst komt uit de backend.
export const testSearchMethods: SearchMethod[] = [
  { id: "orcid", name: "ORCID", description: "Openbare profielen van onderzoekers" },
  { id: "github", name: "GitHub", description: "Openbare profielen van ontwikkelaars" },
];

// Status voor het beheerscherm (#162). Eén bron met een storing, zodat je in `dev:mock` beide toestanden ziet.
export const testHealth: Health = {
  checks: [
    { id: "api", name: "Backend / API", state: "up" },
    { id: "database", name: "Database", state: "up" },
    { id: "ai-model", name: "AI-model (Ollama)", state: "up" },
    { id: "source-orcid", name: "ORCID (bron)", state: "up" },
    { id: "source-linkedin", name: "LinkedIn (bron)", state: "down" },
  ],
};
