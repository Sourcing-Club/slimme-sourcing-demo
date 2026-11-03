// Eén plek voor alle TanStack Query-keys. Zo invalideer je altijd de juiste data.
export const queryKeys = {
  searches: {
    all: ["searches"] as const,
    detail: (searchId: string) => ["searches", searchId] as const,
  },
  candidates: {
    all: ["candidates"] as const,
    list: (searchId: string) => ["candidates", "list", searchId] as const,
    detail: (candidateId: string) => ["candidates", "detail", candidateId] as const,
  },
  export: (searchId: string) => ["export", searchId] as const,
  currentUser: ["currentUser"] as const,
};
