import { MutationCache, QueryCache, QueryClient, type QueryKey } from "@tanstack/react-query";
import { useUserStore } from "@/auth/user-store";
import { isApiError } from "./client";
import { queryKeys } from "./query-keys";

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
  // 401 = sessie verlopen (max. 8 uur). Gebruiker vergeten; AuthGuard stuurt dan door naar /login.
  const onUnauthorized = (error: unknown, failedQueryKey?: QueryKey) => {
    if (!isApiError(error) || error.status !== 401) return;
    useUserStore.getState().clearUser();
    // Oude sessiecontrole weggooien, zodat AuthGuard opnieuw vraagt wie er is ingelogd.
    // Niet als die controle zelf de 401 gaf: dan vraagt AuthGuard het eindeloos opnieuw.
    if (failedQueryKey?.[0] !== queryKeys.currentUser[0]) {
      queryClient.removeQueries({ queryKey: queryKeys.currentUser });
    }
  };

  const queryClient = new QueryClient({
    queryCache: new QueryCache({ onError: (error, query) => onUnauthorized(error, query.queryKey) }),
    mutationCache: new MutationCache({ onError: (error) => onUnauthorized(error) }),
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
  return queryClient;
}
