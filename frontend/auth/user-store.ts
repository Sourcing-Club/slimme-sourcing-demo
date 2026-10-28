import { create } from "zustand";
import type { User } from "@/api/types";

// De ingelogde gebruiker (AOE §4.1: Zustand). Alleen in het geheugen: geen localStorage,
// dus na sluiten van de browser is het weg. De sessie zelf zit in een HTTPOnly-cookie van de backend.

type UserState = {
  user: User | null;
  setUser: (user: User) => void;
  clearUser: () => void;
};

export const useUserStore = create<UserState>()((set) => ({
  user: null,
  setUser: (user) => set({ user }),
  clearUser: () => set({ user: null }),
}));
