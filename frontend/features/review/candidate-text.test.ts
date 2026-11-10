import { describe, expect, it } from "vitest";
import { candidateDisplayName, candidateMeta, sortByScore } from "./candidate-text";

describe("candidateDisplayName", () => {
  it("geeft de naam van het profiel", () => {
    expect(candidateDisplayName({ name: "Lotte Voorbeeld" })).toBe("Lotte Voorbeeld");
  });

  it("geeft 'Onbekend profiel' als de naam leeg is of alleen spaties heeft", () => {
    expect(candidateDisplayName({ name: "" })).toBe("Onbekend profiel");
    expect(candidateDisplayName({ name: "   " })).toBe("Onbekend profiel");
  });
});

describe("candidateMeta", () => {
  it("zet functie en land achter elkaar", () => {
    expect(candidateMeta({ headline: "Inspecteur", country: "Nederland" })).toBe("Inspecteur · Nederland");
  });

  it("laat een leeg deel weg", () => {
    expect(candidateMeta({ headline: "", country: "België" })).toBe("België");
  });

  it("geeft een melding als er niets bekend is", () => {
    expect(candidateMeta({ headline: "", country: " " })).toBe("Weinig gegevens bekend.");
  });
});

describe("sortByScore", () => {
  it("zet de hoogste score eerst en kandidaten zonder score achteraan", () => {
    const sorted = sortByScore([{ score: 40 }, { score: null }, { score: 91 }, { score: 0 }]);
    expect(sorted.map((c) => c.score)).toEqual([91, 40, 0, null]);
  });

  it("verandert de lijst die je meegeeft niet", () => {
    const input = [{ score: 1 }, { score: 2 }];
    sortByScore(input);
    expect(input.map((c) => c.score)).toEqual([1, 2]);
  });
});
