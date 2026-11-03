import { useMutation, useQueryClient } from "@tanstack/react-query";
import type { Candidate, CandidateUpdate } from "@/api/types";
import { updateCandidate } from "@/api/endpoints";
import { queryKeys } from "@/api/query-keys";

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
 */
export function useDecision(searchId: string) {
  const queryClient = useQueryClient();
  const listKey = queryKeys.candidates.list(searchId);

  return useMutation<Candidate, unknown, DecisionVariables, DecisionContext>({
    mutationFn: ({ candidateId, update }) => updateCandidate(candidateId, update),

    onMutate: async ({ candidateId, update }) => {
      await queryClient.cancelQueries({ queryKey: listKey });
      const detailKey = queryKeys.candidates.detail(candidateId);
      const previousList = queryClient.getQueryData<Candidate[]>(listKey);
      const previousDetail = queryClient.getQueryData<Candidate>(detailKey);

      queryClient.setQueryData<Candidate[]>(listKey, (candidates) => {
        if (!candidates) return candidates;
        if (update.decision === "rejected") {
          return candidates.filter((candidate) => candidate.id !== candidateId);
        }
        return candidates.map((candidate) => (candidate.id === candidateId ? { ...candidate, ...update } : candidate));
      });
      queryClient.setQueryData<Candidate>(detailKey, (candidate) =>
        candidate ? { ...candidate, ...update } : candidate,
      );

      return { candidateId, previousList, previousDetail };
    },

    onError: (_error, _variables, context) => {
      if (!context) return;
      queryClient.setQueryData(listKey, context.previousList);
      queryClient.setQueryData(queryKeys.candidates.detail(context.candidateId), context.previousDetail);
    },

    onSuccess: (candidate, { candidateId }) => {
      // Bij "rejected" is de kandidaat al uit de cache: niets meer bij te werken.
      if (candidate.decision !== "rejected") {
        queryClient.setQueryData(queryKeys.candidates.detail(candidateId), candidate);
      }
    },
  });
}
