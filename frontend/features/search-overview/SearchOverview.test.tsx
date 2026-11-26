import { afterEach, describe, expect, it, vi } from "vitest";
import { act, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import type { SearchSummary } from "@/api/types";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { SearchOverview } from "./SearchOverview";

const SEARCHES = "*/api/v1/searches";

const runningSearch: SearchSummary = {
  id: "zoek-002",
  vacancyTitle: "Dierenarts toezicht",
  status: "running",
  candidateCount: 0,
  createdAt: "2026-11-03T09:00:00Z",
  expiresAt: "2026-12-03T09:00:00Z",
};
const doneSearch: SearchSummary = { ...runningSearch, status: "done", candidateCount: 4 };

// Nep-klok vooruit binnen act(): TanStack Query werkt het scherm bij via een timer, en die vuurt tijdens het vooruitzetten.
async function advanceTime(ms: number) {
  await act(() => vi.advanceTimersByTimeAsync(ms));
}

describe("SearchOverview", () => {
  afterEach(() => vi.useRealTimers());

  it("toont eerst een laadmelding en daarna de 3 zoekopdrachten in een tabel met kopteksten", async () => {
    renderWithQuery(<SearchOverview />);

    expect(screen.getByRole("status")).toHaveTextContent("Zoekopdrachten laden…");
    const table = await screen.findByRole("table", { name: "Mijn zoekopdrachten" });
    const headers = within(table)
      .getAllByRole("columnheader")
      .map((header) => header.textContent);
    expect(headers).toEqual(["Vacature", "Status", "Kandidaten", "Gestart op", "Bewaard"]);
    // De vacature is de kop van elke rij, zodat een schermlezer die bij elke cel noemt.
    const rowHeaders = within(table)
      .getAllByRole("rowheader")
      .map((header) => header.textContent);
    expect(rowHeaders).toEqual(["Inspecteur voedselveiligheid", "Dierenarts toezicht", "Data-analist"]);
  });

  it("toont per zoekopdracht de status, het aantal kandidaten en hoe lang hij nog bewaard wordt", async () => {
    renderWithQuery(<SearchOverview />);

    const done = await screen.findByRole("row", { name: /Inspecteur voedselveiligheid/ });
    expect(within(done).getByText("Klaar")).toBeInTheDocument();
    expect(within(done).getByText("12")).toBeInTheDocument();
    expect(within(done).getByText("Nog 28 dagen")).toBeInTheDocument();

    const running = screen.getByRole("row", { name: /Dierenarts toezicht/ });
    expect(within(running).getByText("Bezig")).toBeInTheDocument();
    expect(within(running).getByText("Nog geen kandidaten")).toBeInTheDocument();

    const failed = screen.getByRole("row", { name: /Data-analist/ });
    expect(within(failed).getByText("Fout")).toBeInTheDocument();
    expect(within(failed).getByText("Nog 1 dag")).toBeInTheDocument();
  });

  it("linkt elke vacature naar het statusscherm van die zoekopdracht (scherm 4)", async () => {
    renderWithQuery(<SearchOverview />);

    const link = await screen.findByRole("link", { name: "Inspecteur voedselveiligheid" });
    expect(link).toHaveAttribute("href", "/searches/zoek-001");
  });

  // Issue #172: de titel komt uit de vacaturetekst die de gebruiker plakte (opgeslagen XSS).
  it("toont HTML in de vacaturetitel als tekst, nooit als HTML (geen XSS)", async () => {
    const payload = '<img src=x onerror="alert(1)">';
    server.use(http.get(SEARCHES, () => HttpResponse.json([{ ...doneSearch, vacancyTitle: payload }])));
    const { container } = renderWithQuery(<SearchOverview />);

    expect(await screen.findByRole("link", { name: payload })).toBeInTheDocument();
    expect(container.querySelector("img")).toBeNull();
  });

  it("meldt een lege lijst zonder tabel", async () => {
    server.use(http.get(SEARCHES, () => HttpResponse.json([])));
    renderWithQuery(<SearchOverview />);

    expect(await screen.findByText(/Je hebt nog geen zoekopdrachten/)).toBeInTheDocument();
    expect(screen.queryByRole("table")).toBeNull();
  });

  it("toont een fout van de API met de foutcode", async () => {
    server.use(
      http.get(SEARCHES, () =>
        HttpResponse.json(
          { title: "Er ging iets mis op de server", status: 500, correlationId: "test-500" },
          { status: 500, headers: { "Content-Type": "application/problem+json" } },
        ),
      ),
    );
    renderWithQuery(<SearchOverview />);

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Er ging iets mis op de server");
    expect(alert).toHaveTextContent("Foutcode: test-500");
    expect(screen.queryByRole("table")).toBeNull();
  });

  it("laadt de lijst elke 3 s opnieuw zolang er een zoekopdracht bezig is, en stopt als alles klaar is", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    let calls = 0;
    server.use(
      http.get(SEARCHES, () => {
        calls += 1;
        return HttpResponse.json([calls === 1 ? runningSearch : doneSearch]);
      }),
    );
    renderWithQuery(<SearchOverview />);

    const row = await screen.findByRole("row", { name: /Dierenarts toezicht/ });
    expect(within(row).getByText("Bezig")).toBeInTheDocument();

    await advanceTime(3_000);
    await waitFor(() => expect(within(row).getByText("Klaar")).toBeInTheDocument());
    expect(calls).toBe(2);

    // Alles klaar: niet meer opnieuw laden.
    await advanceTime(10_000);
    expect(calls).toBe(2);
  });

  it("houdt de lijst zichtbaar als opnieuw laden mislukt, stopt dan met pollen en laadt opnieuw met de knop", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    let calls = 0;
    server.use(
      http.get(SEARCHES, () => {
        calls += 1;
        if (calls === 1) return HttpResponse.json([runningSearch]);
        if (calls === 2) {
          return HttpResponse.json(
            { title: "Er ging iets mis op de server", status: 500, correlationId: "test-poll" },
            { status: 500, headers: { "Content-Type": "application/problem+json" } },
          );
        }
        return HttpResponse.json([doneSearch]);
      }),
    );
    renderWithQuery(<SearchOverview />);
    await screen.findByRole("row", { name: /Dierenarts toezicht/ });

    await advanceTime(3_000);
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("De lijst kon niet worden bijgewerkt");
    expect(alert).toHaveTextContent("Foutcode: test-poll");
    // De laatst bekende lijst blijft staan.
    const row = screen.getByRole("row", { name: /Dierenarts toezicht/ });
    expect(within(row).getByText("Bezig")).toBeInTheDocument();

    // Geen nieuwe poll zolang de fout er is (anders elke paar seconden een nieuwe foutmelding).
    await advanceTime(10_000);
    expect(calls).toBe(2);

    await user.click(screen.getByRole("button", { name: "Opnieuw proberen" }));
    await waitFor(() => expect(within(row).getByText("Klaar")).toBeInTheDocument());
    expect(screen.queryByRole("alert")).toBeNull();
    expect(calls).toBe(3);
    // De knop is weg: de focus gaat naar de tabel, niet naar het begin van de pagina.
    expect(screen.getByRole("region", { name: "Mijn zoekopdrachten" })).toHaveFocus();
  });
});
