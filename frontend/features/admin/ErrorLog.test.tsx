import { describe, expect, it } from "vitest";
import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import type { ErrorLogEntry } from "@/api/types";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { expectStackTable } from "@/test/stack-table";
import { ErrorLog } from "./ErrorLog";

const ERRORS = "*/api/v1/admin/errors";

/** `count` fouten, nieuwste eerst: "Melding 1" is de nieuwste. */
function errorsFor(count: number): ErrorLogEntry[] {
  return Array.from({ length: count }, (_, index) => ({
    id: `fout-${index}`,
    occurredAt: new Date(Date.UTC(2026, 10, 4, 8, 59 - index)).toISOString(),
    message: `Melding ${index + 1}`,
    correlationId: `test-${index}`,
  }));
}

/** De rijen van de tabel (zonder kop). */
async function tableRows() {
  const table = await screen.findByRole("table", { name: "Laatste fouten, nieuwste eerst" });
  return within(table).getAllByRole("row").slice(1);
}

describe("ErrorLog", () => {
  it("toont de laatste fouten met tijd, melding en foutcode, nieuwste eerst", async () => {
    renderWithQuery(<ErrorLog />);

    const [firstRow] = await tableRows();
    expect(within(firstRow).getAllByRole("cell").map((cell) => cell.textContent)).toEqual([
      "04-11-2026, 09:12",
      "Zoekmethode niet bereikbaar: GitHub",
      "3f9a-7b21-2c2",
    ]);
  });

  it("is op een telefoon leesbaar zonder opzij te schuiven: elke cel kent zijn kolomnaam", async () => {
    renderWithQuery(<ErrorLog />);

    expectStackTable(await screen.findByRole("table", { name: "Laatste fouten, nieuwste eerst" }));
  });

  it("toont standaard alleen de nieuwste 5 fouten, en na een klik alle", async () => {
    server.use(http.get(ERRORS, () => HttpResponse.json(errorsFor(7))));
    const user = userEvent.setup();
    renderWithQuery(<ErrorLog />);

    const rows = await tableRows();
    expect(rows).toHaveLength(5);
    expect(rows[0]).toHaveTextContent("Melding 1");

    await user.click(screen.getByRole("button", { name: "Toon meer fouten" }));
    expect(await tableRows()).toHaveLength(7);

    await user.click(screen.getByRole("button", { name: "Toon minder fouten" }));
    expect(await tableRows()).toHaveLength(5);
  });

  it("toont geen knop bij 5 fouten of minder", async () => {
    server.use(http.get(ERRORS, () => HttpResponse.json(errorsFor(5))));
    renderWithQuery(<ErrorLog />);

    expect(await tableRows()).toHaveLength(5);
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("toont een melding van de backend altijd als tekst, nooit als HTML (geen XSS)", async () => {
    const message = '<img src=x onerror="alert(1)">';
    server.use(
      http.get(ERRORS, () =>
        HttpResponse.json([{ id: "fout-x", occurredAt: "2026-11-04T08:10:00Z", message, correlationId: "x" }]),
      ),
    );
    const { container } = renderWithQuery(<ErrorLog />);

    expect(await screen.findByText(message)).toBeInTheDocument();
    expect(container.querySelector("img")).toBeNull();
  });

  it("meldt dat er geen fouten zijn", async () => {
    server.use(http.get(ERRORS, () => HttpResponse.json([])));
    renderWithQuery(<ErrorLog />);

    expect(await screen.findByText("Er zijn geen fouten.")).toBeInTheDocument();
  });

  it("toont een fout van de API met de foutcode", async () => {
    server.use(http.get(ERRORS, () => HttpResponse.json({ title: "Kapot", correlationId: "test-500" }, { status: 500 })));
    renderWithQuery(<ErrorLog />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Foutcode: test-500");
  });
});
