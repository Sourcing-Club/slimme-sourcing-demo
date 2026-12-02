import { screen, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { XSS_PAYLOAD } from "@/mocks/data";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { SEARCH_FALLBACK_LABEL, SearchBreadcrumb } from "./SearchBreadcrumb";
import { SearchPageHeader } from "./SearchPageHeader";

const SEARCH_ID = "zoek-001"; // "Inspecteur voedselveiligheid" in de nep-backend

function crumbs() {
  const nav = screen.getByRole("navigation", { name: "Kruimelpad" });
  return within(nav).getAllByRole("link");
}

describe("SearchBreadcrumb", () => {
  it("toont Mijn zoekopdrachten › vacature › de stappen erna, met links naar elke stap", async () => {
    renderWithQuery(
      <SearchBreadcrumb
        searchId={SEARCH_ID}
        trail={[
          { label: "Kandidaten beoordelen", href: `/searches/${SEARCH_ID}/review` },
          { label: "Lotte Voorbeeld", href: `/searches/${SEARCH_ID}/candidates/kand-sterk` },
        ]}
      />,
    );

    await screen.findByRole("link", { name: "Inspecteur voedselveiligheid" });
    expect(crumbs().map((link) => [link.textContent, link.getAttribute("href")])).toEqual([
      ["Mijn zoekopdrachten", "/searches"],
      ["Inspecteur voedselveiligheid", `/searches/${SEARCH_ID}`],
      ["Kandidaten beoordelen", `/searches/${SEARCH_ID}/review`],
      ["Lotte Voorbeeld", `/searches/${SEARCH_ID}/candidates/kand-sterk`],
    ]);
  });

  it("zet aria-current='page' alleen op de laatste stap: de pagina waar je bent", async () => {
    renderWithQuery(<SearchBreadcrumb searchId={SEARCH_ID} trail={[{ label: "Kandidaten beoordelen", href: "/searches/zoek-001/review" }]} />);
    await screen.findByRole("link", { name: "Inspecteur voedselveiligheid" });

    // NL Design System zet op de andere stappen aria-current="false" (geldig ARIA: niet de huidige pagina).
    expect(crumbs().map((link) => link.getAttribute("aria-current") === "page")).toEqual([false, false, true]);
  });

  it("maakt de vacature de huidige pagina als er geen stappen na komen (scherm 4)", async () => {
    renderWithQuery(<SearchBreadcrumb searchId={SEARCH_ID} />);
    expect(await screen.findByRole("link", { name: "Inspecteur voedselveiligheid" })).toHaveAttribute("aria-current", "page");
  });

  it("toont 'Zoekopdracht' zolang de vacature niet bekend is, en ook als laden mislukt", async () => {
    server.use(
      http.get("*/api/v1/searches/:searchId", () =>
        HttpResponse.json(
          { title: "Er ging iets mis op de server", status: 500 },
          { status: 500, headers: { "Content-Type": "application/problem+json" } },
        ),
      ),
    );
    renderWithQuery(<SearchBreadcrumb searchId={SEARCH_ID} />);

    expect(screen.getByRole("link", { name: SEARCH_FALLBACK_LABEL })).toHaveAttribute("href", `/searches/${SEARCH_ID}`);
    // Na de fout blijft het pad bruikbaar.
    expect(await screen.findByRole("link", { name: SEARCH_FALLBACK_LABEL })).toBeInTheDocument();
  });

  it("toont HTML in de vacaturetitel als platte tekst", async () => {
    server.use(
      http.get("*/api/v1/searches/:searchId", () =>
        HttpResponse.json({
          id: SEARCH_ID,
          vacancyTitle: XSS_PAYLOAD,
          status: "done",
          candidateCount: 0,
          createdAt: "2026-11-10T08:00:00Z",
          expiresAt: "2026-12-10T08:00:00Z",
          sources: [],
        }),
      ),
    );
    renderWithQuery(<SearchBreadcrumb searchId={SEARCH_ID} />);

    expect(await screen.findByText(XSS_PAYLOAD)).toBeInTheDocument();
    expect(document.querySelector("img, script")).toBeNull();
  });
});

describe("SearchPageHeader", () => {
  it("zet de vacature boven de kop, zodat duidelijk is bij welke vacature de pagina hoort", async () => {
    renderWithQuery(
      <SearchPageHeader
        searchId={SEARCH_ID}
        trail={[{ label: "Kandidaten beoordelen", href: `/searches/${SEARCH_ID}/review` }]}
        title="Kandidaten beoordelen"
      />,
    );

    expect(screen.getByRole("heading", { level: 1, name: "Kandidaten beoordelen" })).toBeInTheDocument();
    expect(await screen.findByText("Vacature: Inspecteur voedselveiligheid")).toBeInTheDocument();
    // Eén h1 en geen andere koppen: het kruimelpad zet geen eigen kop vóór de h1.
    expect(screen.getAllByRole("heading").map((heading) => heading.tagName)).toEqual(["H1"]);
  });
});
