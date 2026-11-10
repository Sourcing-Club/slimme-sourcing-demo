import { useMutation, useQueryClient } from "@tanstack/react-query";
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

    onSuccess: (candidate, { candidateId }) => {
      // Het antwoord van de backend is leidend (bijv. `mailDraftEditedByUser`).
      queryClient.setQueryData(queryKeys.candidate(candidateId), candidate);
    },
  });
}
