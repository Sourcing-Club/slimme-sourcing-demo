// ⚠️ AANNAME – tijdelijke types tot de OpenAPI-spec van de backend er is (#164, Issam).
// Zodra de spec er is: genereer de types met openapi-typescript en verwijder dit bestand.
// Alleen wat een scherm al gebruikt. JSON van de API is camelCase (AGENTS.md §5).

/** Fout volgens RFC 9457 (application/problem+json), met correlationId (AGENTS.md §5). */
export type ProblemDetails = {
  type?: string;
  title?: string;
  status?: number;
  detail?: string;
  instance?: string;
  correlationId?: string;
};

/** Rollen uit featurekaart 1. De beheerder mag ook naar scherm 8. */
export type UserRole = "recruiter" | "admin";

/** De ingelogde gebruiker (GET /auth/me). Alleen wat de interface nodig heeft. Afgesproken in #156. */
export type User = {
  id: string;
  email: string;
  role: UserRole;
};

/** Body van POST /auth/login. */
export type LoginRequest = {
  email: string;
  password: string;
};
