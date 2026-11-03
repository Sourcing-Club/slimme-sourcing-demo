import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { candidates as fixtureCandidates, XSS_PAYLOAD } from "@/mocks/data";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { CandidateList } from "./CandidateList";

const SEARCH_ID = "zoek-review-test";

function byId(id: string) {
  const candidate = fixtureCandidates.find((c) => c.id === id);
  if (!candidate) throw new Error(`fixture ${id} bestaat niet`);
  return candidate;
}

/** Zet de nep-backend klaar met een gekozen, vaste set echte fixture-kandidaten voor SEARCH_ID.
 *  (De normale route hangt af van het aantal keer pollen; dat omzeilen we hier bewust.) */
function mockCandidates(ids: string[]) {
  server.use(
    http.get(`*/api/v1/searches/${SEARCH_ID}/candidates`, () => HttpResponse.json(ids.map(byId))),
  );
}

beforeEach(() => window.sessionStorage.clear());

describe("CandidateList", () => {
  it("toont een laadstatus en daarna de kandidaten, gesorteerd op score (hoog naar laag)", async () => {
    mockCandidates(["kand-twijfel", "kand-sterk"]); // bewust in de verkeerde volgorde

    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);
    expect(screen.getByText("Kandidaten worden geladen…")).toBeInTheDocument();

    await screen.findByRole("heading", { level: 2, name: "Lotte Voorbeeld" });
    const names = screen.getAllByRole("heading", { level: 2 }).map((h) => h.textContent);
    expect(names).toEqual(["Lotte Voorbeeld", "Pieter Proefpersoon"]); // score 91 vóór 64
  });

  it("toont een melding zonder kandidaten", async () => {
    mockCandidates([]);
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);
    expect(await screen.findByText("Nog geen kandidaten om te beoordelen.")).toBeInTheDocument();
  });

  it("toont een foutmelding als het laden mislukt", async () => {
    server.use(
      http.get(`*/api/v1/searches/${SEARCH_ID}/candidates`, () =>
        HttpResponse.json(
          { type: "about:blank", title: "Kandidaten laden is mislukt", status: 500, correlationId: "test-0003" },
          { status: 500, headers: { "Content-Type": "application/problem+json" } },
        ),
      ),
    );
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);
    expect(await screen.findByText("Kandidaten laden is mislukt")).toBeInTheDocument();
  });

  it("keurt een kandidaat goed in 1 klik en toont dat direct, zonder 'alles goedkeuren'-knop", async () => {
    mockCandidates(["kand-sterk"]);
    const user = userEvent.setup();
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    const card = await screen.findByRole("article", { name: "Lotte Voorbeeld" });
    expect(screen.queryByRole("button", { name: /alles goedkeuren/i })).toBeNull();

    await user.click(within(card).getByRole("button", { name: "Goedkeuren" }));
    expect(await within(card).findByText("Status: Goedgekeurd")).toBeInTheDocument();
  });

  it("laat een afgewezen kandidaat direct uit de lijst verdwijnen", async () => {
    mockCandidates(["kand-sterk", "kand-twijfel"]);
    const user = userEvent.setup();
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    const card = await screen.findByRole("article", { name: "Pieter Proefpersoon" });
    await user.click(within(card).getByRole("button", { name: "Afwijzen" }));

    await waitFor(() => expect(screen.queryByText("Pieter Proefpersoon")).toBeNull());
    expect(screen.getByText("Lotte Voorbeeld")).toBeInTheDocument(); // andere kandidaat blijft staan
  });

  it("draait de wijziging terug en toont een melding als opslaan van een besluit mislukt", async () => {
    mockCandidates(["kand-sterk"]);
    server.use(
      http.patch("*/api/v1/candidates/:candidateId", () =>
        HttpResponse.json(
          { type: "about:blank", title: "Besluit opslaan is mislukt", status: 500, correlationId: "test-0004" },
          { status: 500, headers: { "Content-Type": "application/problem+json" } },
        ),
      ),
    );
    const user = userEvent.setup();
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    const card = await screen.findByRole("article", { name: "Lotte Voorbeeld" });
    await user.click(within(card).getByRole("button", { name: "Goedkeuren" }));

    expect(await within(card).findByText("Besluit opslaan is mislukt")).toBeInTheDocument();
    expect(within(card).queryByText("Status: Goedgekeurd")).toBeNull(); // teruggedraaid
    expect(screen.getByText("Lotte Voorbeeld")).toBeInTheDocument(); // nog steeds in de lijst
  });

  it("toont AI-tekst (uitleg, eisen en mailvoorstel) altijd met een AI-label", async () => {
    mockCandidates(["kand-sterk"]); // 3 eisen → 3 + uitleg (1) + mailvoorstel (1) = 5 AI-labels
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    await screen.findByRole("article", { name: "Lotte Voorbeeld" });
    expect(screen.getAllByText("Gemaakt door AI")).toHaveLength(5);
  });

  it("toont een XSS-payload in de uitleg van een kandidaat als platte tekst", async () => {
    mockCandidates(["kand-xss"]);
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    const card = await screen.findByRole("article", { name: /Sanne Testgeval/ });
    expect(card.textContent).toContain(XSS_PAYLOAD);
    expect(document.querySelector("script")).toBeNull();
    expect(document.querySelector("img")).toBeNull();
  });

  it("maakt een javascript:-bron van een kandidaat niet klikbaar", async () => {
    mockCandidates(["kand-links"]);
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    const card = await screen.findByRole("article", { name: "Eva Fictief" });
    const links = within(card)
      .queryAllByRole("link")
      .map((link) => link.getAttribute("href"));
    expect(links.every((href) => href?.startsWith("https://"))).toBe(true);
  });

  it("verbergt goedgekeurde kandidaten met het filter 'alleen openstaande kandidaten'", async () => {
    mockCandidates(["kand-sterk", "kand-twijfel"]);
    const user = userEvent.setup();
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    const card = await screen.findByRole("article", { name: "Lotte Voorbeeld" });
    await user.click(within(card).getByRole("button", { name: "Goedkeuren" }));
    await within(card).findByText("Status: Goedgekeurd");

    await user.click(screen.getByRole("checkbox", { name: "Alleen openstaande kandidaten tonen" }));
    expect(screen.queryByText("Lotte Voorbeeld")).toBeNull();
    expect(screen.getByText("Pieter Proefpersoon")).toBeInTheDocument();
  });

  it("slaat een aangepast mailvoorstel op en schakelt de opslaanknop daarna weer uit", async () => {
    mockCandidates(["kand-sterk"]);
    const user = userEvent.setup();
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);

    const card = await screen.findByRole("article", { name: "Lotte Voorbeeld" });
    const textarea = within(card).getByRole("textbox", { name: /Mailvoorstel/ });
    await user.type(textarea, " Extra zin.");
    const saveButton = within(card).getByRole("button", { name: "Wijziging opslaan" });
    expect(saveButton).toBeEnabled();

    await user.click(saveButton);
    await waitFor(() => expect(within(card).getByRole("button", { name: "Wijziging opslaan" })).toBeDisabled());
  });

  it("is met het toetsenbord te bedienen: Tab bereikt zowel Goedkeuren als Afwijzen", async () => {
    mockCandidates(["kand-sterk"]);
    const user = userEvent.setup();
    renderWithQuery(<CandidateList searchId={SEARCH_ID} />);
    await screen.findByRole("article", { name: "Lotte Voorbeeld" });

    const approve = screen.getByRole("button", { name: "Goedkeuren" });
    const reject = screen.getByRole("button", { name: "Afwijzen" });

    let steps = 0;
    while (document.activeElement !== approve && steps < 30) {
      await user.tab();
      steps += 1;
    }
    expect(document.activeElement).toBe(approve);

    await user.tab();
    expect(document.activeElement).toBe(reject);
  });
});

afterEach(() => window.sessionStorage.clear());
