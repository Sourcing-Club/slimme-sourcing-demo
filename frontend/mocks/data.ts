import type { ErrorLogEntry, ExportLogEntry, Health, ModelQualityWeek, SearchMethod, SearchSummary, User } from "@/api/types";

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
// GitHub heeft een storing, zodat je op scherm 8 (beheer) beide toestanden ziet.
export const testSearchMethods: SearchMethod[] = [
  { id: "orcid", name: "ORCID", description: "Openbare profielen van onderzoekers", state: "up" },
  { id: "github", name: "GitHub", description: "Openbare profielen van ontwikkelaars", state: "down" },
];

// Beheer (#162). Zoekmethoden en hun status staan hierboven (testSearchMethods).
export const testHealth: Health = {
  checks: [
    { id: "api", name: "Backend / API", state: "up" },
    { id: "database", name: "Database", state: "up" },
    { id: "ai-model", name: "AI-model (Ollama)", state: "up" },
  ],
};

// Zoals in de wireframe: de laatste week zakt onder de norm, net na een nieuwe modelversie.
// 8 weken, zoals de backend stuurt (docs/backend-contract.md, endpoint 8); het scherm toont er standaard 4.
export const testModelQuality: ModelQualityWeek[] = [
  { week: "2026-W38", reviewedCount: 38, approvedCount: 29, averageScore: 79, modelVersion: "model-2026-09" },
  { week: "2026-W39", reviewedCount: 45, approvedCount: 34, averageScore: 78, modelVersion: "model-2026-09" },
  { week: "2026-W40", reviewedCount: 47, approvedCount: 35, averageScore: 77, modelVersion: "model-2026-10" },
  { week: "2026-W41", reviewedCount: 50, approvedCount: 36, averageScore: 78, modelVersion: "model-2026-10" },
  { week: "2026-W42", reviewedCount: 41, approvedCount: 29, averageScore: 77, modelVersion: "model-2026-10" },
  { week: "2026-W43", reviewedCount: 50, approvedCount: 37, averageScore: 79, modelVersion: "model-2026-10" },
  { week: "2026-W44", reviewedCount: 44, approvedCount: 32, averageScore: 76, modelVersion: "model-2026-10" },
  { week: "2026-W45", reviewedCount: 50, approvedCount: 29, averageScore: 66, modelVersion: "model-2026-11" },
];

// Zonder persoonsgegevens: alleen melding en correlationId. 7 fouten: het scherm toont er standaard 5.
export const testErrorLog: ErrorLogEntry[] = [
  { id: "fout-007", occurredAt: "2026-11-04T08:12:00Z", message: "Zoekmethode niet bereikbaar: GitHub", correlationId: "3f9a-7b21-2c2" },
  { id: "fout-006", occurredAt: "2026-11-04T08:11:00Z", message: "Zoekmethode niet bereikbaar: GitHub", correlationId: "3f9a-7b21-1c2" },
  { id: "fout-005", occurredAt: "2026-11-04T08:10:00Z", message: "Zoekmethode niet bereikbaar: GitHub", correlationId: "3f9a-7b21-0c2" },
  { id: "fout-004", occurredAt: "2026-11-03T16:45:00Z", message: "AI-model gaf geen antwoord binnen 60 seconden", correlationId: "8c1d-44e0-9a7" },
  { id: "fout-003", occurredAt: "2026-11-03T11:02:00Z", message: "Zoekmethode niet bereikbaar: ORCID", correlationId: "51be-0f3a-6d4" },
  { id: "fout-002", occurredAt: "2026-11-02T09:30:00Z", message: "Bestand kon niet worden gelezen (geen tekst gevonden)", correlationId: "a7e2-93c5-118" },
  { id: "fout-001", occurredAt: "2026-11-01T14:15:00Z", message: "Database niet bereikbaar", correlationId: "0d6f-2b88-c31" },
];

/** Moment een aantal dagen geleden, zodat "de laatste 4 weken" in `dev:mock` altijd hetzelfde uitvalt. */
function daysAgo(days: number) {
  return new Date(Date.now() - days * DAY_MS).toISOString();
}

// Verzonnen medewerkers (domein example.org). Geen gegevens van kandidaten.
// De oudste valt buiten de laatste 4 weken: die zie je pas na "Toon meer".
export const testExportLog: ExportLogEntry[] = [
  { id: "export-003", exportedAt: daysAgo(1), userEmail: "recruiter@example.org", searchId: "zoek-001", vacancyTitle: "Inspecteur voedselveiligheid", candidateCount: 4 },
  { id: "export-002", exportedAt: daysAgo(5), userEmail: "hr-medewerker@example.org", searchId: "zoek-000", vacancyTitle: "Toezichthouder slachthuizen", candidateCount: 2 },
  { id: "export-001", exportedAt: daysAgo(40), userEmail: "recruiter@example.org", searchId: "zoek-004", vacancyTitle: "Dierenarts toezicht", candidateCount: 3 },
];
