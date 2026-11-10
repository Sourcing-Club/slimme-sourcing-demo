// @vitest-environment node
import { NextRequest } from "next/server";
// In Next 16.4 heet deze helper nog `doesMiddlewareMatch` (de docs noemen al `doesProxyMatch`).
import { getRewrittenUrl, isRewrite, unstable_doesMiddlewareMatch } from "next/experimental/testing/server";
import { afterEach, describe, expect, it, vi } from "vitest";
import { config, proxy } from "./proxy";

afterEach(() => {
  vi.unstubAllEnvs();
  vi.restoreAllMocks();
});

describe("proxy naar de backend", () => {
  it("stuurt /api/v1 met pad en zoekvraag door naar BACKEND_URL", () => {
    vi.stubEnv("BACKEND_URL", "http://backend:8000");

    const response = proxy(new NextRequest("http://localhost:3000/api/v1/searches?status=done"));

    expect(isRewrite(response)).toBe(true);
    expect(getRewrittenUrl(response)).toBe("http://backend:8000/api/v1/searches?status=done");
  });

  it("blijft op de host van BACKEND_URL, ook bij een pad dat met // begint", () => {
    vi.stubEnv("BACKEND_URL", "http://backend:8000");

    const response = proxy(new NextRequest("http://localhost:3000//evil.example/api/v1/searches"));

    expect(new URL(getRewrittenUrl(response) ?? "").host).toBe("backend:8000");
  });

  it("gebruikt bij npm run dev zonder BACKEND_URL de backend op localhost:8000", () => {
    vi.stubEnv("BACKEND_URL", "");
    vi.stubEnv("NODE_ENV", "development");

    const response = proxy(new NextRequest("http://localhost:3000/api/v1/auth/me"));

    expect(getRewrittenUrl(response)).toBe("http://localhost:8000/api/v1/auth/me");
  });

  it("geeft 503 als BACKEND_URL ontbreekt buiten npm run dev", () => {
    vi.stubEnv("BACKEND_URL", "");
    vi.stubEnv("NODE_ENV", "production");
    vi.spyOn(console, "error").mockImplementation(() => {});

    const response = proxy(new NextRequest("http://localhost:3000/api/v1/searches"));

    expect(isRewrite(response)).toBe(false);
    expect(response.status).toBe(503);
  });

  it("draait alleen voor /api/v1, niet voor de pagina's", () => {
    expect(unstable_doesMiddlewareMatch({ config, url: "/api/v1/searches" })).toBe(true);
    expect(unstable_doesMiddlewareMatch({ config, url: "/api/v1" })).toBe(true);
    expect(unstable_doesMiddlewareMatch({ config, url: "/searches" })).toBe(false);
    expect(unstable_doesMiddlewareMatch({ config, url: "/api/v10/searches" })).toBe(false);
  });
});
