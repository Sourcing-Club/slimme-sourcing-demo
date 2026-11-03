import { describe, expect, it } from "vitest";
import { screen, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { SearchOverview } from "./SearchOverview";

const SEARCHES = "*/api/v1/searches";

describe("SearchOverview", () => {
  it("toont eerst een laadmelding en daarna de 3 zoekopdrachten in een tabel met kopteksten", async () => {
    renderWithQuery(<SearchOverview />);

    expect(screen.getByRole("status")).toHaveTextContent("Zoekopdrachten laden…");
    const table = await screen.findByRole("table", { name: "Mijn zoekopdrachten" });
    const headers = within(table)
      .getAllByRole("columnheader")
      .map((header) => header.textContent);
    expect(headers).toEqual(["Vacature", "Status", "Kandidaten", "Datum", "Bewaard"]);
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
});
