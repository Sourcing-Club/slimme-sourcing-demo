import { beforeEach, describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { login } from "@/api/endpoints";
import { makeQueryClient } from "@/api/query-client";
import { TEST_PASSWORD, testUsers } from "@/mocks/data";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { AuthGuard } from "./AuthGuard";
import { useUserStore } from "./user-store";

const router = vi.hoisted(() => ({ replace: vi.fn() }));
vi.mock("next/navigation", () => ({ useRouter: () => router }));

const recruiter = testUsers[0];
const protectedPage = (
  <AuthGuard>
    <p>Geheime pagina</p>
  </AuthGuard>
);

describe("AuthGuard", () => {
  beforeEach(() => router.replace.mockClear());

  it("stuurt door naar /login zonder sessie en toont de pagina niet", async () => {
    renderWithQuery(protectedPage);

    await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/login"));
    expect(screen.queryByText("Geheime pagina")).toBeNull();
  });

  it("vraagt met de echte QueryClient maar één keer naar de sessie en stuurt dan door", async () => {
    let sessionChecks = 0;
    server.events.on("request:start", ({ request }) => {
      if (request.url.endsWith("/auth/me")) sessionChecks += 1;
    });
    renderWithQuery(protectedPage, makeQueryClient());

    await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/login"));
    expect(sessionChecks).toBe(1);
    server.events.removeAllListeners();
  });

  it("haalt na herladen de gebruiker op bij de backend (sessiecookie) en toont de pagina", async () => {
    await login({ email: recruiter.email, password: TEST_PASSWORD });
    renderWithQuery(protectedPage);

    expect(screen.getByRole("status")).toHaveTextContent("Even controleren of je bent ingelogd");
    expect(await screen.findByText("Geheime pagina")).toBeInTheDocument();
    expect(useUserStore.getState().user).toEqual(recruiter);
  });

  it("toont de pagina direct als de gebruiker al in de store staat", () => {
    useUserStore.getState().setUser(recruiter);
    renderWithQuery(protectedPage);

    expect(screen.getByText("Geheime pagina")).toBeInTheDocument();
  });

  it("toont een foutmelding (niet de pagina) als de controle mislukt", async () => {
    server.use(http.get("*/api/v1/auth/me", () => HttpResponse.json({ title: "Kapot" }, { status: 500 })));
    renderWithQuery(protectedPage);

    expect(await screen.findByRole("alert")).toHaveTextContent("Kapot");
    expect(screen.queryByText("Geheime pagina")).toBeNull();
    expect(router.replace).not.toHaveBeenCalled();
  });
});
