import type { ReactNode } from "react";
import { QueryClientProvider } from "@tanstack/react-query";
import { act, renderHook, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { queryKeys } from "@/api/query-keys";
import type { Candidate } from "@/api/types";
import { SEARCH_ID_WITH_CANDIDATES, testCandidates } from "@/mocks/data";
import { server } from "@/mocks/server";
import { makeTestQueryClient } from "@/test/render";
import { useDecision, useDecisionStates } from "./useDecision";

const SEARCH_ID = SEARCH_ID_WITH_CANDIDATES;
// Een kandidaat die in de nep-backend bestaat: de PATCH-route zoekt op dit id.
const candidate = testCandidates[0];
const other = testCandidates[1];

function setup() {
  const queryClient = makeTestQueryClient();
  queryClient.setQueryData(queryKeys.candidates(SEARCH_ID), [candidate, other]);
  queryClient.setQueryData(queryKeys.candidate(candidate.id), candidate);
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
  const { result: hooks } = renderHook(
    () => ({ decide: useDecision(SEARCH_ID), states: useDecisionStates(SEARCH_ID) }),
    { wrapper },
  );
  // `result.current` is de mutation (zoals renderHook(() => useDecision(...)) hem zou geven); `states()` de stand per kandidaat.
  const result = {
    get current() {
      return hooks.current.decide;
    },
  };
  const states = () => hooks.current.states;
  const list = () => queryClient.getQueryData<Candidate[]>(queryKeys.candidates(SEARCH_ID));
  const detail = () => queryClient.getQueryData<Candidate>(queryKeys.candidate(candidate.id));
  return { result, states, list, detail, queryClient };
}

function failPatch() {
  server.use(
    http.patch("*/api/v1/candidates/:candidateId", () =>
      HttpResponse.json(
        { type: "about:blank", title: "Er ging iets mis", status: 500, correlationId: "test-0001" },
        { status: 500, headers: { "Content-Type": "application/problem+json" } },
      ),
    ),
  );
}

describe("useDecision", () => {
  it("zet de kandidaat direct op goedgekeurd, vóór het antwoord van de server (optimistic)", async () => {
    // De server antwoordt pas als de test dat zegt. Zo zien we zeker de optimistische stand.
    let answer: () => void = () => {};
    const waiting = new Promise<void>((resolve) => (answer = resolve));
    server.use(
      http.patch("*/api/v1/candidates/:candidateId", async () => {
        await waiting;
        return HttpResponse.json({ ...candidate, decision: "approved" });
      }),
    );
    const { result, list, detail } = setup();

    act(() => result.current.mutate({ candidateId: candidate.id, update: { decision: "approved" } }));

    await waitFor(() => expect(list()?.[0].decision).toBe("approved"));
    expect(detail()?.decision).toBe("approved");
    expect(result.current.isSuccess).toBe(false); // de server heeft nog niet geantwoord
    expect(list()?.[1].decision).toBe("open"); // de andere kandidaat blijft zoals hij was

    answer();
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
  });

  it("haalt een afgewezen kandidaat direct uit de lijst en laat de andere staan", async () => {
    const { result, list } = setup();

    act(() => result.current.mutate({ candidateId: candidate.id, update: { decision: "rejected" } }));

    await waitFor(() => expect(list()?.map((c) => c.id)).toEqual([other.id]));
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
  });

  it("draait goedkeuren terug in de lijst en bij de kandidaat als de server een fout geeft", async () => {
    failPatch();
    const { result, list, detail } = setup();

    act(() => result.current.mutate({ candidateId: candidate.id, update: { decision: "approved" } }));
    await waitFor(() => expect(result.current.isError).toBe(true));

    expect(list()?.[0].decision).toBe("open");
    expect(detail()?.decision).toBe("open");
  });

  it("zet een afgewezen kandidaat terug in de lijst als de server een fout geeft", async () => {
    failPatch();
    const { result, list } = setup();

    act(() => result.current.mutate({ candidateId: candidate.id, update: { decision: "rejected" } }));
    await waitFor(() => expect(result.current.isError).toBe(true));

    expect(list()?.map((c) => c.id)).toEqual([candidate.id, other.id]);
  });

  it("slaat een aangepaste mail op zonder het besluit te veranderen", async () => {
    const { result, list, detail } = setup();

    act(() => result.current.mutate({ candidateId: candidate.id, update: { mailDraft: "Nieuwe tekst" } }));
    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(list()?.[0].mailDraft).toBe("Nieuwe tekst");
    expect(list()?.[0].decision).toBe("open");
    expect(detail()?.mailDraftEditedByUser).toBe(true); // komt uit het antwoord van de server
  });

  it("laat het overzicht en de status van de zoekopdracht opnieuw ophalen na afwijzen (het aantal kandidaten daalt)", async () => {
    const { result, queryClient } = setup();
    queryClient.setQueryData(queryKeys.searches, []);
    queryClient.setQueryData(queryKeys.search(SEARCH_ID), { id: SEARCH_ID });

    act(() => result.current.mutate({ candidateId: candidate.id, update: { decision: "rejected" } }));
    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(queryClient.getQueryState(queryKeys.searches)?.isInvalidated).toBe(true);
    expect(queryClient.getQueryState(queryKeys.search(SEARCH_ID))?.isInvalidated).toBe(true);
  });

  it("laat het overzicht staan na goedkeuren: het aantal kandidaten verandert dan niet", async () => {
    const { result, queryClient } = setup();
    queryClient.setQueryData(queryKeys.searches, []);

    act(() => result.current.mutate({ candidateId: candidate.id, update: { decision: "approved" } }));
    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(queryClient.getQueryState(queryKeys.searches)?.isInvalidated).toBe(false);
  });
});

describe("useDecisionStates", () => {
  it("geeft per kandidaat het laatste besluit: eerst bezig, daarna klaar", async () => {
    let answer: () => void = () => {};
    const waiting = new Promise<void>((resolve) => (answer = resolve));
    server.use(
      http.patch("*/api/v1/candidates/:candidateId", async () => {
        await waiting;
        return HttpResponse.json({ ...candidate, decision: "approved" });
      }),
    );
    const { result, states } = setup();

    act(() => result.current.mutate({ candidateId: candidate.id, update: { decision: "approved" } }));
    await waitFor(() => expect(states().get(candidate.id)?.status).toBe("pending"));
    expect(states().has(other.id)).toBe(false);

    answer();
    await waitFor(() => expect(states().get(candidate.id)?.status).toBe("success"));
  });

  it("onthoudt een mislukt besluit met de fout, zodat een kaart die terugkomt de fout kan tonen", async () => {
    failPatch();
    const { result, states } = setup();

    act(() => result.current.mutate({ candidateId: candidate.id, update: { decision: "rejected" } }));

    await waitFor(() => expect(states().get(candidate.id)?.status).toBe("error"));
    expect(states().get(candidate.id)?.error).toMatchObject({ title: "Er ging iets mis", correlationId: "test-0001" });
  });

  it("telt een opgeslagen mail niet als besluit", async () => {
    const { result, states } = setup();

    act(() => result.current.mutate({ candidateId: candidate.id, update: { mailDraft: "Nieuwe tekst" } }));
    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    expect(states().has(candidate.id)).toBe(false);
  });
});
