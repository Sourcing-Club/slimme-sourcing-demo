import { renderHook, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import type { ReactNode } from "react";
import { QueryClientProvider } from "@tanstack/react-query";
import { makeTestQueryClient } from "@/test/render";
import { queryKeys } from "@/api/query-keys";
import { candidates as fixtureCandidates } from "@/mocks/data";
import { server } from "@/mocks/server";
import { useDecision } from "./useDecision";

const SEARCH_ID = "zoek-test";
// Bestaande fixture-id (moet in de nep-backend bestaan, de echte PATCH-route zoekt erop).
const candidate = { ...fixtureCandidates[0], decision: "open" as const };

function setup() {
  const queryClient = makeTestQueryClient();
  queryClient.setQueryData(queryKeys.candidates.list(SEARCH_ID), [candidate]);
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
  const { result } = renderHook(() => useDecision(SEARCH_ID), { wrapper });
  return { result, queryClient };
}

describe("useDecision", () => {
  it("werkt de kandidaat in de lijst direct (optimistic) bij bij goedkeuren", async () => {
    const { result, queryClient } = setup();

    result.current.mutate({ candidateId: candidate.id, update: { decision: "approved" } });

    // Optimistic: de cache wordt al bijgewerkt in `onMutate`, vóór het antwoord van de (nep-)server.
    await waitFor(() => {
      const list = queryClient.getQueryData<typeof candidate[]>(queryKeys.candidates.list(SEARCH_ID));
      expect(list?.[0].decision).toBe("approved");
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
  });

  it("verwijdert de kandidaat direct uit de lijst bij afwijzen", async () => {
    const { result, queryClient } = setup();

    result.current.mutate({ candidateId: candidate.id, update: { decision: "rejected" } });

    await waitFor(() => {
      const list = queryClient.getQueryData<typeof candidate[]>(queryKeys.candidates.list(SEARCH_ID));
      expect(list).toHaveLength(0);
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
  });

  it("draait de wijziging terug als de (nep-)server een fout geeft", async () => {
    server.use(
      http.patch("*/api/v1/candidates/:candidateId", () =>
        HttpResponse.json(
          { type: "about:blank", title: "Er ging iets mis", status: 500, correlationId: "test-0001" },
          { status: 500, headers: { "Content-Type": "application/problem+json" } },
        ),
      ),
    );
    const { result, queryClient } = setup();

    result.current.mutate({ candidateId: candidate.id, update: { decision: "approved" } });
    await waitFor(() => expect(result.current.isError).toBe(true));

    const list = queryClient.getQueryData<typeof candidate[]>(queryKeys.candidates.list(SEARCH_ID));
    expect(list?.[0].decision).toBe("open");
  });
});
