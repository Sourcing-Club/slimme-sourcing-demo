// Eén plek voor alle TanStack Query-keys. Zo invalideer je altijd de juiste data.
// Een nieuw scherm zet zijn keys hier erbij.
export const queryKeys = {
  currentUser: ["currentUser"] as const,
  searches: ["searches"] as const,
  searchMethods: ["searchMethods"] as const,
  health: ["health"] as const,
};
