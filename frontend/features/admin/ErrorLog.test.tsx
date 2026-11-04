import { describe, expect, it } from "vitest";
import { screen, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { ErrorLog } from "./ErrorLog";

const ERRORS = "*/api/v1/admin/errors";

describe("ErrorLog", () => {
  it("toont de laatste fouten met tijd, melding en foutcode, nieuwste eerst", async () => {
    renderWithQuery(<ErrorLog />);

    const table = await screen.findByRole("table", { name: "Laatste fouten, nieuwste eerst" });
    const firstRow = within(table).getAllByRole("row")[1];
    expect(within(firstRow).getAllByRole("cell").map((cell) => cell.textContent)).toEqual([
      "04-11-2026, 09:12",
      "Zoekmethode niet bereikbaar: GitHub",
      "3f9a-7b21-2c2",
    ]);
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
