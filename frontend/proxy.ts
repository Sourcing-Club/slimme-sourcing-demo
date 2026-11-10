import { NextResponse, type NextRequest } from "next/server";

/**
 * Stuurt /api/v1 door naar de backend. De browser praat zo altijd met dezelfde origin:
 * de sessiecookie (HTTPOnly) werkt zonder CORS.
 *
 * BACKEND_URL wordt bij elk verzoek gelezen, niet bij `next build`. Eén image werkt zo in
 * Docker Compose (http://backend:8000) en op een platform, zonder opnieuw te bouwen.
 */
export function proxy(request: NextRequest) {
  const base = process.env.BACKEND_URL || (process.env.NODE_ENV === "development" ? "http://localhost:8000" : "");
  if (!base) {
    // Alleen in de serverlog; de gebruiker krijgt de vaste tekst bij 503 (api/client.ts).
    console.error("BACKEND_URL is niet ingesteld: /api/v1 kan niet naar de backend.");
    return new NextResponse(null, { status: 503 });
  }

  // Host en poort komen altijd uit BACKEND_URL; uit het verzoek nemen we alleen pad en zoekvraag.
  const target = new URL(base);
  target.pathname = request.nextUrl.pathname;
  target.search = request.nextUrl.search;
  return NextResponse.rewrite(target);
}

export const config = {
  matcher: "/api/v1/:path*",
};
