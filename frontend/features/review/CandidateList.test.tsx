import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { delay, http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it } from "vitest";
import { PROMPT_INJECTION, SEARCH_ID_WITH_CANDIDATES, testCandidates, XSS_PAYLOAD } from "@/mocks/data";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { CandidateList } from "./CandidateList";

const SEARCH_ID = SEARCH_ID_WITH_CANDIDATES;

function fixture(id: string) {
  const candidate = testCandidates.find((c) => c.id === id);
  if (!candidate) throw new Error(`testkandidaat ${id} bestaat niet`);
  return candidate;
}

/** Laat de nep-backend alleen deze kandidaten teruggeven, in deze volgorde. Besluiten gaan nog via de gewone PATCH-route. */
function mockCandidates(ids: string[]) {
  server.use(http.get(`*/api/v1/searches/${SEARCH_ID}/candidates`, () => HttpResponse.json(ids.map(fixture))));
}

function failWith(method: "get" | "patch", path: string, title: string, correlationId: string, wait = 0) {
  server.use(
    http[method](path, async () => {
      // Een echte server antwoordt niet meteen: zo test je ook wat er tussendoor in beeld staat.
      if (wait > 0) await delay(wait);
      return HttpResponse.json(
        { type: "about:blank", title, status: 500, correlationId },
        { status: 500, headers: { "Content-Type": "application/problem+json" } },
      );
    }),
  );
}

const card = (name: string) => screen.findByRole("article", { name });

beforeEach(() => window.sessionStorage.clear());

describe("CandidateList", () => {
  it("toont eerst een laadstatus en daarna de kandidaten, hoogste score eerst", async () => {
    mockCandidates(["kand-twijfel", "kand-zonder-ai", "kand-sterk"]); // bewust in de verkeerde volgorde

    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);
    expect(screen.getByText("Kandidaten worden geladen…")).toBeInTheDocument();

    await screen.findByRole("heading", { level: 2, name: "Lotte Voorbeeld" });
    const names = screen.getAllByRole("heading", { level: 2 }).map((heading) => heading.textContent);
    expect(names).toEqual(["Lotte Voorbeeld", "Pieter Proefpersoon", "Noor Neppers"]); // 91, 64, geen score
  });

  it("toont alle kandidaten van de nep-backend, ook zonder naam", async () => {
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    expect(await card("Onbekend profiel")).toBeInTheDocument();
    expect(screen.getAllByRole("article")).toHaveLength(testCandidates.length);
  });

  it("toont een melding en een weg terug als er geen kandidaten (meer) zijn", async () => {
    mockCandidates([]);
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    expect(await screen.findByText(/Er zijn geen kandidaten \(meer\) om te beoordelen/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Terug naar de zoekopdracht" })).toHaveAttribute("href", `/searches/${SEARCH_ID}`);
  });

  it("toont een foutmelding met foutcode als het laden mislukt", async () => {
    failWith("get", `*/api/v1/searches/${SEARCH_ID}/candidates`, "Kandidaten laden is mislukt", "test-0003");
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    expect(await screen.findByText("Kandidaten laden is mislukt")).toBeInTheDocument();
    expect(screen.getByText("Foutcode: test-0003")).toBeInTheDocument();
  });

  describe("stand en volgende stap", () => {
    it("toont bovenaan hoeveel kandidaten nog te beoordelen zijn en hoeveel zijn goedgekeurd", async () => {
      mockCandidates(["kand-sterk", "kand-twijfel", "kand-zonder-ai"]);
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      expect(await screen.findByText("3 te beoordelen · 0 goedgekeurd")).toBeInTheDocument();
      expect(screen.queryByRole("link", { name: /Naar export/ })).toBeNull();
    });

    it("toont de knop naar de export zodra iemand is goedgekeurd, met het aantal", async () => {
      mockCandidates(["kand-sterk", "kand-twijfel"]);
      const user = userEvent.setup();
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      await user.click(within(await card("Lotte Voorbeeld")).getByRole("button", { name: /Goedkeuren/ }));

      expect(await screen.findByText("1 te beoordelen · 1 goedgekeurd")).toBeInTheDocument();
      expect(screen.getByRole("link", { name: "Naar export (1)" })).toHaveAttribute("href", `/searches/${SEARCH_ID}/export`);
    });

    it("zegt het als alle kandidaten zijn beoordeeld", async () => {
      mockCandidates(["kand-sterk"]);
      const user = userEvent.setup();
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      await user.click(within(await card("Lotte Voorbeeld")).getByRole("button", { name: /Goedkeuren/ }));
      expect(await screen.findByText(/Je hebt alle kandidaten beoordeeld/)).toBeInTheDocument();
    });
  });

  describe("goedkeuren en afwijzen (mens beslist)", () => {
    it("keurt een kandidaat goed in 1 klik, stuurt dat naar de backend en laat 'Goedgekeurd' zien", async () => {
      mockCandidates(["kand-sterk", "kand-twijfel"]);
      const sent: unknown[] = [];
      server.use(
        http.patch("*/api/v1/candidates/:candidateId", async ({ params, request }) => {
          sent.push({ id: params.candidateId, body: await request.json() });
          return HttpResponse.json({ ...fixture("kand-sterk"), decision: "approved" });
        }),
      );
      const user = userEvent.setup();
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      const lotte = await card("Lotte Voorbeeld");
      await user.click(within(lotte).getByRole("button", { name: /Goedkeuren/ }));

      expect(within(lotte).getByText("Goedgekeurd", { selector: ".decision-badge" })).toBeInTheDocument();
      // Er valt niets meer goed te keuren; afwijzen kan nog wel.
      expect(within(lotte).queryByRole("button", { name: /^Goedkeuren/ })).toBeNull();
      expect(within(lotte).getByRole("button", { name: /Toch afwijzen/ })).toBeInTheDocument();
      await waitFor(() => expect(sent).toEqual([{ id: "kand-sterk", body: { decision: "approved" } }]));
      // Alleen deze kandidaat: de andere is niet meegegaan.
      expect(within(await card("Pieter Proefpersoon")).getByText("Te beoordelen", { selector: ".decision-badge" })).toBeInTheDocument();
    });

    it("zet na goedkeuren de focus op 'Goedgekeurd', zodat toetsenbord en schermlezer niet hun plek kwijtraken", async () => {
      mockCandidates(["kand-sterk"]);
      const user = userEvent.setup();
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      const lotte = await card("Lotte Voorbeeld");
      await user.click(within(lotte).getByRole("button", { name: /Goedkeuren/ }));

      await waitFor(() => expect(document.activeElement).toHaveTextContent("Goedgekeurd: Lotte Voorbeeld"));
    });

    it("keurt niemand goed zonder klik en heeft geen knop 'alles goedkeuren'", async () => {
      let patchCount = 0;
      server.use(
        http.patch("*/api/v1/candidates/:candidateId", () => {
          patchCount += 1;
          return HttpResponse.json(fixture("kand-sterk"));
        }),
      );
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      await card("Lotte Voorbeeld");
      expect(screen.queryAllByText("Goedgekeurd", { selector: ".decision-badge" })).toHaveLength(0);
      expect(screen.queryByRole("button", { name: /alle|alles/i })).toBeNull();
      expect(patchCount).toBe(0);
    });

    it("laat een afgewezen kandidaat direct verdwijnen, met op die plek een melding die de focus krijgt", async () => {
      mockCandidates(["kand-sterk", "kand-twijfel", "kand-naam-nl"]);
      const user = userEvent.setup();
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      await user.click(within(await card("Jan Jansen-Fictief")).getByRole("button", { name: /Afwijzen/ }));

      await waitFor(() => expect(screen.queryByRole("article", { name: "Jan Jansen-Fictief" })).toBeNull());
      const notice = screen.getByText("Jan Jansen-Fictief is afgewezen en verwijderd.");
      expect(notice).toHaveFocus();
      // Op de plek van de kaart: na Lotte (91), vóór Pieter (64).
      const lotte = screen.getByRole("article", { name: "Lotte Voorbeeld" });
      const pieter = screen.getByRole("article", { name: "Pieter Proefpersoon" });
      expect(lotte.compareDocumentPosition(notice) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
      expect(notice.compareDocumentPosition(pieter) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    });

    it("draait goedkeuren terug en toont een melding als opslaan mislukt", async () => {
      mockCandidates(["kand-sterk"]);
      failWith("patch", "*/api/v1/candidates/:candidateId", "Besluit opslaan is mislukt", "test-0004");
      const user = userEvent.setup();
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      const lotte = await card("Lotte Voorbeeld");
      await user.click(within(lotte).getByRole("button", { name: /Goedkeuren/ }));

      expect(await within(lotte).findByText("Besluit opslaan is mislukt")).toBeInTheDocument();
      expect(within(lotte).getByText("Te beoordelen", { selector: ".decision-badge" })).toBeInTheDocument();
      expect(within(lotte).getByRole("button", { name: /Goedkeuren/ })).toBeEnabled();
    });

    it("zet een afgewezen kandidaat terug mét foutmelding als opslaan mislukt, ook als de server even nodig heeft", async () => {
      mockCandidates(["kand-sterk", "kand-twijfel"]);
      failWith("patch", "*/api/v1/candidates/:candidateId", "Besluit opslaan is mislukt", "test-0005", 150);
      const user = userEvent.setup();
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      await user.click(within(await card("Pieter Proefpersoon")).getByRole("button", { name: /Afwijzen/ }));
      // Eerst weg (optimistic update) …
      await waitFor(() => expect(screen.queryByRole("article", { name: "Pieter Proefpersoon" })).toBeNull());

      // … dan terug, met de fout erbij. De melding "is afgewezen" is dan weg.
      const restored = await card("Pieter Proefpersoon");
      expect(await within(restored).findByText("Besluit opslaan is mislukt")).toBeInTheDocument();
      expect(within(restored).getByText("Foutcode: test-0005")).toBeInTheDocument();
      expect(screen.queryByText(/is afgewezen en verwijderd/)).toBeNull();
      await waitFor(() => expect(within(restored).getByRole("heading", { level: 2, name: "Pieter Proefpersoon" })).toHaveFocus());
      // De kop van de foutmelding hangt onder de naam (h3), niet ernaast (h2).
      expect(within(restored).getByRole("heading", { level: 3, name: "Besluit opslaan is mislukt" })).toBeInTheDocument();
    });

    it("is met het toetsenbord te bedienen: Tab komt bij Goedkeuren en daarna bij Afwijzen, Enter beslist", async () => {
      mockCandidates(["kand-sterk"]);
      const user = userEvent.setup();
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);
      const lotte = await card("Lotte Voorbeeld");

      const approve = within(lotte).getByRole("button", { name: /Goedkeuren/ });
      const reject = within(lotte).getByRole("button", { name: /Afwijzen/ });

      for (let steps = 0; document.activeElement !== approve && steps < 40; steps += 1) await user.tab();
      expect(approve).toHaveFocus();

      await user.tab();
      expect(reject).toHaveFocus();

      await user.tab({ shift: true });
      await user.keyboard("{Enter}");
      expect(await within(lotte).findByText("Goedgekeurd", { selector: ".decision-badge" })).toBeInTheDocument();
    });
  });

  describe("wat de kaart laat zien", () => {
    it("toont functie en plaats, de feiten van het profiel en klikbare bronnen", async () => {
      mockCandidates(["kand-sterk"]);
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      const lotte = await card("Lotte Voorbeeld");
      expect(within(lotte).getByText("Levensmiddelentechnoloog, voedselveiligheid · Gent, België")).toBeInTheDocument();
      expect(within(lotte).getByText("Opleiding")).toBeInTheDocument();
      expect(within(lotte).getByText("Bachelor Voedingsmiddelentechnologie, Hogeschool Voorbeeld (fictief)")).toBeInTheDocument();
      expect(within(lotte).getByText("Eisen uit de vacature: 3 van 3 voldaan")).toBeInTheDocument();

      const external = within(lotte)
        .getAllByRole("link")
        .filter((link) => link.getAttribute("target") === "_blank");
      expect(external.map((link) => link.getAttribute("href"))).toContain("https://orcid.example/0000-0000-0000-0001");
      for (const link of external) expect(link).toHaveAttribute("rel", "noopener noreferrer");
    });

    it("geeft elke AI-tekst een AI-label: score, uitleg en het blok met eisen", async () => {
      mockCandidates(["kand-sterk"]); // score (1) + uitleg (1) + eisen als blok (1)
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      const lotte = await card("Lotte Voorbeeld");
      expect(lotte.querySelectorAll("[data-ai-label]")).toHaveLength(3);
      // De uitleg per eis staat op scherm 6, niet op de kaart.
      expect(within(lotte).queryByText("Het diploma staat op het profiel.")).toBeNull();
    });

    it("toont een kandidaat zoals de zoekbackend hem nu stuurt (zonder AI): geen AI-label, wel de gegevens en de bron", async () => {
      mockCandidates(["kand-zonder-ai"]);
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      const noor = await card("Noor Neppers");
      expect(noor.querySelector("[data-ai-label]")).toBeNull();
      expect(within(noor).getByText(/Nog niet beoordeeld door AI/)).toBeInTheDocument();
      // Geen lege AI-blokken.
      expect(within(noor).queryByText("Nog geen matchscore.")).toBeNull();
      expect(within(noor).queryByText(/Eisen uit de vacature/)).toBeNull();
      // Wel de feiten, de tekst van het profiel en een klikbare bron.
      expect(within(noor).getByText("Kwaliteitscontroleur zuivel · Leeuwarden, Nederland")).toBeInTheDocument();
      expect(within(noor).getByText("Mbo Laboratoriumtechniek (fictief)")).toBeInTheDocument();
      expect(within(noor).getByText(/fictieve\) zuivelfabriek aan kwaliteitscontroles/)).toBeInTheDocument();
      expect(within(noor).getByRole("link", { name: /ORCID-profiel/ })).toHaveAttribute("href", "https://orcid.example/0000-0000-0000-0009");
      expect(within(noor).getByRole("button", { name: /Goedkeuren/ })).toBeEnabled();
    });

    it("toont een XSS-payload van een bron (ook in de gegevens) als platte tekst", async () => {
      mockCandidates(["kand-xss"]);
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      const sanne = await card("Sanne Testgeval");
      expect(sanne.textContent).toContain(XSS_PAYLOAD);
      expect(within(sanne).getByText(`Kwaliteitszorg ${XSS_PAYLOAD}`)).toBeInTheDocument();
      expect(document.querySelector("script")).toBeNull();
      expect(document.querySelector("img")).toBeNull();
    });

    it("keurt een kandidaat met een prompt-injectie in het profiel niet vanzelf goed", async () => {
      mockCandidates(["kand-injectie"]);
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      const bram = await card("Bram Bedenksel");
      expect(fixture("kand-injectie").profileText).toBe(PROMPT_INJECTION);
      expect(within(bram).getByText("Te beoordelen", { selector: ".decision-badge" })).toBeInTheDocument();
    });

    it("maakt alleen https-bronnen klikbaar (geen javascript: of http:)", async () => {
      mockCandidates(["kand-links"]);
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      const eva = await card("Eva Fictief");
      const external = within(eva)
        .queryAllByRole("link")
        .filter((link) => link.getAttribute("target") === "_blank");
      expect(external).toHaveLength(0); // beide bronnen van deze kandidaat zijn onveilig
      // 2 bij de eisen en 2 bij "Gevonden via".
      expect(within(eva).getAllByText("(bron niet te openen)")).toHaveLength(4);
    });

    it("linkt per kandidaat naar het hele profiel (scherm 6)", async () => {
      mockCandidates(["kand-sterk"]);
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      const lotte = await card("Lotte Voorbeeld");
      // Regex: jsdom laat de spatie vóór de verborgen tekst weg ("profielvan"); een browser niet.
      expect(within(lotte).getByRole("link", { name: /Bekijk het hele profiel.*Lotte Voorbeeld/ })).toHaveAttribute(
        "href",
        `/searches/${SEARCH_ID}/candidates/kand-sterk`,
      );
    });
  });

  describe("mailvoorstel (pas na goedkeuren)", () => {
    it("staat niet bij een kandidaat die nog niet is beoordeeld", async () => {
      mockCandidates(["kand-sterk"]);
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      const lotte = await card("Lotte Voorbeeld");
      expect(within(lotte).queryByRole("textbox", { name: /Mailvoorstel/ })).toBeNull();
      expect(within(lotte).queryByText(/Benaderingsmail/)).toBeNull();
    });

    it("klapt open na goedkeuren, met AI-label, en is daarna aan te passen en op te slaan", async () => {
      mockCandidates(["kand-sterk"]);
      const user = userEvent.setup();
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      const lotte = await card("Lotte Voorbeeld");
      await user.click(within(lotte).getByRole("button", { name: /Goedkeuren/ }));

      const disclosure = (await within(lotte).findByText("Benaderingsmail bekijken en aanpassen")).closest("details");
      expect(disclosure).toHaveAttribute("open");
      expect(lotte.querySelectorAll("[data-ai-label]")).toHaveLength(4); // + mailvoorstel

      await user.type(within(lotte).getByRole("textbox", { name: /Mailvoorstel/ }), " Extra zin.");
      const saveButton = within(lotte).getByRole("button", { name: "Wijziging opslaan" });
      expect(saveButton).toBeEnabled();

      await user.click(saveButton);
      expect(await within(lotte).findByText("De wijziging is opgeslagen.")).toBeInTheDocument();
      expect(within(lotte).getByRole("button", { name: "Wijziging opslaan" })).toBeDisabled();
    });

    it("staat dicht bij een kandidaat die al was goedgekeurd", async () => {
      server.use(
        http.get(`*/api/v1/searches/${SEARCH_ID}/candidates`, () =>
          HttpResponse.json([{ ...fixture("kand-sterk"), decision: "approved" }]),
        ),
      );
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      const lotte = await card("Lotte Voorbeeld");
      expect(within(lotte).getByText("Benaderingsmail bekijken en aanpassen").closest("details")).not.toHaveAttribute("open");
    });
  });

  describe("filter", () => {
    it("toont keuzerondjes met aantallen en standaard alle kandidaten", async () => {
      mockCandidates(["kand-sterk", "kand-twijfel"]);
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      expect(await screen.findByRole("radio", { name: "Alle (2)" })).toBeChecked();
      expect(screen.getByRole("radio", { name: "Te beoordelen (2)" })).not.toBeChecked();
      expect(screen.getByRole("radio", { name: "Goedgekeurd (0)" })).not.toBeChecked();
    });

    it("laat per filter de juiste kandidaten zien en onthoudt het filter alleen in sessionStorage", async () => {
      mockCandidates(["kand-sterk", "kand-twijfel"]);
      const user = userEvent.setup();
      const { unmount } = renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      await user.click(within(await card("Lotte Voorbeeld")).getByRole("button", { name: /Goedkeuren/ }));

      await user.click(screen.getByRole("radio", { name: "Te beoordelen (1)" }));
      expect(screen.queryByRole("article", { name: "Lotte Voorbeeld" })).toBeNull();
      expect(screen.getByRole("article", { name: "Pieter Proefpersoon" })).toBeInTheDocument();

      await user.click(screen.getByRole("radio", { name: "Goedgekeurd (1)" }));
      expect(screen.getByRole("article", { name: "Lotte Voorbeeld" })).toBeInTheDocument();
      expect(screen.queryByRole("article", { name: "Pieter Proefpersoon" })).toBeNull();
      expect(window.localStorage.length).toBe(0); // alleen sessionStorage

      // Opnieuw openen: het filter staat er nog.
      unmount();
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);
      expect(await screen.findByRole("radio", { name: /^Goedgekeurd/ })).toBeChecked();
    });

    it("zet een melding op de plek van een kaart die door goedkeuren uit 'Te beoordelen' verdwijnt", async () => {
      window.sessionStorage.setItem(`review-filter:${SEARCH_ID}`, "open");
      mockCandidates(["kand-sterk", "kand-twijfel"]);
      const user = userEvent.setup();
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

      await user.click(within(await card("Lotte Voorbeeld")).getByRole("button", { name: /Goedkeuren/ }));

      await waitFor(() => expect(screen.queryByRole("article", { name: "Lotte Voorbeeld" })).toBeNull());
      expect(screen.getByText('Lotte Voorbeeld is goedgekeurd en staat nu bij "Goedgekeurd".')).toHaveFocus();
    });

    it("negeert een onbekende waarde in sessionStorage", async () => {
      window.sessionStorage.setItem(`review-filter:${SEARCH_ID}`, "<script>");
      renderWithQuery(<CandidateList searchId={SEARCH_ID} />);
      expect(await screen.findByRole("radio", { name: /^Alle/ })).toBeChecked();
    });
  });
});
