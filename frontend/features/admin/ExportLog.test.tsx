import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import type { ExportLogEntry } from "@/api/types";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { expectStackTable } from "@/test/stack-table";
import { ExportLog } from "./ExportLog";

const EXPORTS = "*/api/v1/admin/exports";

// Vaste klok: "de laatste 4 weken" hangt af van vandaag.
const NOW = new Date("2026-11-04T10:00:00Z");

const recentExport: ExportLogEntry = {
  id: "export-002",
  exportedAt: "2026-11-03T14:30:00Z",
  userEmail: "recruiter@example.org",
  searchId: "zoek-001",
  vacancyTitle: "Inspecteur voedselveiligheid",
  candidateCount: 4,
};
// 45 dagen voor NOW: valt buiten de laatste 4 weken.
const oldExport: ExportLogEntry = {
  id: "export-001",
  exportedAt: "2026-09-20T09:05:00Z",
  userEmail: "hr-medewerker@example.org",
  searchId: "zoek-000",
  vacancyTitle: "Toezichthouder slachthuizen",
  candidateCount: 2,
};

function respondWith(entries: ExportLogEntry[]) {
  server.use(http.get(EXPORTS, () => HttpResponse.json(entries)));
}

/** De rijen van de tabel (zonder kop). */
async function tableRows() {
  const table = await screen.findByRole("table", { name: "Exports van kandidatenlijsten, nieuwste eerst" });
  return within(table).getAllByRole("row").slice(1);
}

describe("ExportLog", () => {
  // Alleen de datum nep: timers van TanStack Query en MSW lopen gewoon door.
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(NOW);
  });
  afterEach(() => vi.useRealTimers());

  it("toont wie wanneer welke kandidatenlijst exporteerde, met het aantal kandidaten", async () => {
    respondWith([recentExport, oldExport]);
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

  it("is op een telefoon leesbaar zonder opzij te schuiven: elke cel kent zijn kolomnaam", async () => {
    respondWith([recentExport]);
    renderWithQuery(<ExportLog />);

    expectStackTable(await screen.findByRole("table", { name: "Exports van kandidatenlijsten, nieuwste eerst" }));
  });

  it("toont standaard alleen de exports van de laatste 4 weken, en na een klik alle", async () => {
    respondWith([recentExport, oldExport]);
    const user = userEvent.setup();
    renderWithQuery(<ExportLog />);

    expect(await tableRows()).toHaveLength(1);
    expect(screen.queryByText("Toezichthouder slachthuizen")).toBeNull();

    await user.click(screen.getByRole("button", { name: "Toon meer exports" }));
    expect(await tableRows()).toHaveLength(2);

    await user.click(screen.getByRole("button", { name: "Toon minder exports" }));
    expect(await tableRows()).toHaveLength(1);
  });

  it("meldt het als er de laatste 4 weken niets is geëxporteerd, en kan dan toch alles tonen", async () => {
    respondWith([oldExport]);
    const user = userEvent.setup();
    renderWithQuery(<ExportLog />);

    expect(await screen.findByText("Geen exports in de laatste 4 weken.")).toBeInTheDocument();
    expect(screen.queryByRole("table")).toBeNull();

    await user.click(screen.getByRole("button", { name: "Toon meer exports" }));
    expect(await tableRows()).toHaveLength(1);
  });

  it("toont geen knop als alle exports in de laatste 4 weken vallen", async () => {
    respondWith([recentExport]);
    renderWithQuery(<ExportLog />);

    expect(await tableRows()).toHaveLength(1);
    expect(screen.queryByRole("button")).toBeNull();
  });

  // Issue #172: de vacaturetitel komt uit tekst die een gebruiker plakte (opgeslagen XSS).
  it("toont HTML in de vacaturetitel als tekst, nooit als HTML (geen XSS)", async () => {
    const payload = '<img src=x onerror="alert(1)">';
    respondWith([{ ...recentExport, vacancyTitle: payload }]);
    const { container } = renderWithQuery(<ExportLog />);

    expect(await screen.findByText(payload)).toBeInTheDocument();
    expect(container.querySelector("img")).toBeNull();
  });

  it("meldt dat er nog niets is geëxporteerd", async () => {
    respondWith([]);
    renderWithQuery(<ExportLog />);

    expect(await screen.findByText("Er is nog niets geëxporteerd.")).toBeInTheDocument();
    expect(screen.queryByRole("table")).toBeNull();
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("toont een fout van de API met de foutcode", async () => {
    server.use(http.get(EXPORTS, () => HttpResponse.json({ title: "Kapot", correlationId: "test-500" }, { status: 500 })));
    renderWithQuery(<ExportLog />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Foutcode: test-500");
  });
});
