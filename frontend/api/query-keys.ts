// Eén plek voor alle TanStack Query-keys. Zo invalideer je altijd de juiste data.
// Een nieuw scherm zet zijn keys hier erbij.
export const queryKeys = {
  currentUser: ["currentUser"] as const,
  searches: ["searches"] as const,
  searchMethods: ["searchMethods"] as const,
  health: ["health"] as const,
  modelQuality: ["modelQuality"] as const,
  errorLog: ["errorLog"] as const,
  exportLog: ["exportLog"] as const,
  // Scherm 5 en 6: kandidaten van een zoekopdracht en één kandidaat.
  candidates: (searchId: string) => ["candidates", "list", searchId] as const,
  candidate: (candidateId: string) => ["candidates", "detail", candidateId] as const,
};
