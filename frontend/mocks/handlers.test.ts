import { describe, expect, it } from "vitest";
import { isApiError } from "@/api/client";
import { getCandidate, getCandidates, getExportData, getSearch, getSearches, updateCandidate } from "@/api/endpoints";
import { PROMPT_INJECTION, SEARCH_ID, SEARCH_ID_SERVER_ERROR, SEARCH_ID_SOURCE_FAILED, XSS_PAYLOAD, candidates } from "./data";
import { POLLS_UNTIL_DONE } from "./handlers";

// De nep-backend moet zich gedragen zoals we van de echte backend verwachten.
// Anders testen de schermen tegen iets wat niet bestaat.

async function pollUntilDone(searchId: string) {
  let search = await getSearch(searchId);
  for (let i = 1; i < POLLS_UNTIL_DONE; i++) search = await getSearch(searchId);
  return search;
}

describe("nepdata", () => {
  it("bevat de lastige testgevallen uit 05-testen-met-ai.md", () => {
    const texts = candidates.flatMap((c) => [c.profileText, c.summary, c.explanation]);
    expect(texts.some((t) => t.includes(XSS_PAYLOAD))).toBe(true);
    expect(texts).toContain(PROMPT_INJECTION);
    expect(candidates.some((c) => c.sources.some((s) => s.url.startsWith("javascript:")))).toBe(true);
    expect(candidates.some((c) => c.sources.some((s) => s.url.startsWith("http:")))).toBe(true);
    expect(candidates.some((c) => c.sources.length === 0 && c.summary === "")).toBe(true);

    const sameName = candidates.filter((c) => c.name === "Jan Jansen-Fictief");
    expect(new Set(sameName.map((c) => c.country)).size).toBe(2);
  });

  it("gebruikt alleen gereserveerde .example-domeinen voor links (geen echte profielen)", () => {
    for (const source of candidates.flatMap((c) => c.sources)) {
      if (source.url.startsWith("javascript:")) continue;
      expect(new URL(source.url).hostname.endsWith(".example")).toBe(true);
    }
  });

  it("bevat geen e-mailadressen", () => {
    expect(JSON.stringify(candidates)).not.toMatch(/[\w.+-]+@[\w-]+\.[\w.]+/);
  });
});

describe("nep-backend", () => {
  it("geeft het overzicht van zoekopdrachten zonder bronstatus", async () => {
    const searches = await getSearches();
    expect(searches.map((s) => s.id)).toEqual([SEARCH_ID, SEARCH_ID_SOURCE_FAILED, SEARCH_ID_SERVER_ERROR]);
    expect(searches[0]).not.toHaveProperty("sources");
  });

  it("laat een lopende zoekopdracht na een paar keer pollen klaar zijn", async () => {
    const first = await getSearch(SEARCH_ID);
    expect(first.status).toBe("running");
    expect(await getCandidates(SEARCH_ID)).toEqual([]);

    const done = await pollUntilDone(SEARCH_ID);
    expect(done.status).toBe("done");
    expect(done.sources.every((s) => s.status === "done")).toBe(true);
    expect(done.candidateCount).toBeGreaterThan(0);
  });

  it("toont een uitgevallen bron terwijl de andere bron resultaten heeft", async () => {
    const search = await getSearch(SEARCH_ID_SOURCE_FAILED);
    expect(search.sources.find((s) => s.source === "linkedin")?.status).toBe("failed");
    expect(search.sources.find((s) => s.source === "orcid")?.candidateCount).toBe(1);
  });

  it("geeft een serverfout als problem+json met correlationId", async () => {
    const error = await getSearch(SEARCH_ID_SERVER_ERROR).catch((e: unknown) => e);
    expect(isApiError(error) && error.status).toBe(500);
    expect(isApiError(error) && error.correlationId).toMatch(/^mock-/);
  });

  it("slaat goedkeuren op en zet de kandidaat in de export", async () => {
    await pollUntilDone(SEARCH_ID);
    const updated = await updateCandidate("kand-sterk", { decision: "approved" });
    expect(updated.decision).toBe("approved");

    const exported = await getExportData(SEARCH_ID);
    expect(exported.candidates.map((c) => c.id)).toEqual(["kand-sterk"]);
  });

  it("verwijdert een afgewezen kandidaat direct", async () => {
    await pollUntilDone(SEARCH_ID);
    await updateCandidate("kand-twijfel", { decision: "rejected" });

    expect((await getCandidates(SEARCH_ID)).map((c) => c.id)).not.toContain("kand-twijfel");
    const error = await getCandidate("kand-twijfel").catch((e: unknown) => e);
    expect(isApiError(error) && error.status).toBe(404);
  });

  it("zet nooit een open of afgewezen kandidaat in de export", async () => {
    await pollUntilDone(SEARCH_ID);
    await updateCandidate("kand-sterk", { decision: "approved" });
    await updateCandidate("kand-xss", { decision: "rejected" });

    const exported = await getExportData(SEARCH_ID);
    expect(exported.candidates.every((c) => c.decision === "approved")).toBe(true);
  });

  it("onthoudt een aangepaste mail en markeert hem als door de recruiter aangepast", async () => {
    const updated = await updateCandidate("kand-sterk", { mailDraft: "Eigen tekst" });
    expect(updated.mailDraft).toBe("Eigen tekst");
    expect(updated.mailDraftEditedByUser).toBe(true);
  });

  it("weigert een ongeldig besluit (de app kan niet zelf iets anders verzinnen)", async () => {
    const error = await updateCandidate("kand-sterk", { decision: "open" as never }).catch((e: unknown) => e);
    expect(isApiError(error) && error.status).toBe(422);
  });
});
