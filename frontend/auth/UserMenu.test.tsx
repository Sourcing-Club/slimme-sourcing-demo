import { beforeEach, describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { testUsers } from "@/mocks/data";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { UserMenu } from "./UserMenu";
import { useUserStore } from "./user-store";

const router = vi.hoisted(() => ({ replace: vi.fn() }));
const location = vi.hoisted(() => ({ pathname: "/searches" }));
vi.mock("next/navigation", () => ({ useRouter: () => router, usePathname: () => location.pathname }));

const [recruiter, admin] = testUsers;

describe("UserMenu", () => {
  beforeEach(() => {
    router.replace.mockClear();
    location.pathname = "/searches";
  });

  it("toont niets als niemand is ingelogd", () => {
    const { container } = renderWithQuery(<UserMenu />);
    expect(container).toBeEmptyDOMElement();
  });

  it("toont alleen een beheerder de link naar beheer (scherm 8)", () => {
    useUserStore.getState().setUser(recruiter);
    const { rerender } = renderWithQuery(<UserMenu />);
    expect(screen.queryByRole("link", { name: "Beheer" })).toBeNull();

    useUserStore.getState().setUser(admin);
    rerender(<UserMenu />);
    expect(screen.getByRole("link", { name: "Beheer" })).toHaveAttribute("href", "/admin");
  });

  it("zegt bij de link naar beheer dat je op die pagina bent, alleen als je er bent", () => {
    useUserStore.getState().setUser(admin);
    const { rerender } = renderWithQuery(<UserMenu />);
    expect(screen.getByRole("link", { name: "Beheer" })).not.toHaveAttribute("aria-current");

    location.pathname = "/admin";
    rerender(<UserMenu />);
    expect(screen.getByRole("link", { name: "Beheer" })).toHaveAttribute("aria-current", "page");
  });

  it("logt uit: gebruiker en opgehaalde gegevens weg, door naar /login", async () => {
    useUserStore.getState().setUser(recruiter);
    const { queryClient } = renderWithQuery(<UserMenu />);
    queryClient.setQueryData(["searches"], [{ id: "zoek-001" }]);

    expect(screen.getByText(`Ingelogd als ${recruiter.email}`)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Uitloggen" }));

    await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/login"));
    expect(useUserStore.getState().user).toBeNull();
    expect(queryClient.getQueryData(["searches"])).toBeUndefined();
  });

  it("blijft ingelogd en meldt het als uitloggen mislukt", async () => {
    server.use(http.post("*/api/v1/auth/logout", () => HttpResponse.json({}, { status: 500 })));
    useUserStore.getState().setUser(recruiter);
    renderWithQuery(<UserMenu />);

    await userEvent.click(screen.getByRole("button", { name: "Uitloggen" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Uitloggen is niet gelukt");
    expect(useUserStore.getState().user).toEqual(recruiter);
    expect(router.replace).not.toHaveBeenCalled();
  });
});
