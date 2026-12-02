import { act, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { Search, SourceProgress } from "@/api/types";
import { testCandidates } from "@/mocks/data";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { SearchStatus } from "./SearchStatus";
import { POLL_INTERVAL_MS } from "./useSearchStatus";

const SEARCH_ID = "zoek-test";
const SEARCH_URL = `*/api/v1/searches/${SEARCH_ID}`;

const src = (name: string, status: SourceProgress["status"], candidateCount = 0, message?: string): SourceProgress => ({
  methodId: name.toLowerCase(),
  name,
  status,
  candidateCount,
  message,
});

function search(overrides: Partial<Search>): Search {
  return {
    id: SEARCH_ID,
    vacancyTitle: "Inspecteur voedselveiligheid",
    status: "running",
    candidateCount: 0,
    createdAt: "2026-11-10T08:00:00Z",
    expiresAt: "2026-12-10T08:00:00Z",
    sources: [src("ORCID", "running"), src("GitHub", "running")],
    ...overrides,
  };
}

const running = search({});
const halfway = search({ sources: [src("ORCID", "done", 2), src("GitHub", "running")] });
const done = search({ status: "done", candidateCount: 5, sources: [src("ORCID", "done", 2), src("GitHub", "done", 3)] });

/** Geeft bij elke aanroep het volgende antwoord; het laatste blijft daarna terugkomen. Telt de aanroepen. */
function answerInOrder(...answers: Search[]) {
  const counter = { calls: 0 };
  server.use(
    http.get(SEARCH_URL, () => {
      const answer = answers[Math.min(counter.calls, answers.length - 1)];
      counter.calls += 1;
      return HttpResponse.json(answer);
    }),
  );
  return counter;
}

function serverError(correlationId: string, status = 500, title = "Er ging iets mis bij het zoeken") {
  return HttpResponse.json(
    { type: "about:blank", title, status, correlationId },
    { status, headers: { "Content-Type": "application/problem+json" } },
  );
}

/** De status per bron, binnen hun eigen sectie (het kruimelpad heeft ook een lijst). */
function sourceItems() {
  const section = screen.getByRole("region", { name: "Status per bron" });
  return within(section)
    .getAllByRole("listitem")
    .map((item) => item.textContent);
}

async function advanceTime(ms: number) {
  await act(() => vi.advanceTimersByTimeAsync(ms));
}

afterEach(() => vi.useRealTimers());

describe("SearchStatus", () => {
  it("toont eerst een laadstatus en daarna de vacature en de status per bron", async () => {
    answerInOrder(halfway);
    renderWithQuery(<SearchStatus searchId={SEARCH_ID} />);
    expect(screen.getByText("Status van de zoekopdracht laden…")).toBeInTheDocument();

    expect(await screen.findByText("Vacature: Inspecteur voedselveiligheid")).toBeInTheDocument();
    expect(sourceItems()).toEqual(["ORCID: Klaar, 2 kandidaten", "GitHub: Bezig"]);
  });

  it("zet de vacature boven de kop (zoals scherm 5), met wanneer hij startte, waar gezocht is en hoe lang hij bewaard blijft", async () => {
    answerInOrder(search({ region: "eu" }));
    renderWithQuery(<SearchStatus searchId={SEARCH_ID} />);

    expect(screen.getByRole("heading", { level: 1, name: "Status en resultaten" })).toBeInTheDocument(); // ook al tijdens laden
    const context = await screen.findByText("Vacature: Inspecteur voedselveiligheid");
    expect(context.compareDocumentPosition(screen.getByRole("heading", { level: 1 })) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(screen.getByText(/^Gestart op 10-11-2026 · Zoekgebied: hele EU · /)).toBeInTheDocument();
  });

  it("heeft een kruimelpad terug naar Mijn zoekopdrachten, met de vacature als huidige pagina", async () => {
    answerInOrder(halfway);
    renderWithQuery(<SearchStatus searchId={SEARCH_ID} />);

    const nav = screen.getByRole("navigation", { name: "Kruimelpad" });
    expect(within(nav).getByRole("link", { name: "Mijn zoekopdrachten" })).toHaveAttribute("href", "/searches");
    expect(await within(nav).findByRole("link", { name: "Inspecteur voedselveiligheid" })).toHaveAttribute(
      "aria-current",
      "page",
    );
  });

  it("pollt elke 3 s zolang de zoekopdracht bezig is en stopt als hij klaar is", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const counter = answerInOrder(running, halfway, done);
    renderWithQuery(<SearchStatus searchId={SEARCH_ID} />);

    expect(await screen.findByText("De zoekopdracht is bezig. 0 van de 2 bronnen zijn klaar.")).toBeInTheDocument();
    expect(counter.calls).toBe(1);

    await advanceTime(POLL_INTERVAL_MS);
    expect(await screen.findByText("De zoekopdracht is bezig. 1 van de 2 bronnen is klaar.")).toBeInTheDocument();

    await advanceTime(POLL_INTERVAL_MS);
    expect(await screen.findByText("De zoekopdracht is klaar. Er zijn 5 kandidaten gevonden.")).toBeInTheDocument();
    expect(counter.calls).toBe(3);

    // Klaar: er komt geen nieuwe aanroep meer, ook niet na lang wachten.
    await advanceTime(POLL_INTERVAL_MS * 5);
    expect(counter.calls).toBe(3);
  });

  it("pollt niet sneller dan nodig: elke 2 tot 3 s (featurekaart)", async () => {
    expect(POLL_INTERVAL_MS).toBeGreaterThanOrEqual(2_000);
    expect(POLL_INTERVAL_MS).toBeLessThanOrEqual(3_000);
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const counter = answerInOrder(running);
    renderWithQuery(<SearchStatus searchId={SEARCH_ID} />);
    await screen.findByText(/De zoekopdracht is bezig/);

    await advanceTime(POLL_INTERVAL_MS - 100);
    expect(counter.calls).toBe(1);
    await advanceTime(200);
    await waitFor(() => expect(counter.calls).toBe(2));
  });

  it("zet de voortgang in één aria-live-regio, en die verandert niet als een poll niets nieuws geeft", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const counter = answerInOrder(running, running, halfway);
    renderWithQuery(<SearchStatus searchId={SEARCH_ID} />);

    const live = await screen.findByText("De zoekopdracht is bezig. 0 van de 2 bronnen zijn klaar.");
    expect(live).toHaveAttribute("aria-live", "polite");
    expect(document.querySelectorAll("[aria-live]")).toHaveLength(1);

    // Een schermlezer leest alleen voor wat in de regio verandert. We tellen die veranderingen.
    let changes = 0;
    const observer = new MutationObserver((records) => (changes += records.length));
    observer.observe(live, { childList: true, characterData: true, subtree: true });

    await advanceTime(POLL_INTERVAL_MS); // zelfde antwoord: niets voor te lezen
    await waitFor(() => expect(counter.calls).toBe(2));
    expect(changes).toBe(0);

    await advanceTime(POLL_INTERVAL_MS); // een bron is klaar: nu wel
    await waitFor(() => expect(live).toHaveTextContent("1 van de 2 bronnen is klaar."));
    expect(changes).toBeGreaterThan(0);
    observer.disconnect();
  });

  it("toont de knop naar beoordelen alleen als de zoekopdracht klaar is en er kandidaten zijn", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    answerInOrder(search({ candidateCount: 2, sources: halfway.sources }), done);
    renderWithQuery(<SearchStatus searchId={SEARCH_ID} />);

    await screen.findByText(/De zoekopdracht is bezig/);
    expect(screen.queryByRole("link", { name: "Kandidaten beoordelen" })).toBeNull(); // bezig: nog niet

    await advanceTime(POLL_INTERVAL_MS);
    expect(await screen.findByRole("link", { name: "Kandidaten beoordelen" })).toHaveAttribute(
      "href",
      `/searches/${SEARCH_ID}/review`,
    );
  });

  it("toont geen knop naar beoordelen als er geen kandidaten zijn, wel een link naar een nieuwe zoekopdracht", async () => {
    answerInOrder(search({ status: "done", candidateCount: 0, sources: [src("ORCID", "done"), src("GitHub", "done")] }));
    renderWithQuery(<SearchStatus searchId={SEARCH_ID} />);

    expect(await screen.findByText("De zoekopdracht is klaar. Er zijn geen kandidaten gevonden.")).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Kandidaten beoordelen" })).toBeNull();
    expect(screen.getByRole("link", { name: "Nieuwe zoekopdracht starten" })).toHaveAttribute("href", "/searches/new");
  });

  it("waarschuwt als één bron uitvalt en laat de resultaten van de andere bron staan (AOE §3.2)", async () => {
    answerInOrder(
      search({
        status: "done",
        candidateCount: 2,
        sources: [src("ORCID", "done", 2), src("GitHub", "failed", 0, "De bron reageerde niet op tijd.")],
      }),
    );
    renderWithQuery(<SearchStatus searchId={SEARCH_ID} />);

    const warning = await screen.findByRole("note");
    expect(warning).toHaveTextContent("Eén bron gaf een fout");
    expect(warning).toHaveTextContent("GitHub");
    expect(warning).not.toHaveTextContent("ORCID");

    expect(sourceItems()).toEqual(["ORCID: Klaar, 2 kandidaten", "GitHub: Fout (De bron reageerde niet op tijd.)"]);
    expect(screen.getByRole("link", { name: "Kandidaten beoordelen" })).toBeInTheDocument();
    expect(screen.queryByRole("alert")).toBeNull(); // een waarschuwing, geen fout van de hele zoekopdracht
  });

  it("toont een foutmelding als de hele zoekopdracht is mislukt, zonder knop naar beoordelen", async () => {
    const counter = answerInOrder(
      search({ status: "failed", sources: [src("ORCID", "failed"), src("GitHub", "failed")] }),
    );
    renderWithQuery(<SearchStatus searchId={SEARCH_ID} />);

    expect(await screen.findByRole("alert")).toHaveTextContent("De zoekopdracht is mislukt");
    expect(screen.queryByRole("note")).toBeNull(); // niet óók nog een waarschuwing per bron
    expect(screen.queryByRole("link", { name: "Kandidaten beoordelen" })).toBeNull();
    expect(counter.calls).toBe(1);
  });

  it("toont de foutcode als de backend een fout geeft bij het laden", async () => {
    server.use(http.get(SEARCH_URL, () => serverError("test-0041")));
    renderWithQuery(<SearchStatus searchId={SEARCH_ID} />);

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Er ging iets mis bij het zoeken");
    expect(alert).toHaveTextContent("Foutcode: test-0041");
    expect(screen.getByRole("link", { name: "Terug naar mijn zoekopdrachten" })).toHaveAttribute("href", "/searches");
  });

  it("zegt dat de zoekopdracht niet gevonden is bij een 404", async () => {
    server.use(http.get(SEARCH_URL, () => serverError("test-0042", 404, "Zoekopdracht niet gevonden")));
    renderWithQuery(<SearchStatus searchId={SEARCH_ID} />);

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Zoekopdracht niet gevonden");
    expect(alert).toHaveTextContent("na 30 dagen verwijderd");
  });

  it("stopt met pollen na een fout, houdt de laatst bekende status vast en gaat verder na 'Opnieuw proberen'", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    let calls = 0;
    server.use(
      http.get(SEARCH_URL, () => {
        calls += 1;
        if (calls === 1) return HttpResponse.json(halfway);
        if (calls === 2) return serverError("test-0043");
        return HttpResponse.json(done);
      }),
    );
    renderWithQuery(<SearchStatus searchId={SEARCH_ID} />);
    await screen.findByText(/1 van de 2 bronnen is klaar/);

    await advanceTime(POLL_INTERVAL_MS);
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("De status kon niet worden bijgewerkt");
    expect(alert).toHaveTextContent("Foutcode: test-0043");
    expect(screen.getByText(/1 van de 2 bronnen is klaar/)).toBeInTheDocument(); // laatst bekende status

    await advanceTime(POLL_INTERVAL_MS * 3);
    expect(calls).toBe(2); // niet vanzelf verder

    await user.click(screen.getByRole("button", { name: "Opnieuw proberen" }));
    expect(await screen.findByText("De zoekopdracht is klaar. Er zijn 5 kandidaten gevonden.")).toBeInTheDocument();
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("toont HTML in de naam of melding van een bron als platte tekst", async () => {
    const payload = `<img src=x onerror="alert('xss')">`;
    answerInOrder(search({ status: "done", vacancyTitle: payload, sources: [src(payload, "failed", 0, payload)] }));
    renderWithQuery(<SearchStatus searchId={SEARCH_ID} />);

    await screen.findByRole("note");
    expect(document.querySelector("img")).toBeNull();
    expect(screen.getAllByText(payload, { exact: false }).length).toBeGreaterThan(0);
  });
});

describe("SearchStatus met de nep-backend (zoals in npm run dev:mock)", () => {
  it("toont een zoekopdracht die klaar is, met het echte aantal kandidaten per bron", async () => {
    renderWithQuery(<SearchStatus searchId="zoek-001" />);

    expect(
      await screen.findByText(`De zoekopdracht is klaar. Er zijn ${testCandidates.length} kandidaten gevonden.`),
    ).toBeInTheDocument();
    expect(sourceItems()).toHaveLength(2);
    expect(screen.getByRole("link", { name: "Kandidaten beoordelen" })).toBeInTheDocument();
  });

  it("toont bij een klare zoekopdracht hoe ver je bent met beoordelen (uit de lijst van scherm 5)", async () => {
    renderWithQuery(<SearchStatus searchId="zoek-001" />);

    const summary = await screen.findByRole("region", { name: "Kandidaten" });
    // Twee verzoeken na elkaar (zoekopdracht, dan kandidaten): op een trage CI-runner duurt dat soms langer dan 1 s.
    expect(
      await within(summary).findByText(`${testCandidates.length} te beoordelen · 0 goedgekeurd`, undefined, { timeout: 3000 }),
    ).toBeInTheDocument();
    expect(within(summary).getByRole("link", { name: "Kandidaten beoordelen" })).toHaveAttribute("href", "/searches/zoek-001/review");
    expect(within(summary).queryByRole("link", { name: /Naar export/ })).toBeNull();
  });

  it("toont geen knop naar een export, ook niet als er al iemand is goedgekeurd (de Word-export is eruit)", async () => {
    server.use(
      http.get("*/api/v1/searches/zoek-001/candidates", () =>
        HttpResponse.json([{ ...testCandidates[0], decision: "approved" }, testCandidates[1]]),
      ),
    );
    renderWithQuery(<SearchStatus searchId="zoek-001" />);

    const summary = await screen.findByRole("region", { name: "Kandidaten" });
    expect(await within(summary).findByText("1 te beoordelen · 1 goedgekeurd")).toBeInTheDocument();
    expect(within(summary).getAllByRole("link").map((link) => link.textContent)).toEqual(["Kandidaten beoordelen"]);
  });

  it("zet een zoekopdracht die bezig is bij elke poll een stap verder, tot hij klaar is met één uitgevallen bron", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    renderWithQuery(<SearchStatus searchId="zoek-002" />);

    expect(await screen.findByText("De zoekopdracht is bezig. 0 van de 2 bronnen zijn klaar.")).toBeInTheDocument();
    await advanceTime(POLL_INTERVAL_MS);
    expect(await screen.findByText("De zoekopdracht is bezig. 1 van de 2 bronnen is klaar.")).toBeInTheDocument();
    await advanceTime(POLL_INTERVAL_MS);
    expect(await screen.findByText("De zoekopdracht is klaar. Er zijn geen kandidaten gevonden.")).toBeInTheDocument();
    expect(screen.getByRole("note")).toHaveTextContent("GitHub");
  });

  it("toont een mislukte zoekopdracht en een onbekende zoekopdracht", async () => {
    const { unmount } = renderWithQuery(<SearchStatus searchId="zoek-003" />);
    expect(await screen.findByRole("alert")).toHaveTextContent("De zoekopdracht is mislukt");
    unmount();

    renderWithQuery(<SearchStatus searchId="bestaat-niet" />);
    expect(await screen.findByRole("alert")).toHaveTextContent("Zoekopdracht niet gevonden");
  });
});
