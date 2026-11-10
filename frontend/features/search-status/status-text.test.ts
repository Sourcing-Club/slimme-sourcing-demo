import { describe, expect, it } from "vitest";
import type { SourceProgress } from "@/api/types";
import { candidateCountText, failedSources, progressText } from "./status-text";

const source = (methodId: string, status: SourceProgress["status"]): SourceProgress => ({
  methodId,
  name: methodId.toUpperCase(),
  status,
  candidateCount: 0,
});

describe("candidateCountText", () => {
  it("gebruikt enkelvoud bij 1 en meervoud bij 0 en meer", () => {
    expect(candidateCountText(1)).toBe("1 kandidaat");
    expect(candidateCountText(0)).toBe("0 kandidaten");
    expect(candidateCountText(12)).toBe("12 kandidaten");
  });
});

describe("failedSources", () => {
  it("geeft alleen de bronnen met een fout", () => {
    const failed = failedSources([source("orcid", "done"), source("github", "failed"), source("exa", "running")]);
    expect(failed.map((s) => s.methodId)).toEqual(["github"]);
  });
});

describe("progressText", () => {
  it("telt hoeveel bronnen klaar zijn zolang de zoekopdracht bezig is (een bron met een fout is ook klaar)", () => {
    const sources = [source("orcid", "done"), source("github", "failed"), source("exa", "running")];
    expect(progressText({ status: "running", candidateCount: 0, sources })).toBe(
      "De zoekopdracht is bezig. 2 van de 3 bronnen zijn klaar.",
    );
  });

  it("schrijft '1 van de 2 bronnen is klaar' in het enkelvoud", () => {
    const twoSources = [source("orcid", "done"), source("github", "running")];
    expect(progressText({ status: "running", candidateCount: 0, sources: twoSources })).toBe(
      "De zoekopdracht is bezig. 1 van de 2 bronnen is klaar.",
    );
  });

  it("telt niet bij één bron", () => {
    expect(progressText({ status: "running", candidateCount: 0, sources: [source("orcid", "running")] })).toBe(
      "De zoekopdracht is bezig.",
    );
  });

  it("noemt geen bronnen als de backend ze (nog) niet stuurt", () => {
    expect(progressText({ status: "running", candidateCount: 0, sources: [] })).toBe("De zoekopdracht is bezig.");
  });

  it("noemt het aantal kandidaten als de zoekopdracht klaar is", () => {
    expect(progressText({ status: "done", candidateCount: 3, sources: [] })).toBe(
      "De zoekopdracht is klaar. Er zijn 3 kandidaten gevonden.",
    );
    expect(progressText({ status: "done", candidateCount: 1, sources: [] })).toBe(
      "De zoekopdracht is klaar. Er is 1 kandidaat gevonden.",
    );
    expect(progressText({ status: "done", candidateCount: 0, sources: [] })).toBe(
      "De zoekopdracht is klaar. Er zijn geen kandidaten gevonden.",
    );
  });

  it("meldt een mislukte zoekopdracht", () => {
    expect(progressText({ status: "failed", candidateCount: 0, sources: [] })).toBe("De zoekopdracht is mislukt.");
  });
});
