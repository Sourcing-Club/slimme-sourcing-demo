import { QueryClient } from "@tanstack/react-query";
import { isApiError } from "./client";

const MAX_RETRIES = 2;

/**
 * Opnieuw proberen heeft alleen zin bij een netwerkfout of een fout van de server (5xx).
 * Bij 4xx (niet ingelogd, niet gevonden, ongeldige invoer) verandert een herhaling niets.
 */
export function shouldRetry(failureCount: number, error: unknown): boolean {
  if (failureCount >= MAX_RETRIES) return false;
  if (isApiError(error)) return error.status === 0 || error.status >= 500;
  return false;
}

export function makeQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 30_000,
        retry: shouldRetry,
        // Niet bij elke focus opnieuw laden: de recruiter is vaak aan het lezen.
        refetchOnWindowFocus: false,
      },
      mutations: {
        // Een besluit nooit stilletjes opnieuw versturen.
        retry: false,
      },
    },
  });
}
