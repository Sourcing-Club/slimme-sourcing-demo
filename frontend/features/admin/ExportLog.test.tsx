import { describe, expect, it } from "vitest";
import { screen, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { ExportLog } from "./ExportLog";

const EXPORTS = "*/api/v1/admin/exports";

describe("ExportLog", () => {
  it("toont wie wanneer welke kandidatenlijst exporteerde, met het aantal kandidaten", async () => {
    renderWithQuery(<ExportLog />);

    const table = await screen.findByRole("table", { name: "Exports van kandidatenlijsten, nieuwste eerst" });
    const headers = within(table)
      .getAllByRole("columnheader")
      .map((header) => header.textContent);
    expect(headers).toEqual(["Tijd", "Medewerker", "Vacature", "Kandidaten"]);
    const firstRow = within(table).getAllByRole("row")[1];
    expect(within(firstRow).getAllByRole("cell").map((cell) => cell.textContent)).toEqual([
      "03-11-2026, 15:30",
      "recruiter@example.org",
      "Inspecteur voedselveiligheid",
      "4",
    ]);
  });

  it("meldt dat er nog niets is geëxporteerd", async () => {
    server.use(http.get(EXPORTS, () => HttpResponse.json([])));
    renderWithQuery(<ExportLog />);

    expect(await screen.findByText("Er is nog niets geëxporteerd.")).toBeInTheDocument();
    expect(screen.queryByRole("table")).toBeNull();
  });

  it("toont een fout van de API met de foutcode", async () => {
    server.use(http.get(EXPORTS, () => HttpResponse.json({ title: "Kapot", correlationId: "test-500" }, { status: 500 })));
    renderWithQuery(<ExportLog />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Foutcode: test-500");
  });
});
