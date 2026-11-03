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

/** Status van een zoekopdracht: bezig, klaar of fout. Zelfde namen als in het plan van scherm 4 (Joran). */
export type ProgressStatus = "running" | "done" | "failed";

/** Eén zoekopdracht in het overzicht (GET /searches, scherm 2). De backend geeft alleen die van de ingelogde gebruiker. */
export type SearchSummary = {
  id: string;
  vacancyTitle: string;
  status: ProgressStatus;
  candidateCount: number;
  createdAt: string; // ISO 8601
  /** Na deze datum verwijdert de backend de zoekopdracht (max. 30 dagen, AOE §5.2). */
  expiresAt: string; // ISO 8601
};
