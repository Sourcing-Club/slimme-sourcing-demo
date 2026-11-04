import type { ProblemDetails } from "./types";

/** Alle backend-routes staan onder /api/v1 (AGENTS.md §5). */
export const API_PREFIX = "/api/v1";

/**
 * Fout van de API, met de velden uit problem+json.
 * `status` is 0 als de server niet bereikbaar was.
 */
export class ApiError extends Error {
  readonly status: number;
  readonly title: string;
  readonly detail?: string;
  readonly correlationId?: string;
  readonly type?: string;

  constructor(init: { status: number; title: string; detail?: string; correlationId?: string; type?: string }) {
    super(init.title);
    this.name = "ApiError";
    this.status = init.status;
    this.title = init.title;
    this.detail = init.detail;
    this.correlationId = init.correlationId;
    this.type = init.type;
  }
}

export function isApiError(error: unknown): error is ApiError {
  return error instanceof ApiError;
}

type RequestOptions = {
  method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE";
  body?: unknown;
  signal?: AbortSignal;
};

// In de browser praten we met dezelfde origin (cookie met de sessie gaat vanzelf mee).
// Buiten de browser (tests zonder jsdom, server) is er geen origin; dan een vaste basis.
function toUrl(path: string): string {
  const origin = typeof window !== "undefined" ? window.location.origin : "http://localhost";
  return new URL(`${API_PREFIX}${path}`, origin).toString();
}

/** Teksten voor de gebruiker (B1). Geen technische details in de interface. */
const FALLBACK_TITLES: Record<number, string> = {
  0: "Geen verbinding met de server",
  400: "De gegevens kloppen niet",
  401: "Je bent niet (meer) ingelogd",
  403: "Je hebt geen toegang tot deze gegevens",
  404: "Niet gevonden",
  409: "Dit is al door iemand anders aangepast",
  422: "De gegevens kloppen niet",
  500: "Er ging iets mis op de server",
  503: "De dienst is tijdelijk niet beschikbaar",
};

function fallbackTitle(status: number): string {
  return FALLBACK_TITLES[status] ?? (status >= 500 ? FALLBACK_TITLES[500] : "Er ging iets mis");
}

async function readProblem(response: Response): Promise<ProblemDetails | null> {
  const contentType = response.headers.get("content-type") ?? "";
  if (!contentType.includes("json")) return null;
  try {
    const body: unknown = await response.json();
    return body && typeof body === "object" ? (body as ProblemDetails) : null;
  } catch {
    return null;
  }
}

async function toApiError(response: Response): Promise<ApiError> {
  const problem = await readProblem(response);
  const correlationId =
    (typeof problem?.correlationId === "string" ? problem.correlationId : undefined) ??
    response.headers.get("x-correlation-id") ??
    undefined;

  return new ApiError({
    status: response.status,
    // De titel van de backend is voor mensen bedoeld; anders een vaste Nederlandse tekst.
    title: typeof problem?.title === "string" && problem.title ? problem.title : fallbackTitle(response.status),
    detail: typeof problem?.detail === "string" ? problem.detail : undefined,
    correlationId,
    type: typeof problem?.type === "string" ? problem.type : undefined,
  });
}

/**
 * Roept de backend aan en geeft de JSON terug.
 * Gooit een ApiError bij een fout (ook bij geen verbinding). Logt niets: er kunnen persoonsgegevens in zitten.
 */
export async function apiFetch<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, signal } = options;
  const headers: Record<string, string> = { Accept: "application/json, application/problem+json" };
  // FormData (met een bestand) gaat als multipart; de browser zet zelf de Content-Type met de boundary.
  const isFormData = body instanceof FormData;
  if (body !== undefined && !isFormData) headers["Content-Type"] = "application/json";

  let response: Response;
  try {
    response = await fetch(toUrl(path), {
      method,
      headers,
      body: body === undefined ? undefined : isFormData ? body : JSON.stringify(body),
      credentials: "same-origin",
      signal,
    });
  } catch (error) {
    // Afgebroken door TanStack Query (bijv. scherm verlaten): geen fout voor de gebruiker.
    // Niet op `instanceof DOMException` vertrouwen: die klasse verschilt per omgeving.
    if (signal?.aborted || (error as { name?: unknown } | null)?.name === "AbortError") throw error;
    throw new ApiError({ status: 0, title: fallbackTitle(0) });
  }

  if (!response.ok) throw await toApiError(response);
  if (response.status === 204) return undefined as T;

  const text = await response.text();
  return (text ? JSON.parse(text) : undefined) as T;
}

/** Props voor <ErrorMessage> uit een onbekende fout. */
export function toErrorMessageProps(error: unknown, fallback = "Er ging iets mis") {
  if (isApiError(error)) {
    return { title: error.title, detail: error.detail, correlationId: error.correlationId };
  }
  return { title: fallback };
}
