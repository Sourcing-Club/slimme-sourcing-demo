import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { queryKeys } from "@/api/query-keys";
import type { Candidate } from "@/api/types";
import { SEARCH_ID_WITH_CANDIDATES, testCandidates, XSS_PAYLOAD } from "@/mocks/data";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { CandidateDetail } from "./CandidateDetail";

const SEARCH_ID = SEARCH_ID_WITH_CANDIDATES;
const REVIEW_HREF = `/searches/${SEARCH_ID}/review`;

function renderDetail(candidateId: string) {
  return renderWithQuery(<CandidateDetail searchId={SEARCH_ID} candidateId={candidateId} />);
}

const nameHeading = (name: string) => screen.findByRole("heading", { level: 1, name });
const decisionPanel = () => screen.getByRole("complementary", { name: "Jouw besluit" });

function failPatch(correlationId: string) {
  server.use(
    http.patch("*/api/v1/candidates/:candidateId", () =>
      HttpResponse.json(
        { type: "about:blank", title: "Besluit opslaan is mislukt", status: 500, correlationId },
        { status: 500, headers: { "Content-Type": "application/problem+json" } },
      ),
    ),
  );
}

describe("CandidateDetail", () => {
  it("toont eerst een laadstatus en daarna naam, functie, plaats, score, uitleg, eisen, gegevens, samenvatting en profieltekst", async () => {
    renderDetail("kand-sterk");
    expect(screen.getByText("Kandidaat wordt geladen…")).toBeInTheDocument();

    expect(await nameHeading("Lotte Voorbeeld")).toBeInTheDocument();
    expect(screen.getByText("Levensmiddelentechnoloog, voedselveiligheid · Gent, België")).toBeInTheDocument();
    expect(screen.getByText("91 van 100")).toBeInTheDocument();
    expect(screen.getByText(/Voldoet aan alle harde eisen/)).toBeInTheDocument();
    expect(screen.getByText("Minstens 3 jaar ervaring met inspecties")).toBeInTheDocument();
    expect(screen.getByText("Het diploma staat op het profiel.")).toBeInTheDocument(); // uitleg per eis: alleen hier
    expect(screen.getByText("Bachelor Voedingsmiddelentechnologie, Hogeschool Voorbeeld (fictief)")).toBeInTheDocument();
    expect(screen.getByText(/ervaring in hygiëne-inspecties/)).toBeInTheDocument();
    expect(screen.getByText(/Werkt bij een \(fictief\) keuringsinstituut/)).toBeInTheDocument();
  });

  it("toont het kruimelpad met de vacature en de kandidaat als huidige pagina", async () => {
    renderDetail("kand-sterk");
    await nameHeading("Lotte Voorbeeld");

    const nav = screen.getByRole("navigation", { name: "Kruimelpad" });
    await within(nav).findByRole("link", { name: "Inspecteur voedselveiligheid" });
    expect(within(nav).getAllByRole("link").map((link) => link.textContent)).toEqual([
      "Mijn zoekopdrachten",
      "Inspecteur voedselveiligheid",
      "Kandidaten beoordelen",
      "Lotte Voorbeeld",
    ]);
    expect(within(nav).getByRole("link", { name: "Lotte Voorbeeld" })).toHaveAttribute("aria-current", "page");
    expect(await screen.findByText("Kandidaat voor Inspecteur voedselveiligheid")).toBeInTheDocument();
  });

  it("heeft koppen in een logische volgorde: één h1, dan de inhoud en het besluit als h2", async () => {
    renderDetail("kand-sterk");
    await nameHeading("Lotte Voorbeeld");

    expect(screen.getAllByRole("heading").map((heading) => `${heading.tagName} ${heading.textContent}`)).toEqual([
      "H1 Lotte Voorbeeld",
      "H2 Waarom voorgesteld",
      "H2 Eisen uit de vacature",
      "H2 Over het profiel",
      "H2 Samenvatting",
      "H2 Tekst van het profiel",
      "H2 Jouw besluit",
    ]);
  });

  it("geeft elke AI-tekst een AI-label: score, uitleg, eisen (blok en elke uitleg) en samenvatting", async () => {
    const { container } = renderDetail("kand-sterk"); // 1 + 1 + (1 + 3 eisen) + 1
    await nameHeading("Lotte Voorbeeld");

    expect(container.querySelectorAll("[data-ai-label]")).toHaveLength(7);
  });

  it("opent bronnen in een nieuw venster met rel='noopener noreferrer'", async () => {
    renderDetail("kand-sterk");
    await nameHeading("Lotte Voorbeeld");

    const external = screen.getAllByRole("link").filter((link) => link.getAttribute("target") === "_blank");
    expect(external.length).toBeGreaterThan(0);
    for (const link of external) {
      expect(link).toHaveAttribute("rel", "noopener noreferrer");
      expect(link.getAttribute("href")).toMatch(/^https:\/\//);
    }
  });

  it("toont een XSS-payload in functie, uitleg, samenvatting, eis, gegevens en profieltekst als platte tekst", async () => {
    const { container } = renderDetail("kand-xss");
    await nameHeading("Sanne Testgeval");

    // functie + uitleg + samenvatting + eis + opleiding + profieltekst
    expect(container.textContent?.split(XSS_PAYLOAD).length).toBe(7);
    expect(document.querySelector("script")).toBeNull();
    expect(document.querySelector("img")).toBeNull();
    expect(screen.queryByText("Ervaren", { selector: "b" })).toBeNull(); // <b> uit de samenvatting is tekst gebleven
  });

  it("maakt een javascript:- of http:-bron niet klikbaar", async () => {
    renderDetail("kand-links");
    await nameHeading("Eva Fictief");

    const hrefs = screen.getAllByRole("link").map((link) => link.getAttribute("href") ?? "");
    expect(hrefs.some((href) => href.startsWith("javascript:") || href.startsWith("http:"))).toBe(false);
    // 2 onveilige bronnen: elk 1 keer bij een eis en 1 keer bij "Gevonden via".
    expect(screen.getAllByText("(bron niet te openen)")).toHaveLength(4);
  });

  it("toont geen e-mailadres, ook niet als de backend er per ongeluk één meestuurt", async () => {
    const withEmail = { ...testCandidates[0], email: "lotte@voorbeeld.example" } as Candidate;
    server.use(http.get("*/api/v1/candidates/kand-sterk", () => HttpResponse.json(withEmail)));
    const { container } = renderDetail("kand-sterk");
    await nameHeading("Lotte Voorbeeld");

    expect(container.textContent).not.toContain("lotte@voorbeeld.example");
  });

  it("toont een kandidaat zonder AI-velden met één zin uitleg, de gegevens en de bron, zonder lege AI-blokken", async () => {
    const { container } = renderDetail("kand-zonder-ai");
    await nameHeading("Noor Neppers");

    expect(container.querySelector("[data-ai-label]")).toBeNull();
    expect(screen.getByText(/Nog niet beoordeeld door AI/)).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Waarom voorgesteld" })).toBeNull();
    expect(screen.queryByRole("heading", { name: "Samenvatting" })).toBeNull();
    expect(screen.getByText("Mbo Laboratoriumtechniek (fictief)")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /ORCID-profiel/ })).toHaveAttribute("href", "https://orcid.example/0000-0000-0000-0009");
  });

  it("toont een privéprofiel zonder naam en zonder bronnen", async () => {
    renderDetail("kand-prive");

    expect(await nameHeading("Onbekend profiel")).toBeInTheDocument();
    // Bij "Gevonden via" (en bij de eis, die ook geen bron heeft).
    expect(screen.getByText("Gevonden via", { selector: "dt" }).nextElementSibling).toHaveTextContent("Geen bron bekend.");
    expect(screen.getByText("De bron heeft geen profieltekst.")).toBeInTheDocument();
  });

  describe("besluit", () => {
    it("keurt goed vanaf dit scherm, blijft hier, opent de mail en werkt ook de lijst van scherm 5 bij", async () => {
      const user = userEvent.setup();
      const { queryClient } = renderDetail("kand-sterk");
      await nameHeading("Lotte Voorbeeld");
      expect(within(decisionPanel()).queryByRole("textbox", { name: /Mailvoorstel/ })).toBeNull();

      await user.click(within(decisionPanel()).getByRole("button", { name: /Goedkeuren/ }));

      expect(await screen.findByText("Goedgekeurd", { selector: ".decision-badge" })).toBeInTheDocument();
      expect(within(decisionPanel()).getByText("Benaderingsmail bekijken en aanpassen").closest("details")).toHaveAttribute("open");
      expect(within(decisionPanel()).getByRole("textbox", { name: /Mailvoorstel/ })).toBeInTheDocument();
      await waitFor(() =>
        expect(
          queryClient.getQueryData<Candidate[]>(queryKeys.candidates(SEARCH_ID))?.find((c) => c.id === "kand-sterk")?.decision,
        ).toBe("approved"),
      );
    });

    it("zegt na afwijzen dat de kandidaat is verwijderd, met de focus daarop, en biedt de volgende kandidaat aan", async () => {
      const user = userEvent.setup();
      const { queryClient } = renderDetail("kand-twijfel"); // 64: na kand-xss (72), vóór kand-links (58)
      await nameHeading("Pieter Proefpersoon");
      await within(decisionPanel()).findByRole("navigation", { name: "Andere kandidaten" });

      await user.click(within(decisionPanel()).getByRole("button", { name: /Afwijzen/ }));

      const done = await screen.findByText("Pieter Proefpersoon is afgewezen en verwijderd. Deze kandidaat komt niet in de export.");
      await waitFor(() => expect(done).toHaveFocus());
      expect(screen.getByRole("link", { name: "Volgende kandidaat: Eva Fictief" })).toHaveAttribute(
        "href",
        `/searches/${SEARCH_ID}/candidates/kand-links`,
      );
      expect(screen.getAllByRole("link", { name: "Terug naar alle kandidaten" })[0]).toHaveAttribute("href", REVIEW_HREF);
      expect(screen.queryByRole("button")).toBeNull();
      await waitFor(() =>
        expect(queryClient.getQueryData<Candidate[]>(queryKeys.candidates(SEARCH_ID))?.some((c) => c.id === "kand-twijfel")).toBe(false),
      );
    });

    it("blijft op het profiel en toont een melding met foutcode als afwijzen mislukt", async () => {
      failPatch("test-0061");
      const user = userEvent.setup();
      renderDetail("kand-twijfel");
      await nameHeading("Pieter Proefpersoon");

      await user.click(within(decisionPanel()).getByRole("button", { name: /Afwijzen/ }));

      expect(await screen.findByText("Besluit opslaan is mislukt")).toBeInTheDocument();
      expect(screen.getByText("Foutcode: test-0061")).toBeInTheDocument();
      expect(screen.queryByText(/is afgewezen en verwijderd/)).toBeNull();
      expect(within(decisionPanel()).getByRole("button", { name: /Afwijzen/ })).toBeEnabled();
    });
  });

  describe("vorige en volgende kandidaat", () => {
    it("toont de plek in de lijst en linkt naar de volgende, in de volgorde van scherm 5", async () => {
      renderDetail("kand-sterk"); // hoogste score: de eerste
      await nameHeading("Lotte Voorbeeld");

      const pager = await within(decisionPanel()).findByRole("navigation", { name: "Andere kandidaten" });
      expect(within(pager).getByText(`Kandidaat 1 van ${testCandidates.length}`)).toBeInTheDocument();
      expect(within(pager).getByRole("link", { name: /Volgende kandidaat/ })).toHaveAttribute(
        "href",
        `/searches/${SEARCH_ID}/candidates/kand-naam-nl`, // 77
      );
      expect(within(pager).queryByRole("link", { name: /Vorige kandidaat/ })).toBeNull();
    });

    it("heeft bij de laatste kandidaat alleen een vorige", async () => {
      renderDetail("kand-zonder-ai"); // geen score: achteraan
      await nameHeading("Noor Neppers");

      const pager = await within(decisionPanel()).findByRole("navigation", { name: "Andere kandidaten" });
      expect(within(pager).queryByRole("link", { name: /Volgende kandidaat/ })).toBeNull();
      expect(within(pager).getByRole("link", { name: /Vorige kandidaat/ })).toHaveAttribute(
        "href",
        `/searches/${SEARCH_ID}/candidates/kand-prive`, // 20
      );
    });
  });

  it("toont een nette melding en een link terug als de kandidaat niet (meer) bestaat (404)", async () => {
    renderDetail("bestaat-niet");

    expect(await screen.findByText("Deze kandidaat is er niet (meer)")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Terug naar alle kandidaten" })).toHaveAttribute("href", REVIEW_HREF);
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("toont de foutcode bij een andere fout van de server", async () => {
    server.use(
      http.get("*/api/v1/candidates/:candidateId", () =>
        HttpResponse.json(
          { type: "about:blank", title: "Er ging iets mis op de server", status: 500, correlationId: "test-0062" },
          { status: 500, headers: { "Content-Type": "application/problem+json" } },
        ),
      ),
    );
    renderDetail("kand-sterk");

    expect(await screen.findByText("Er ging iets mis op de server")).toBeInTheDocument();
    expect(screen.getByText("Foutcode: test-0062")).toBeInTheDocument();
  });
});
