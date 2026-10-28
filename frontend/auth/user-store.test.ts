import { describe, expect, it } from "vitest";
import type { User } from "@/api/types";
import { useUserStore } from "./user-store";

const recruiter: User = { id: "gebruiker-001", email: "recruiter@example.org", role: "recruiter" };

describe("useUserStore", () => {
  it("begint zonder ingelogde gebruiker", () => {
    expect(useUserStore.getState().user).toBeNull();
  });

  it("bewaart de gebruiker na inloggen en vergeet hem na uitloggen", () => {
    useUserStore.getState().setUser(recruiter);
    expect(useUserStore.getState().user).toEqual(recruiter);

    useUserStore.getState().clearUser();
    expect(useUserStore.getState().user).toBeNull();
  });

  it("zet niets in localStorage (geen sessie of token in de browser)", () => {
    useUserStore.getState().setUser(recruiter);
    expect(localStorage.length).toBe(0);
  });
});
