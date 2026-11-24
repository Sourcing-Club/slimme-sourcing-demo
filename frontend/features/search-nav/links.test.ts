import { describe, expect, it } from "vitest";
import { candidateHref, exportHref, reviewHref, SEARCHES_HREF, searchHref } from "./links";

describe("links binnen een zoekopdracht", () => {
  it("geven de routes van scherm 2 t/m 7", () => {
    expect(SEARCHES_HREF).toBe("/searches");
    expect(searchHref("zoek-001")).toBe("/searches/zoek-001");
    expect(reviewHref("zoek-001")).toBe("/searches/zoek-001/review");
    expect(candidateHref("zoek-001", "kand-sterk")).toBe("/searches/zoek-001/candidates/kand-sterk");
    expect(exportHref("zoek-001")).toBe("/searches/zoek-001/export");
  });

  it("encoderen id's, zodat een vreemd id de route niet verandert", () => {
    expect(searchHref("a/b?c")).toBe("/searches/a%2Fb%3Fc");
    expect(candidateHref("zoek 1", "../admin")).toBe("/searches/zoek%201/candidates/..%2Fadmin");
  });
});
