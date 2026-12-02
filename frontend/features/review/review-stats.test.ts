import { describe, expect, it } from "vitest";
import type { Requirement } from "@/api/types";
import { hasAiAssessment, neighbours, requirementSummary, reviewCounts } from "./review-stats";

const requirement = (status: Requirement["status"]): Requirement => ({
  id: `eis-${status}`,
  label: "Eis",
  status,
  explanation: "Uitleg",
  sourceId: null,
});

describe("reviewCounts", () => {
  it("telt open en goedgekeurd; afgewezen kandidaten zijn er niet meer", () => {
    expect(reviewCounts([{ decision: "open" }, { decision: "approved" }, { decision: "open" }])).toEqual({
      open: 2,
      approved: 1,
      total: 3,
    });
    expect(reviewCounts([])).toEqual({ open: 0, approved: 0, total: 0 });
  });
});

describe("requirementSummary", () => {
  it("telt alleen 'Voldaan' als voldaan", () => {
    expect(requirementSummary([requirement("met"), requirement("partial"), requirement("unknown"), requirement("not_met")])).toEqual({
      met: 1,
      total: 4,
    });
  });

  it("geeft null als de AI de eisen nog niet beoordeelde (null of een lege lijst van de backend)", () => {
    expect(requirementSummary(null)).toBeNull();
    expect(requirementSummary([])).toBeNull();
  });
});

describe("hasAiAssessment", () => {
  it("is waar zodra de AI een score, uitleg of eisen gaf", () => {
    expect(hasAiAssessment({ score: 10, explanation: null, requirements: null })).toBe(true);
    expect(hasAiAssessment({ score: null, explanation: "Uitleg", requirements: null })).toBe(true);
    expect(hasAiAssessment({ score: null, explanation: null, requirements: [requirement("met")] })).toBe(true);
  });

  it("is onwaar zoals de zoekbackend nu stuurt: alles leeg", () => {
    expect(hasAiAssessment({ score: null, explanation: null, requirements: null })).toBe(false);
    expect(hasAiAssessment({ score: null, explanation: null, requirements: [] })).toBe(false);
  });
});

describe("neighbours", () => {
  const sorted = [
    { id: "a", name: "Anna" },
    { id: "b", name: "" },
    { id: "c", name: "Cas" },
  ];

  it("geeft de vorige en volgende kandidaat en de plek in de lijst", () => {
    expect(neighbours(sorted, "b")).toEqual({
      previous: { id: "a", name: "Anna" },
      next: { id: "c", name: "Cas" },
      position: 2,
      total: 3,
    });
  });

  it("heeft geen vorige bij de eerste en geen volgende bij de laatste; een lege naam wordt 'Onbekend profiel'", () => {
    expect(neighbours(sorted, "a")?.previous).toBeNull();
    expect(neighbours(sorted, "a")?.next).toEqual({ id: "b", name: "Onbekend profiel" });
    expect(neighbours(sorted, "c")?.next).toBeNull();
  });

  it("geeft null als de kandidaat niet (meer) in de lijst staat", () => {
    expect(neighbours(sorted, "weg")).toBeNull();
  });
});
