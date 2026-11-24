// ⚠️ AANNAME – tijdelijke types tot de OpenAPI-spec van de backend er is (#164, Issam).
// Het hele contract (routes, voorbeelden, foutcodes) staat voor de backend in docs/backend-contract.md.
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
  /** Zoekgebied uit scherm 3. De backend stuurt het mee (contract, antwoord 10-11-2026); optioneel voor oudere testdata. */
  region?: SearchRegion;
};

/** Zoekgebied (#158): alleen Nederland, of de hele EU (mensen die voor de baan naar Nederland kunnen verhuizen). */
export type SearchRegion = "nl" | "eu";

/**
 * Een zoekmethode van de backend, bijv. een bron-API, scraper of AI-zoekmethode (GET /search-methods).
 * De lijst komt uit de backend, zodat er methoden bij kunnen komen zonder de frontend aan te passen.
 */
export type SearchMethod = {
  id: string;
  name: string;
  description?: string;
  state: HealthState;
};

/** De vacature: geplakte tekst, een link naar de vacature of een bestand (pdf/docx). */
export type VacancyInput = { type: "text"; text: string } | { type: "url"; url: string } | { type: "file"; file: File };

/** Wat de recruiter invult op scherm 3. Gaat als multipart/form-data naar POST /searches (zie api/endpoints.ts). */
export type NewSearchRequest = {
  vacancy: VacancyInput;
  region: SearchRegion;
  methodIds: string[];
};

/** Antwoord van POST /searches: 202 Accepted met het id. Scherm 4 pollt daarna de status. */
export type CreatedSearch = {
  id: string;
};

/** Werkt een onderdeel, of is er een storing? */
export type HealthState = "up" | "down";

/** Eén onderdeel uit GET /health: de API, de database of het AI-model (Ollama). Zoekmethoden staan in GET /search-methods. */
export type HealthCheck = {
  id: string;
  /** Naam voor de beheerder, van de backend. Zo kan er een bron bij komen zonder de frontend aan te passen. */
  name: string;
  state: HealthState;
};

/** Antwoord van GET /health (scherm 8). Ook bij een storing 200, met de storing in `state`. */
export type Health = {
  checks: HealthCheck[];
};

/**
 * Eén week uit GET /admin/model-quality (scherm 8, modeldrift).
 * Telt de besluiten van recruiters (PATCH /candidates/{id}) op het moment van besluiten:
 * afgewezen kandidaten worden direct verwijderd, dus achteraf tellen kan niet.
 */
export type ModelQualityWeek = {
  /** ISO-week, bijv. "2026-W45". */
  week: string;
  /** Kandidaten waarover een recruiter deze week besliste (goedgekeurd + afgewezen). */
  reviewedCount: number;
  approvedCount: number;
  /** Gemiddelde matchscore (0–100) van de kandidaten die de AI deze week voorstelde; null als er geen waren. */
  averageScore: number | null;
  /** Het AI-model dat deze week de kandidaten voorstelde. Een nieuw model verklaart vaak een daling. */
  modelVersion: string;
};

/** Eén fout uit GET /admin/errors. Zonder persoonsgegevens: alleen wat er misging en de correlationId. */
export type ErrorLogEntry = {
  id: string;
  occurredAt: string; // ISO 8601
  /** Korte omschrijving voor de beheerder, bijv. "Zoekmethode niet bereikbaar: GitHub". */
  message: string;
  correlationId: string;
};

/** Eén export uit GET /admin/exports (AVG: wie heeft welke kandidatenlijst meegenomen). Geen gegevens van kandidaten. */
export type ExportLogEntry = {
  id: string;
  exportedAt: string; // ISO 8601
  /** De medewerker die de export maakte. */
  userEmail: string;
  searchId: string;
  vacancyTitle: string;
  /** Aantal (goedgekeurde) kandidaten in de export. */
  candidateCount: number;
};

// ── Scherm 4 t/m 7 (Joran: #159, #160, #161, #163). Elk scherm zet hier zijn eigen types bij. ──
// ⚠️ AANNAME, net als de rest van dit bestand: afstemmen met Issam (#164) en vastleggen in docs/backend-contract.md.

/** Voortgang van één zoekmethode binnen een zoekopdracht (scherm 4). */
export type SourceProgress = {
  /** Het `id` van de zoekmethode uit GET /search-methods. Zo is er één lijst met bronnen (advies Levi, 04-11-2026). */
  methodId: string;
  /** Naam voor de gebruiker, van de backend (bijv. "ORCID"). */
  name: string;
  status: ProgressStatus;
  candidateCount: number;
  /** Korte uitleg bij een fout, in het Nederlands en zonder persoonsgegevens. */
  message?: string;
};

/** Status en resultaten van één zoekopdracht (GET /searches/{id}, scherm 4). */
export type Search = SearchSummary & {
  sources: SourceProgress[];
};

/** Besluit van de recruiter. De app neemt dit besluit nooit zelf (AGENTS.md §3). */
export type Decision = "open" | "approved" | "rejected";

/** Hoe goed een kandidaat aan een harde eis voldoet. */
export type RequirementStatus = "met" | "partial" | "unknown" | "not_met";

/** Een bron bij een kandidaat: het profiel of de publicatie waar een bewering vandaan komt. */
export type SourceRef = {
  id: string;
  /** Het `id` van de zoekmethode uit GET /search-methods. */
  methodId: string;
  /** Wat de recruiter ziet, bijv. "ORCID-profiel". */
  label: string;
  /** Komt van buiten: altijd via SourceLink (lib/safe-url) tonen. */
  url: string;
};

export type Requirement = {
  id: string;
  /** De eis uit de vacature, bijv. "Minstens 3 jaar ervaring met inspecties". */
  label: string;
  status: RequirementStatus;
  /** Uitleg van het taalmodel: altijd met AI-label tonen. */
  explanation: string;
  /** Verwijst naar een SourceRef.id: elke bewering heeft een bron. */
  sourceId: string | null;
};

/**
 * Een voorgestelde kandidaat (scherm 5 en 6).
 * De AI-velden (`score`, `explanation`, `summary`, `requirements`, `mailDraft`) mogen `null` zijn: in het plan van de
 * zoekbackend (docs/plannen/issam-zoekbackend.md, besluit 1) vult de backend ze pas als de AI-dienst er is (#167).
 */
export type Candidate = {
  id: string;
  searchId: string;
  /** Naam zoals op het openbare profiel. In testdata altijd verzonnen. */
  name: string;
  /** Functie en werkgever, bijv. "Inspecteur bij Provincie Voorbeeld". */
  headline: string;
  country: string;
  /** Plaats of regio zoals op het profiel, bijv. "Gent, België". Leeg als de bron het niet noemt. */
  location: string;
  /**
   * Overige gegevens van de bron met een Nederlands label, bijv. { "Opleiding": "…", "Eerdere functies": "…" }.
   * Komt van buiten: altijd als platte tekst tonen. Geen AI-tekst.
   */
  details: Record<string, string>;
  /** Matchscore 0–100, door AI gemaakt. */
  score: number | null;
  decision: Decision;
  /** Waarom voorgesteld, door AI gemaakt. */
  explanation: string | null;
  /** Samenvatting van het profiel, door AI gemaakt. */
  summary: string | null;
  /** Profieltekst van de bron, ongewijzigd. Kan van alles bevatten: altijd SafeText. */
  profileText: string;
  requirements: Requirement[] | null;
  sources: SourceRef[];
  /** Mailvoorstel. Eerst door AI gemaakt; de recruiter kan het aanpassen. */
  mailDraft: string | null;
  mailDraftEditedByUser: boolean;
  // Bewust geen e-mailadres: niet nodig voor de PoC (featurekaart 6, dataminimalisatie).
};

/** Body van PATCH /candidates/{id}: een besluit, een aangepaste mail, of allebei. */
export type CandidateUpdate = {
  decision?: Exclude<Decision, "open">;
  mailDraft?: string;
};

/** Eén kandidaat in de export (scherm 7). De backend stuurt alleen goedgekeurde kandidaten. */
export type ExportCandidate = Pick<
  Candidate,
  "id" | "name" | "headline" | "country" | "score" | "explanation" | "requirements" | "sources" | "decision"
>;

/** Antwoord van GET /searches/{id}/export: alleen data. De frontend maakt het Word-bestand (teambesluit 27-10-2026). */
export type ExportData = {
  searchId: string;
  vacancyTitle: string;
  generatedAt: string; // ISO 8601
  candidates: ExportCandidate[];
};
