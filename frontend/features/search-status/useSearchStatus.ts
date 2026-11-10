import { useQuery } from "@tanstack/react-query";
import { getSearch } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";

/** Niet sneller dan nodig (featurekaart scherm 4: elke 2–3 s). Zelfde tempo als het overzicht (scherm 2). */
export const POLL_INTERVAL_MS = 3_000;

/**
 * Status van één zoekopdracht (GET /searches/{id}). Vraagt de status opnieuw op zolang de zoekopdracht bezig is.
 * - Stopt vanzelf bij "done" of "failed".
 * - Stopt na een fout: elke mislukte poll gaf anders een nieuwe melding. De recruiter kiest zelf "Opnieuw proberen".
 * - Bij een verborgen tabblad pauzeert TanStack Query het pollen zelf (refetchIntervalInBackground staat uit).
 */
export function useSearchStatus(searchId: string) {
  return useQuery({
    queryKey: queryKeys.search(searchId),
    queryFn: ({ signal }) => getSearch(searchId, signal),
    refetchInterval: (query) => (!query.state.error && query.state.data?.status === "running" ? POLL_INTERVAL_MS : false),
  });
}
