// ⚠️ AANNAME – tijdelijke types tot de OpenAPI-spec van de backend er is (#164, Issam).
// Gebaseerd op 01-projectcontext.md §5–6 (AOE §5.2–5.3) en de featurekaarten 4–7.
// Zodra de spec er is: genereer de types met openapi-typescript en verwijder dit bestand.
// JSON van de API is camelCase (AGENTS.md §5).

/** Bronnen die de PoC doorzoekt (AOE §4.3 v1.7). */
export type SourceName = "orcid" | "linkedin";

/** Status van een zoekopdracht of van één bron. */
export type ProgressStatus = "running" | "done" | "failed";

/** Zoekgebied dat de recruiter kiest op scherm 3. */
export type SearchRegion = "nl" | "eu";

export type SourceProgress = {
  source: SourceName;
  status: ProgressStatus;
  candidateCount: number;
  /** Korte uitleg bij een fout, zonder persoonsgegevens. */
  message?: string;
};

/** Eén regel in het overzicht van zoekopdrachten (scherm 2). */
export type SearchSummary = {
  id: string;
  vacancyTitle: string;
  region: SearchRegion;
  status: ProgressStatus;
  candidateCount: number;
  createdAt: string; // ISO 8601
  /** Na deze datum wordt de zoekopdracht verwijderd (max. 30 dagen). */
  expiresAt: string; // ISO 8601
};

/** Status en resultaten van één zoekopdracht (scherm 4). */
export type Search = SearchSummary & {
  sources: SourceProgress[];
};

/** Besluit van de recruiter. De app neemt dit besluit nooit zelf (AGENTS.md §3). */
export type Decision = "open" | "approved" | "rejected";

/** Hoe goed een kandidaat aan een harde eis voldoet. */
export type RequirementStatus = "met" | "partial" | "unknown" | "not_met";

export type SourceRef = {
  id: string;
  source: SourceName;
  /** Wat de recruiter ziet, bijv. "ORCID-profiel". */
  label: string;
  /** Komt van buiten: altijd via toSafeHttpsUrl / SourceLink tonen. */
  url: string;
};

export type Requirement = {
  id: string;
  /** De eis uit de vacature, bijv. "BIG-registratie dierenarts". */
  label: string;
  status: RequirementStatus;
  /** Uitleg van het taalmodel → altijd met AI-label tonen. */
  explanation: string;
  /** Verwijst naar een SourceRef.id: elke bewering heeft een bron. */
  sourceId: string | null;
};

export type Candidate = {
  id: string;
  searchId: string;
  /** Naam zoals op het openbare profiel. In testdata altijd verzonnen. */
  name: string;
  headline: string;
  country: string;
  /** Matchscore 0–100. */
  score: number;
  decision: Decision;
  /** Waarom voorgesteld – door AI gemaakt. */
  explanation: string;
  /** Samenvatting van het profiel – door AI gemaakt. */
  summary: string;
  /** Profieltekst van de bron, ongewijzigd. Kan van alles bevatten: altijd SafeText. */
  profileText: string;
  requirements: Requirement[];
  sources: SourceRef[];
  /** Mailvoorstel. Eerst door AI gemaakt; na aanpassen door de recruiter niet meer. */
  mailDraft: string;
  mailDraftEditedByUser: boolean;
  // Bewust geen e-mailadres: niet nodig voor de PoC (featurekaart 6, dataminimalisatie).
};

/** Body van PATCH /candidates/{id}. */
export type CandidateUpdate = {
  decision?: Exclude<Decision, "open">;
  mailDraft?: string;
};

/** Eén kandidaat in de export (scherm 7). Alleen goedgekeurde kandidaten. */
export type ExportCandidate = Pick<
  Candidate,
  "id" | "name" | "headline" | "country" | "score" | "explanation" | "requirements" | "sources" | "decision"
>;

/** Antwoord van GET /searches/{id}/export: data, de frontend maakt het Word-bestand. */
export type ExportData = {
  searchId: string;
  vacancyTitle: string;
  generatedAt: string; // ISO 8601
  candidates: ExportCandidate[];
};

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

/** De ingelogde gebruiker (GET /auth/me). Alleen wat de interface nodig heeft. */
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
