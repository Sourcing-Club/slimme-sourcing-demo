import { describe, expect, it } from "vitest";
import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import type { ModelQualityWeek } from "@/api/types";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { expectStackTable } from "@/test/stack-table";
import { ModelQuality } from "./ModelQuality";

const MODEL_QUALITY = "*/api/v1/admin/model-quality";

const goodWeek: ModelQualityWeek = { week: "2026-W44", reviewedCount: 40, approvedCount: 32, averageScore: 76, modelVersion: "model-a" };

/** De rijen van de tabel (zonder kop) als tekst per cel. */
async function tableRows() {
  const table = await screen.findByRole("table", { name: "Goedgekeurd en matchscore per week" });
  return within(table)
    .getAllByRole("row")
    .slice(1)
    .map((row) => Array.from(row.children, (cell) => cell.textContent));
}

describe("ModelQuality", () => {
  it("toont per week het percentage goedgekeurd, het aantal beoordeelde kandidaten, de matchscore (%) en het model", async () => {
    renderWithQuery(<ModelQuality />);

    const table = await screen.findByRole("table", { name: "Goedgekeurd en matchscore per week" });
    expect(within(table).getAllByRole("columnheader").map((header) => header.textContent)).toEqual([
      "Week",
      "Goedgekeurd",
      "Beoordeelde kandidaten",
      "Gemiddelde matchscore",
      "Model",
    ]);
    const rows = await tableRows();
    expect(rows[0]).toEqual(["wk 42", "71%", "41", "77%", "model-2026-10"]);
    expect(rows.at(-1)).toEqual(["wk 45", "58%", "50", "66%", "model-2026-11"]);
  });

  it("rondt de gemiddelde matchscore af op een heel procent", async () => {
    server.use(http.get(MODEL_QUALITY, () => HttpResponse.json([{ ...goodWeek, averageScore: 76.43 }])));
    renderWithQuery(<ModelQuality />);

    const [row] = await tableRows();
    expect(row[3]).toBe("76%");
  });

  it("is op een telefoon leesbaar zonder opzij te schuiven: elke cel kent zijn kolomnaam", async () => {
    renderWithQuery(<ModelQuality />);

    expectStackTable(await screen.findByRole("table", { name: "Goedgekeurd en matchscore per week" }));
  });

  it("toont standaard alleen de laatste 4 weken, in de tabel en in de grafiek", async () => {
    const { container } = renderWithQuery(<ModelQuality />);

    expect((await tableRows()).map(([week]) => week)).toEqual(["wk 42", "wk 43", "wk 44", "wk 45"]);
    const chartWeeks = Array.from(container.querySelectorAll(".approval-chart__week"), (label) => label.textContent);
    expect(chartWeeks).toEqual(["wk 42", "wk 43", "wk 44", "wk 45"]);
  });

  it("toont na een klik alle 8 weken, en na nog een klik weer 4", async () => {
    const user = userEvent.setup();
    renderWithQuery(<ModelQuality />);

    await user.click(await screen.findByRole("button", { name: "Toon meer weken" }));
    const rows = await tableRows();
    expect(rows).toHaveLength(8);
    expect(rows[0][0]).toBe("wk 38");

    await user.click(screen.getByRole("button", { name: "Toon minder weken" }));
    expect(await tableRows()).toHaveLength(4);
  });

  it("toont geen knop als er niet meer dan 4 weken zijn", async () => {
    server.use(http.get(MODEL_QUALITY, () => HttpResponse.json([goodWeek])));
    renderWithQuery(<ModelQuality />);

    await screen.findByRole("table");
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("oordeelt niet met een norm zolang die niet is vastgesteld (AOE §3.2, taak #132)", async () => {
    // Mock: laatste week 58%, net na een nieuw model. Toch geen waarschuwing, normlijn of "onder de norm".
    const { container } = renderWithQuery(<ModelQuality />);

    await screen.findByRole("table");
    expect(screen.queryByRole("note")).toBeNull();
    expect(container).not.toHaveTextContent(/norm/i);
    expect(container.querySelector(".approval-chart__norm")).toBeNull();
  });

  it("toont een streepje als er in een week niets is beoordeeld", async () => {
    server.use(
      http.get(MODEL_QUALITY, () =>
        HttpResponse.json([{ ...goodWeek, reviewedCount: 0, approvedCount: 0, averageScore: null }]),
      ),
    );
    renderWithQuery(<ModelQuality />);

    const row = (await screen.findAllByRole("row"))[1];
    expect(within(row).getAllByRole("cell").map((cell) => cell.textContent)).toEqual(["–", "0", "–", "model-a"]);
  });

  it("toont een streepje bij matchscore en model zolang de backend geen AI-model gebruikt", async () => {
    // Zo stuurt de echte backend het nu (docs/backend-contract.md, antwoord van Issam): wel besluiten, geen AI.
    server.use(
      http.get(MODEL_QUALITY, () => HttpResponse.json([{ ...goodWeek, averageScore: null, modelVersion: null }])),
    );
    renderWithQuery(<ModelQuality />);

    const row = (await screen.findAllByRole("row"))[1];
    expect(within(row).getAllByRole("cell").map((cell) => cell.textContent)).toEqual(["80%", "40", "–", "–"]);
    expect(within(row).queryByRole("code")).not.toBeInTheDocument();
  });

  it("meldt een lege lijst zonder tabel", async () => {
    server.use(http.get(MODEL_QUALITY, () => HttpResponse.json([])));
    renderWithQuery(<ModelQuality />);

    expect(await screen.findByText("Er zijn nog geen kandidaten beoordeeld.")).toBeInTheDocument();
    expect(screen.queryByRole("table")).toBeNull();
  });

  it("toont een fout van de API met de foutcode", async () => {
    server.use(
      http.get(MODEL_QUALITY, () =>
        HttpResponse.json({ title: "Geen toegang", status: 403, correlationId: "test-403" }, { status: 403 }),
      ),
    );
    renderWithQuery(<ModelQuality />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Foutcode: test-403");
  });
});
