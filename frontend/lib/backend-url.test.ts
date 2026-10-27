import { describe, expect, it } from "vitest";
import { backendUrl } from "./backend-url";

const BASE = "http://backend:8000";

describe("backendUrl", () => {
  it("bouwt de URL onder /api/v1 met de zoekparameters", () => {
    expect(backendUrl(["searches", "zoek-001"], "?page=2", BASE)?.toString()).toBe(
      "http://backend:8000/api/v1/searches/zoek-001?page=2",
    );
  });

  it("geeft null zonder ingestelde backend", () => {
    expect(backendUrl(["searches"], "", undefined)).toBeNull();
  });

  it("weigert paden die buiten /api/v1 kunnen komen", () => {
    expect(backendUrl(["..", "admin"], "", BASE)).toBeNull();
    expect(backendUrl(["."], "", BASE)).toBeNull();
    expect(backendUrl(["a/b"], "", BASE)).toBeNull();
    expect(backendUrl(["a\\b"], "", BASE)).toBeNull();
    expect(backendUrl([""], "", BASE)).toBeNull();
    expect(backendUrl([], "", BASE)).toBeNull();
  });

  it("codeert bijzondere tekens in een pad-deel", () => {
    expect(backendUrl(["candidates", "a b?c"], "", BASE)?.pathname).toBe("/api/v1/candidates/a%20b%3Fc");
  });

  it("blijft altijd op de ingestelde backend, ook met een vreemd pad-deel", () => {
    expect(backendUrl(["//evil.example"], "", BASE)).toBeNull();
    expect(backendUrl(["http:", "evil.example"], "", BASE)?.host).toBe("backend:8000");
  });
});
