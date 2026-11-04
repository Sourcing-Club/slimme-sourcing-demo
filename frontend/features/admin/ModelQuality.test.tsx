import { describe, expect, it } from "vitest";
import { screen, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import type { ModelQualityWeek } from "@/api/types";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { ModelQuality } from "./ModelQuality";

const MODEL_QUALITY = "*/api/v1/admin/model-quality";

const goodWeek: ModelQualityWeek = { week: "2026-W44", reviewedCount: 40, approvedCount: 32, averageScore: 76, modelVersion: "model-a" };

describe("ModelQuality", () => {
  it("toont per week het percentage goedgekeurd, het aantal beoordeeld, de matchscore en het model in een tabel", async () => {
    renderWithQuery(<ModelQuality />);

    const table = await screen.findByRole("table", { name: "Goedgekeurd en matchscore per week" });
    const rows = within(table)
      .getAllByRole("row")
      .slice(1)
      .map((row) => Array.from(row.children, (cell) => cell.textContent));
    expect(rows[0]).toEqual(["wk 41", "72%", "50", "78", "model-2026-10"]);
    expect(rows[4]).toEqual(["wk 45", "58% (onder de norm)", "50", "66", "model-2026-11"]);
  });

  it("waarschuwt als de laatste week de norm niet haalt, en noemt de nieuwe modelversie", async () => {
    renderWithQuery(<ModelQuality />);

    const warning = await screen.findByRole("note");
    expect(warning).toHaveTextContent("In wk 45 is 58% goedgekeurd: niet meer dan 70%.");
    expect(warning).toHaveTextContent("Het model is veranderd: van model-2026-10 naar model-2026-11.");
  });

  it("waarschuwt niet als de laatste week de norm haalt", async () => {
    server.use(http.get(MODEL_QUALITY, () => HttpResponse.json([goodWeek])));
    renderWithQuery(<ModelQuality />);

    await screen.findByRole("table");
    expect(screen.queryByRole("note")).toBeNull();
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
