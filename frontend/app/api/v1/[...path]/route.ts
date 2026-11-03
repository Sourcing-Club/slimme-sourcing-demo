import type { NextRequest } from "next/server";
import { backendUrl } from "@/lib/backend-url";

// Doorgeefluik naar de backend voor lokaal draaien (docker compose).
// De browser praat altijd met dezelfde origin (/api/v1), zodat de sessiecookie (HTTPOnly) gewoon werkt.
// Op Dokploy stuurt de reverse proxy /api al rechtstreeks naar de backend; dan komt hier niets binnen.

const FORWARD_REQUEST_HEADERS = ["accept", "content-type", "cookie", "x-correlation-id"];
const FORWARD_RESPONSE_HEADERS = ["content-type", "cache-control", "x-correlation-id", "location"];

function problem(status: number, title: string) {
  return Response.json(
    { type: "about:blank", title, status, correlationId: crypto.randomUUID() },
    { status, headers: { "Content-Type": "application/problem+json" } },
  );
}

async function proxy(request: NextRequest, context: RouteContext<"/api/v1/[...path]">): Promise<Response> {
  const { path } = await context.params;
  if (!process.env.BACKEND_URL) return problem(503, "De backend is niet ingesteld");
  const target = backendUrl(path, request.nextUrl.search);
  if (!target) return problem(404, "Niet gevonden");

  const headers = new Headers();
  for (const name of FORWARD_REQUEST_HEADERS) {
    const value = request.headers.get(name);
    if (value) headers.set(name, value);
  }

  const hasBody = request.method !== "GET" && request.method !== "HEAD";
  let response: Response;
  try {
    response = await fetch(target, {
      method: request.method,
      headers,
      body: hasBody ? await request.arrayBuffer() : undefined,
      redirect: "manual",
      cache: "no-store",
    });
  } catch {
    return problem(502, "De backend is niet bereikbaar");
  }

  const responseHeaders = new Headers();
  for (const name of FORWARD_RESPONSE_HEADERS) {
    const value = response.headers.get(name);
    if (value) responseHeaders.set(name, value);
  }
  for (const cookie of response.headers.getSetCookie()) responseHeaders.append("set-cookie", cookie);

  return new Response(response.body, { status: response.status, headers: responseHeaders });
}

export const GET = proxy;
export const POST = proxy;
export const PATCH = proxy;
export const PUT = proxy;
export const DELETE = proxy;
