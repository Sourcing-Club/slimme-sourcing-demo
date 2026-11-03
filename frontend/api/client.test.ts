import { describe, expect, it } from "vitest";
import { http, HttpResponse } from "msw";
import { server } from "@/mocks/server";
import { ApiError, apiFetch, isApiError, toErrorMessageProps } from "./client";

const url = (path: string) => `*/api/v1${path}`;

async function catchError(promise: Promise<unknown>): Promise<ApiError> {
  try {
    await promise;
  } catch (error) {
    if (isApiError(error)) return error;
    throw error;
  }
  throw new Error("verwachtte een ApiError");
}

describe("apiFetch", () => {
  it("geeft de JSON terug bij een geslaagd verzoek", async () => {
    server.use(http.get(url("/ping"), () => HttpResponse.json({ ok: true })));
    await expect(apiFetch<{ ok: boolean }>("/ping")).resolves.toEqual({ ok: true });
  });

  it("stuurt een body als JSON en gebruikt de juiste methode", async () => {
    let received: { method: string; contentType: string | null; body: unknown } | undefined;
    server.use(
      http.patch(url("/ding/1"), async ({ request }) => {
        received = { method: request.method, contentType: request.headers.get("content-type"), body: await request.json() };
        return HttpResponse.json({ id: "1" });
      }),
    );

    await apiFetch("/ding/1", { method: "PATCH", body: { decision: "approved" } });

    expect(received).toEqual({ method: "PATCH", contentType: "application/json", body: { decision: "approved" } });
  });

  // Alleen tekstvelden: een bestand uit jsdom komt niet goed door de fetch van Node (alleen in tests).
  it("stuurt FormData als multipart in plaats van JSON", async () => {
    let received: { contentType: string | null; title: unknown } | undefined;
    server.use(
      http.post(url("/upload"), async ({ request }) => {
        const form = await request.formData();
        received = { contentType: request.headers.get("content-type"), title: form.get("title") };
        return HttpResponse.json({ id: "1" });
      }),
    );
    const body = new FormData();
    body.append("title", "Testvacature");

    await apiFetch("/upload", { method: "POST", body });

    expect(received?.contentType).toMatch(/^multipart\/form-data; boundary=/);
    expect(received?.title).toBe("Testvacature");
  });

  it("geeft undefined terug bij 204 No Content", async () => {
    server.use(http.delete(url("/ding/1"), () => new HttpResponse(null, { status: 204 })));
    await expect(apiFetch("/ding/1", { method: "DELETE" })).resolves.toBeUndefined();
  });

  it("maakt van problem+json een ApiError met titel, detail en correlationId", async () => {
    server.use(
      http.get(url("/stuk"), () =>
        HttpResponse.json(
          { title: "Kandidaat niet gevonden", status: 404, detail: "Al verwijderd.", correlationId: "abc-123" },
          { status: 404, headers: { "Content-Type": "application/problem+json" } },
        ),
      ),
    );

    const error = await catchError(apiFetch("/stuk"));

    expect(error.status).toBe(404);
    expect(error.title).toBe("Kandidaat niet gevonden");
    expect(error.detail).toBe("Al verwijderd.");
    expect(error.correlationId).toBe("abc-123");
  });

  it("valt terug op de header X-Correlation-Id en een Nederlandse titel als de body geen JSON is", async () => {
    server.use(
      http.get(url("/stuk"), () =>
        new HttpResponse("Internal Server Error", { status: 500, headers: { "X-Correlation-Id": "kop-999" } }),
      ),
    );

    const error = await catchError(apiFetch("/stuk"));

    expect(error.status).toBe(500);
    expect(error.title).toBe("Er ging iets mis op de server");
    expect(error.correlationId).toBe("kop-999");
  });

  it("geeft status 0 als de server niet bereikbaar is", async () => {
    server.use(http.get(url("/weg"), () => HttpResponse.error()));

    const error = await catchError(apiFetch("/weg"));

    expect(error.status).toBe(0);
    expect(error.title).toBe("Geen verbinding met de server");
  });

  it("geeft een afgebroken verzoek door als AbortError (geen ApiError)", async () => {
    server.use(http.get(url("/traag"), async () => new Promise(() => {})));
    const controller = new AbortController();
    const promise = apiFetch("/traag", { signal: controller.signal });
    controller.abort();

    await expect(promise).rejects.toMatchObject({ name: "AbortError" });
  });
});

describe("toErrorMessageProps", () => {
  it("haalt titel, detail en correlationId uit een ApiError", () => {
    const error = new ApiError({ status: 500, title: "Mis", detail: "Uitleg", correlationId: "c-1" });
    expect(toErrorMessageProps(error)).toEqual({ title: "Mis", detail: "Uitleg", correlationId: "c-1" });
  });

  it("toont geen technische details van een onbekende fout", () => {
    expect(toErrorMessageProps(new Error("TypeError: x is undefined"), "Laden mislukt")).toEqual({ title: "Laden mislukt" });
  });
});
