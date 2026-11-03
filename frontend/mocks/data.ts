import type { SearchMethod, User } from "@/api/types";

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

// Zoekmethoden van de nep-backend (#158). Geen persoonsgegevens; de echte lijst komt uit de backend.
export const testSearchMethods: SearchMethod[] = [
  { id: "orcid", name: "ORCID", description: "Openbare profielen van onderzoekers" },
  { id: "github", name: "GitHub", description: "Openbare profielen van ontwikkelaars" },
];
