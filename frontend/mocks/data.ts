import type { Health, User } from "@/api/types";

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
