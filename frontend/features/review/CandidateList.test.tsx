import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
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

function failWith(method: "get" | "patch", path: string, title: string, correlationId: string) {
  server.use(
    http[method](path, () =>
      HttpResponse.json(
        { type: "about:blank", title, status: 500, correlationId },
        { status: 500, headers: { "Content-Type": "application/problem+json" } },
      ),
    ),
  );
}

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

    expect(await screen.findByRole("article", { name: "Onbekend profiel" })).toBeInTheDocument();
    expect(screen.getAllByRole("article")).toHaveLength(testCandidates.length);
  });

  it("toont een melding als er geen kandidaten zijn", async () => {
    mockCandidates([]);
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);
    expect(await screen.findByText("Er zijn geen kandidaten om te beoordelen.")).toBeInTheDocument();
  });

  it("toont een foutmelding met foutcode als het laden mislukt", async () => {
    failWith("get", `*/api/v1/searches/${SEARCH_ID}/candidates`, "Kandidaten laden is mislukt", "test-0003");
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    expect(await screen.findByText("Kandidaten laden is mislukt")).toBeInTheDocument();
    expect(screen.getByText("Foutcode: test-0003")).toBeInTheDocument();
  });

  it("keurt een kandidaat goed in 1 klik en stuurt dat besluit naar de backend", async () => {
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

    const card = await screen.findByRole("article", { name: "Lotte Voorbeeld" });
    await user.click(within(card).getByRole("button", { name: /Goedkeuren/ }));

    expect(await within(card).findByText("Status: Goedgekeurd")).toBeInTheDocument();
    expect(sent).toEqual([{ id: "kand-sterk", body: { decision: "approved" } }]);
    // Alleen deze kandidaat: de andere is niet meegegaan.
    expect(within(screen.getByRole("article", { name: "Pieter Proefpersoon" })).queryByText("Status: Goedgekeurd")).toBeNull();
  });

  it("keurt niemand goed zonder klik en heeft geen knop 'alles goedkeuren' (mens beslist)", async () => {
    let patchCount = 0;
    server.use(
      http.patch("*/api/v1/candidates/:candidateId", () => {
        patchCount += 1;
        return HttpResponse.json(fixture("kand-sterk"));
      }),
    );
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    await screen.findByRole("article", { name: "Lotte Voorbeeld" });
    expect(screen.queryByText("Status: Goedgekeurd")).toBeNull();
    expect(screen.queryByRole("button", { name: /alle|alles/i })).toBeNull();
    expect(patchCount).toBe(0);
  });

  it("laat een afgewezen kandidaat direct uit de lijst verdwijnen", async () => {
    mockCandidates(["kand-sterk", "kand-twijfel"]);
    const user = userEvent.setup();
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    const card = await screen.findByRole("article", { name: "Pieter Proefpersoon" });
    await user.click(within(card).getByRole("button", { name: /Afwijzen/ }));

    await waitFor(() => expect(screen.queryByRole("article", { name: "Pieter Proefpersoon" })).toBeNull());
    expect(screen.getByRole("article", { name: "Lotte Voorbeeld" })).toBeInTheDocument();
  });

  it("draait goedkeuren terug en toont een melding als opslaan mislukt", async () => {
    mockCandidates(["kand-sterk"]);
    failWith("patch", "*/api/v1/candidates/:candidateId", "Besluit opslaan is mislukt", "test-0004");
    const user = userEvent.setup();
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    const card = await screen.findByRole("article", { name: "Lotte Voorbeeld" });
    await user.click(within(card).getByRole("button", { name: /Goedkeuren/ }));

    expect(await within(card).findByText("Besluit opslaan is mislukt")).toBeInTheDocument();
    expect(within(card).queryByText("Status: Goedgekeurd")).toBeNull();
  });

  it("zet een afgewezen kandidaat terug in de lijst als opslaan mislukt", async () => {
    mockCandidates(["kand-sterk"]);
    failWith("patch", "*/api/v1/candidates/:candidateId", "Besluit opslaan is mislukt", "test-0005");
    const user = userEvent.setup();
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    const card = await screen.findByRole("article", { name: "Lotte Voorbeeld" });
    await user.click(within(card).getByRole("button", { name: /Afwijzen/ }));

    const restored = await screen.findByRole("article", { name: "Lotte Voorbeeld" });
    expect(await within(restored).findByText("Besluit opslaan is mislukt")).toBeInTheDocument();
  });

  it("geeft elke AI-tekst een AI-label: score, uitleg, elke eis en het mailvoorstel", async () => {
    mockCandidates(["kand-sterk"]); // score (1) + uitleg (1) + 3 eisen (3) + mailvoorstel (1)
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    const card = await screen.findByRole("article", { name: "Lotte Voorbeeld" });
    expect(card.querySelectorAll("[data-ai-label]")).toHaveLength(6);
  });

  it("toont een kandidaat zonder AI-velden zonder AI-label en zonder te crashen", async () => {
    mockCandidates(["kand-zonder-ai"]);
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    const card = await screen.findByRole("article", { name: "Noor Neppers" });
    expect(card.querySelector("[data-ai-label]")).toBeNull();
    expect(within(card).getByText("Nog geen matchscore.")).toBeInTheDocument();
    expect(within(card).getByRole("button", { name: /Goedkeuren/ })).toBeEnabled();
  });

  it("toont een XSS-payload van een bron als platte tekst", async () => {
    mockCandidates(["kand-xss"]);
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    const card = await screen.findByRole("article", { name: "Sanne Testgeval" });
    expect(card.textContent).toContain(XSS_PAYLOAD);
    expect(document.querySelector("script")).toBeNull();
    expect(document.querySelector("img")).toBeNull();
  });

  it("keurt een kandidaat met een prompt-injectie in het profiel niet vanzelf goed", async () => {
    mockCandidates(["kand-injectie"]);
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    const card = await screen.findByRole("article", { name: "Bram Bedenksel" });
    expect(fixture("kand-injectie").profileText).toBe(PROMPT_INJECTION);
    expect(within(card).queryByText("Status: Goedgekeurd")).toBeNull();
  });

  it("maakt alleen https-bronnen klikbaar (geen javascript: of http:)", async () => {
    mockCandidates(["kand-links"]);
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    const card = await screen.findByRole("article", { name: "Eva Fictief" });
    const external = within(card)
      .queryAllByRole("link")
      .filter((link) => link.getAttribute("target") === "_blank");
    expect(external).toHaveLength(0); // beide bronnen van deze kandidaat zijn onveilig
    expect(within(card).getAllByText("(bron niet te openen)")).toHaveLength(2);
  });

  it("linkt per kandidaat naar het detailscherm", async () => {
    mockCandidates(["kand-sterk"]);
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    const card = await screen.findByRole("article", { name: "Lotte Voorbeeld" });
    expect(within(card).getByRole("link", { name: /Alle details/ })).toHaveAttribute(
      "href",
      `/searches/${SEARCH_ID}/candidates/kand-sterk`,
    );
  });

  it("toont de link naar de export pas als er iemand is goedgekeurd", async () => {
    mockCandidates(["kand-sterk"]);
    const user = userEvent.setup();
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    const card = await screen.findByRole("article", { name: "Lotte Voorbeeld" });
    expect(screen.queryByRole("link", { name: /exporteren naar Word/ })).toBeNull();

    await user.click(within(card).getByRole("button", { name: /Goedkeuren/ }));
    expect(await screen.findByRole("link", { name: /exporteren naar Word/ })).toHaveAttribute(
      "href",
      `/searches/${SEARCH_ID}/export`,
    );
  });

  it("verbergt goedgekeurde kandidaten met het filter en onthoudt het filter in sessionStorage", async () => {
    mockCandidates(["kand-sterk", "kand-twijfel"]);
    const user = userEvent.setup();
    const { unmount } = renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    const card = await screen.findByRole("article", { name: "Lotte Voorbeeld" });
    await user.click(within(card).getByRole("button", { name: /Goedkeuren/ }));
    await within(card).findByText("Status: Goedgekeurd");

    await user.click(screen.getByRole("checkbox", { name: "Alleen openstaande kandidaten tonen" }));
    expect(screen.queryByRole("article", { name: "Lotte Voorbeeld" })).toBeNull();
    expect(screen.getByRole("article", { name: "Pieter Proefpersoon" })).toBeInTheDocument();
    expect(window.localStorage.length).toBe(0); // alleen sessionStorage

    // Opnieuw openen: het filter staat nog aan.
    unmount();
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);
    expect(await screen.findByRole("checkbox", { name: "Alleen openstaande kandidaten tonen" })).toBeChecked();
  });

  it("slaat een aangepast mailvoorstel op en zet de opslaanknop daarna weer uit", async () => {
    mockCandidates(["kand-sterk"]);
    const user = userEvent.setup();
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    const card = await screen.findByRole("article", { name: "Lotte Voorbeeld" });
    await user.type(within(card).getByRole("textbox", { name: /Mailvoorstel/ }), " Extra zin.");
    const saveButton = within(card).getByRole("button", { name: "Wijziging opslaan" });
    expect(saveButton).toBeEnabled();

    await user.click(saveButton);
    expect(await within(card).findByText("De wijziging is opgeslagen.")).toBeInTheDocument();
    expect(within(card).getByRole("button", { name: "Wijziging opslaan" })).toBeDisabled();
  });

  it("is met het toetsenbord te bedienen: Tab komt bij Goedkeuren en daarna bij Afwijzen, Enter beslist", async () => {
    mockCandidates(["kand-sterk"]);
    const user = userEvent.setup();
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);
    const card = await screen.findByRole("article", { name: "Lotte Voorbeeld" });

    const approve = within(card).getByRole("button", { name: /Goedkeuren/ });
    const reject = within(card).getByRole("button", { name: /Afwijzen/ });

    for (let steps = 0; document.activeElement !== approve && steps < 30; steps += 1) await user.tab();
    expect(approve).toHaveFocus();

    await user.tab();
    expect(reject).toHaveFocus();

    await user.tab({ shift: true });
    await user.keyboard("{Enter}");
    expect(await within(card).findByText("Status: Goedgekeurd")).toBeInTheDocument();
  });
});
