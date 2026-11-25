import { beforeEach, describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { TEST_PASSWORD, testUsers } from "@/mocks/data";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { LoginForm } from "./LoginForm";
import { useUserStore } from "./user-store";

const router = vi.hoisted(() => ({ replace: vi.fn() }));
vi.mock("next/navigation", () => ({ useRouter: () => router }));

const recruiter = testUsers[0];

async function fillIn(email: string, password: string) {
  const user = userEvent.setup();
  if (email) await user.type(screen.getByLabelText("E-mailadres"), email);
  if (password) await user.type(screen.getByLabelText("Wachtwoord"), password);
  await user.click(screen.getByRole("button", { name: "Inloggen" }));
}

describe("LoginForm", () => {
  beforeEach(() => router.replace.mockClear());

  it("logt in, zet de gebruiker in de store en gaat naar het overzicht", async () => {
    renderWithQuery(<LoginForm />);
    await fillIn(recruiter.email, TEST_PASSWORD);

    await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/searches"));
    expect(useUserStore.getState().user).toEqual(recruiter);
  });

  it("wist bij inloggen de gegevens van een vorige gebruiker uit het geheugen", async () => {
    const { queryClient } = renderWithQuery(<LoginForm />);
    queryClient.setQueryData(["searches"], [{ id: "zoek-van-vorige-gebruiker" }]);
    await fillIn(recruiter.email, TEST_PASSWORD);

    await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/searches"));
    expect(queryClient.getQueryData(["searches"])).toBeUndefined();
  });

  it("haalt de oude melding van de server weg als daarna een veld leeg is", async () => {
    renderWithQuery(<LoginForm />);
    await fillIn(recruiter.email, "fout-wachtwoord");
    expect(await screen.findByText("E-mailadres of wachtwoord klopt niet")).toBeInTheDocument();

    const user = userEvent.setup();
    await user.clear(screen.getByLabelText("Wachtwoord"));
    await user.click(screen.getByRole("button", { name: "Inloggen" }));

    expect(screen.getByLabelText("Wachtwoord")).toHaveAccessibleDescription("Vul je wachtwoord in.");
    expect(screen.queryByText("E-mailadres of wachtwoord klopt niet")).toBeNull();
  });

  it("koppelt foutmeldingen aan het veld en zet de focus op het eerste foute veld", async () => {
    renderWithQuery(<LoginForm />);
    await fillIn("", "");

    const email = screen.getByLabelText("E-mailadres");
    expect(email).toHaveAttribute("aria-invalid", "true");
    expect(email).toHaveAccessibleDescription("Vul je e-mailadres in.");
    expect(screen.getByLabelText("Wachtwoord")).toHaveAccessibleDescription("Vul je wachtwoord in.");
    expect(email).toHaveFocus();
    expect(router.replace).not.toHaveBeenCalled();
  });

  it("geeft dezelfde melding bij een verkeerd wachtwoord en een onbekend e-mailadres", async () => {
    const { unmount } = renderWithQuery(<LoginForm />);
    await fillIn(recruiter.email, "fout-wachtwoord");
    const wrongPassword = (await screen.findByRole("alert")).textContent;
    unmount();

    renderWithQuery(<LoginForm />);
    await fillIn("onbekend@example.org", TEST_PASSWORD);
    const unknownEmail = (await screen.findByRole("alert")).textContent;

    expect(wrongPassword).toContain("E-mailadres of wachtwoord klopt niet");
    expect(unknownEmail).toBe(wrongPassword);
    expect(useUserStore.getState().user).toBeNull();
  });

  it("legt uit dat je even moet wachten na te veel pogingen (429)", async () => {
    server.use(
      http.post("*/api/v1/auth/login", () =>
        HttpResponse.json({ title: "Too Many Requests", status: 429 }, { status: 429 }),
      ),
    );
    renderWithQuery(<LoginForm />);
    await fillIn(recruiter.email, TEST_PASSWORD);

    expect(await screen.findByRole("alert")).toHaveTextContent("Te vaak geprobeerd");
  });

  // Testplan R6: bij elke fout ziet de gebruiker een melding, met een foutcode voor de beheerder.
  it("toont bij een fout van de server de melding met foutcode en blijft op de inlogpagina", async () => {
    server.use(
      http.post("*/api/v1/auth/login", () =>
        HttpResponse.json(
          { title: "Er ging iets mis op de server", status: 500, correlationId: "test-500" },
          { status: 500, headers: { "Content-Type": "application/problem+json" } },
        ),
      ),
    );
    renderWithQuery(<LoginForm />);
    await fillIn(recruiter.email, TEST_PASSWORD);

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Er ging iets mis op de server");
    expect(alert).toHaveTextContent("Foutcode: test-500");
    expect(router.replace).not.toHaveBeenCalled();
    expect(useUserStore.getState().user).toBeNull();
  });

  // Issue #172: de tekst van de server komt op het scherm. Ook als daar HTML in staat, mag die niet uitvoeren.
  it("toont HTML in een melding van de server als tekst, nooit als HTML (geen XSS)", async () => {
    const payload = '<img src=x onerror="alert(1)">';
    server.use(
      http.post("*/api/v1/auth/login", () =>
        HttpResponse.json(
          { title: `Fout ${payload}`, detail: payload, status: 500, correlationId: payload },
          { status: 500, headers: { "Content-Type": "application/problem+json" } },
        ),
      ),
    );
    const { container } = renderWithQuery(<LoginForm />);
    await fillIn(recruiter.email, TEST_PASSWORD);

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(`Fout ${payload}`);
    expect(alert).toHaveTextContent(`Foutcode: ${payload}`);
    expect(container.querySelector("img")).toBeNull();
  });
});
