import { useMemo } from "react";
import { useMutation, useMutationState, useQueryClient } from "@tanstack/react-query";
import { updateCandidate } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";
import type { Candidate, CandidateUpdate } from "@/api/types";

type DecisionVariables = {
  candidateId: string;
  update: CandidateUpdate;
};

type DecisionContext = {
  candidateId: string;
  previousList: Candidate[] | undefined;
  previousDetail: Candidate | undefined;
};

/** Alle wijzigingen aan kandidaten van één zoekopdracht (besluit en mail). Zo vindt `useDecisionStates` ze terug. */
export function candidateUpdateKey(searchId: string) {
  return ["candidates", "update", searchId] as const;
}

/**
 * Besluit (goedkeuren/afwijzen) of mailvoorstel opslaan: PATCH /candidates/{id}.
 * Plan (docs/plannen/joran-scherm-4-7.md §3): optimistic update, bij een fout teruggedraaid.
 * Een afgewezen kandidaat verdwijnt direct uit de lijst (de backend verwijdert hem, AOE §5.3).
 * Scherm 5 en scherm 6 gebruiken allebei deze hook, zodat een besluit overal hetzelfde werkt.
 */
export function useDecision(searchId: string) {
  const queryClient = useQueryClient();
  const listKey = queryKeys.candidates(searchId);

  return useMutation<Candidate, unknown, DecisionVariables, DecisionContext>({
    mutationKey: candidateUpdateKey(searchId),
    mutationFn: ({ candidateId, update }) => updateCandidate(candidateId, update),

    onMutate: async ({ candidateId, update }) => {
      const detailKey = queryKeys.candidate(candidateId);
      // Een lopende GET mag het optimistische resultaat niet overschrijven.
      await Promise.all([
        queryClient.cancelQueries({ queryKey: listKey }),
        queryClient.cancelQueries({ queryKey: detailKey }),
      ]);
      const previousList = queryClient.getQueryData<Candidate[]>(listKey);
      const previousDetail = queryClient.getQueryData<Candidate>(detailKey);

      queryClient.setQueryData<Candidate[]>(listKey, (candidates) => {
        if (!candidates) return candidates;
        if (update.decision === "rejected") return candidates.filter((candidate) => candidate.id !== candidateId);
        return candidates.map((candidate) => (candidate.id === candidateId ? { ...candidate, ...update } : candidate));
      });
      queryClient.setQueryData<Candidate>(detailKey, (candidate) => (candidate ? { ...candidate, ...update } : candidate));

      return { candidateId, previousList, previousDetail };
    },

    onError: (_error, _variables, context) => {
      if (!context) return;
      queryClient.setQueryData(listKey, context.previousList);
      queryClient.setQueryData(queryKeys.candidate(context.candidateId), context.previousDetail);
    },

    onSuccess: (candidate, { candidateId, update }) => {
      // Het antwoord van de backend is leidend (bijv. `mailDraftEditedByUser`).
      queryClient.setQueryData(queryKeys.candidate(candidateId), candidate);
      // Afwijzen verwijdert de kandidaat: de backend telt het aantal kandidaten van de zoekopdracht omlaag.
      // Overzicht (scherm 2) en status (scherm 4) halen het opnieuw op ("searches" is het begin van beide keys).
      if (update.decision === "rejected") void queryClient.invalidateQueries({ queryKey: queryKeys.searches });
    },
  });
}

/** Stand van het laatste besluit over één kandidaat. */
export type DecisionState = {
  status: "idle" | "pending" | "success" | "error";
  error: unknown;
};

/**
 * Het laatste besluit per kandidaat, uit de mutation-cache van TanStack Query (alleen besluiten, geen mail).
 * Werkt ook als de kaart er even niet was: een afgewezen kandidaat verdwijnt direct uit de lijst en komt bij een fout
 * terug als nieuwe kaart. Die kaart toont dan toch de foutmelding.
 */
export function useDecisionStates(searchId: string): Map<string, DecisionState> {
  const mutations = useMutationState({
    filters: { mutationKey: candidateUpdateKey(searchId) },
    select: (mutation) => {
      const variables = mutation.state.variables as DecisionVariables | undefined;
      return {
        candidateId: variables?.candidateId,
        isDecision: variables?.update.decision !== undefined,
        status: mutation.state.status,
        error: mutation.state.error,
        submittedAt: mutation.state.submittedAt,
      };
    },
  });

  return useMemo(() => {
    const latest = new Map<string, DecisionState & { submittedAt: number }>();
    // De cache geeft de oudste eerst; bij gelijke tijd wint de laatste.
    for (const mutation of mutations) {
      if (!mutation.candidateId || !mutation.isDecision) continue;
      const current = latest.get(mutation.candidateId);
      if (!current || current.submittedAt <= mutation.submittedAt) latest.set(mutation.candidateId, mutation);
    }
    return latest;
  }, [mutations]);
}
