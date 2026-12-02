import { describe, expect, it } from "vitest";
import type { SourceProgress } from "@/api/types";
import { candidateCountText, failedSources, progressText, searchMetaText } from "./status-text";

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

describe("searchMetaText", () => {
  const now = new Date("2026-11-24T12:00:00Z");
  const base = { createdAt: "2026-11-22T08:00:00Z", expiresAt: "2026-12-22T08:00:00Z" };

  it("noemt startdatum, zoekgebied en hoe lang de zoekopdracht nog bewaard wordt", () => {
    expect(searchMetaText({ ...base, region: "eu" }, now)).toBe("Gestart op 22-11-2026 · Zoekgebied: hele EU · Nog 28 dagen bewaard");
    expect(searchMetaText({ ...base, region: "nl" }, now)).toBe("Gestart op 22-11-2026 · Zoekgebied: Nederland · Nog 28 dagen bewaard");
  });

  it("laat het zoekgebied weg als de backend het niet stuurt", () => {
    expect(searchMetaText(base, now)).toBe("Gestart op 22-11-2026 · Nog 28 dagen bewaard");
  });

  it("gebruikt enkelvoud bij 1 dag en zegt het als hij vandaag wordt verwijderd", () => {
    expect(searchMetaText({ ...base, expiresAt: "2026-11-25T08:00:00Z" }, now)).toBe("Gestart op 22-11-2026 · Nog 1 dag bewaard");
    expect(searchMetaText({ ...base, expiresAt: "2026-11-24T08:00:00Z" }, now)).toBe("Gestart op 22-11-2026 · Wordt vandaag verwijderd");
  });
});
