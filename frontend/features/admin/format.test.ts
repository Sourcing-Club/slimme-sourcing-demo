import { describe, expect, it } from "vitest";
import type { ModelQualityWeek } from "@/api/types";
import { approvalPercentage, formatDateTime, missesNorm, weekLabel } from "./format";

const week: ModelQualityWeek = { week: "2026-W45", reviewedCount: 50, approvedCount: 29, averageScore: 66, modelVersion: "m" };

describe("format (beheer)", () => {
  it("toont datum en tijd in Nederlandse tijd", () => {
    expect(formatDateTime("2026-11-04T08:10:00Z")).toBe("04-11-2026, 09:10");
  });

  it("maakt van een ISO-week 'wk 45', en laat een onbekende vorm staan", () => {
    expect(weekLabel("2026-W45")).toBe("wk 45");
    expect(weekLabel("2026-W05")).toBe("wk 5");
    expect(weekLabel("week 45")).toBe("week 45");
  });

  it("rekent het percentage goedgekeurd uit, afgerond, en geeft null als er niets is beoordeeld", () => {
    expect(approvalPercentage(week)).toBe(58);
    expect(approvalPercentage({ ...week, approvedCount: 2, reviewedCount: 3 })).toBe(67);
    expect(approvalPercentage({ ...week, approvedCount: 0, reviewedCount: 0 })).toBeNull();
  });

  it("haalt de norm alleen met méér dan 70%", () => {
    expect(missesNorm(71)).toBe(false);
    expect(missesNorm(70)).toBe(true);
    expect(missesNorm(58)).toBe(true);
    expect(missesNorm(null)).toBe(false);
  });
});
