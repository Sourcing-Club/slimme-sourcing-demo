import { describe, expect, it } from "vitest";
import { useUserStore } from "@/auth/user-store";
import { ApiError } from "./client";
import { makeQueryClient, shouldRetry } from "./query-client";
import { queryKeys } from "./query-keys";

const apiError = (status: number) => new ApiError({ status, title: "x" });

describe("shouldRetry", () => {
  it("probeert opnieuw bij geen verbinding en bij serverfouten", () => {
    expect(shouldRetry(0, apiError(0))).toBe(true);
    expect(shouldRetry(1, apiError(503))).toBe(true);
  });

  it("probeert niet opnieuw bij fouten van de gebruiker (4xx)", () => {
    for (const status of [400, 401, 403, 404, 409, 422]) {
      expect(shouldRetry(0, apiError(status))).toBe(false);
    }
  });

  it("stopt na twee pogingen", () => {
    expect(shouldRetry(2, apiError(500))).toBe(false);
  });

  it("probeert niet opnieuw bij een onbekende fout (bug in de code)", () => {
    expect(shouldRetry(0, new TypeError("kapot"))).toBe(false);
  });
});

describe("makeQueryClient", () => {
  it("verstuurt een besluit (mutation) nooit automatisch opnieuw", () => {
    expect(makeQueryClient().getDefaultOptions().mutations?.retry).toBe(false);
  });
});

describe("verlopen sessie (401)", () => {
  const recruiter = { id: "gebruiker-001", email: "recruiter@example.org", role: "recruiter" as const };

  it("vergeet de gebruiker, zodat AuthGuard doorstuurt naar /login", async () => {
    const queryClient = makeQueryClient();
    useUserStore.getState().setUser(recruiter);
    queryClient.setQueryData(queryKeys.currentUser, recruiter);

    await queryClient
      .fetchQuery({ queryKey: ["searches"], queryFn: () => Promise.reject(apiError(401)) })
      .catch(() => undefined);

    expect(useUserStore.getState().user).toBeNull();
    expect(queryClient.getQueryData(queryKeys.currentUser)).toBeUndefined();
  });

  it("laat de gebruiker ingelogd bij andere fouten", async () => {
    const queryClient = makeQueryClient();
    useUserStore.getState().setUser(recruiter);

    await queryClient
      .fetchQuery({ queryKey: ["searches"], queryFn: () => Promise.reject(apiError(404)) })
      .catch(() => undefined);

    expect(useUserStore.getState().user).toEqual(recruiter);
  });
});
