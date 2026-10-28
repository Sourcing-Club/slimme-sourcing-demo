// @vitest-environment node
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { NextRequest } from "next/server";
import { http, HttpResponse } from "msw";
import { server } from "@/mocks/server";
import { GET, PATCH } from "./route";

const context = (path: string[]) => ({ params: Promise.resolve({ path }) });

describe("doorgeefluik /api/v1 → backend", () => {
  const original = process.env.BACKEND_URL;
  beforeEach(() => {
    process.env.BACKEND_URL = "http://backend.test:8000";
  });
  afterEach(() => {
    process.env.BACKEND_URL = original;
  });

  it("geeft het antwoord van de backend door", async () => {
    server.use(http.get("http://backend.test:8000/api/v1/searches", () => HttpResponse.json([{ id: "zoek-x" }])));

    const response = await GET(new NextRequest("http://localhost:3000/api/v1/searches"), context(["searches"]));

    expect(response.status).toBe(200);
    expect(await response.json()).toEqual([{ id: "zoek-x" }]);
  });

  it("stuurt de sessiecookie en de body mee, en geeft Set-Cookie terug", async () => {
    let seen: { cookie: string | null; body: unknown } | undefined;
    server.use(
      http.patch("http://backend.test:8000/api/v1/candidates/k1", async ({ request }) => {
        seen = { cookie: request.headers.get("cookie"), body: await request.json() };
        return HttpResponse.json({ id: "k1" }, { headers: { "Set-Cookie": "session=nieuw; HttpOnly; Path=/" } });
      }),
    );

    const request = new NextRequest("http://localhost:3000/api/v1/candidates/k1", {
      method: "PATCH",
      headers: { cookie: "session=abc", "content-type": "application/json" },
      body: JSON.stringify({ decision: "approved" }),
    });
    const response = await PATCH(request, context(["candidates", "k1"]));

    expect(seen).toEqual({ cookie: "session=abc", body: { decision: "approved" } });
    expect(response.headers.getSetCookie()).toEqual(["session=nieuw; HttpOnly; Path=/"]);
  });

  it("geeft een problem+json-fout als de backend niet bereikbaar is", async () => {
    server.use(http.get("http://backend.test:8000/api/v1/searches", () => HttpResponse.error()));

    const response = await GET(new NextRequest("http://localhost:3000/api/v1/searches"), context(["searches"]));

    expect(response.status).toBe(502);
    expect(response.headers.get("content-type")).toContain("application/problem+json");
    expect(await response.json()).toMatchObject({ title: "De backend is niet bereikbaar", correlationId: expect.any(String) });
  });

  it("weigert zonder ingestelde backend", async () => {
    delete process.env.BACKEND_URL;
    const response = await GET(new NextRequest("http://localhost:3000/api/v1/searches"), context(["searches"]));
    expect(response.status).toBe(503);
  });

  it("geeft 404 bij een pad dat buiten /api/v1 wil (en stuurt niets door)", async () => {
    const response = await GET(new NextRequest("http://localhost:3000/api/v1/x"), context(["..", "admin"]));
    expect(response.status).toBe(404);
  });
});
