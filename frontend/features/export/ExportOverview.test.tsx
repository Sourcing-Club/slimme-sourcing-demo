import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { strFromU8, unzipSync } from "fflate";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { Candidate, ExportCandidate, ExportData } from "@/api/types";
import { queryKeys } from "@/api/query-keys";
import { SEARCH_ID_WITH_CANDIDATES, testCandidates } from "@/mocks/data";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { downloadBlob } from "./download";
import { ExportOverview, openCandidatesText } from "./ExportOverview";

// De echte download kan niet in een test (geen map Downloads). We vangen het bestand op en kijken wat erin zit.
vi.mock("./download", async (importOriginal) => ({
  ...(await importOriginal<typeof import("./download")>()),
  downloadBlob: vi.fn(),
}));
const downloadSpy = vi.mocked(downloadBlob);

const SEARCH_ID = SEARCH_ID_WITH_CANDIDATES;
const CANDIDATES_URL = `*/api/v1/searches/${SEARCH_ID}/candidates`;
const EXPORT_URL = `*/api/v1/searches/${SEARCH_ID}/export`;

function fixture(id: string, decision: Candidate["decision"]): Candidate {
  const candidate = testCandidates.find((c) => c.id === id);
  if (!candidate) throw new Error(`testkandidaat ${id} bestaat niet`);
  return { ...candidate, decision };
}

function toExport({ id, name, headline, country, score, explanation, requirements, sources, decision }: Candidate): ExportCandidate {
  return { id, name, headline, country, score, explanation, requirements, sources, decision };
}

/** De nep-backend geeft deze kandidaten, en bij /export alleen de goedgekeurde (zoals de echte backend hoort te doen). */
function mockBackend(candidates: Candidate[], exportCandidates = candidates.filter((c) => c.decision === "approved")) {
  const counter = { exportCalls: 0 };
  server.use(
    http.get(CANDIDATES_URL, () => HttpResponse.json(candidates)),
    http.get(EXPORT_URL, () => {
      counter.exportCalls += 1;
      const data: ExportData = {
        searchId: SEARCH_ID,
        vacancyTitle: "Inspecteur voedselveiligheid",
        generatedAt: "2026-11-10T09:30:00Z",
        candidates: exportCandidates.map(toExport),
      };
      return HttpResponse.json(data);
    }),
  );
  return counter;
}

const approvedAndOpen = [fixture("kand-sterk", "approved"), fixture("kand-twijfel", "open"), fixture("kand-naam-nl", "approved")];

/** De tekst van het gedownloade Word-bestand. */
async function downloadedText(): Promise<string> {
  const blob = downloadSpy.mock.calls.at(-1)?.[0];
  if (!blob) throw new Error("er is niets gedownload");
  const files = unzipSync(new Uint8Array(await blob.arrayBuffer()));
  const xml = new DOMParser().parseFromString(strFromU8(files["word/document.xml"]), "application/xml");
  return [...xml.getElementsByTagName("w:p")].map((p) => p.textContent).join("\n");
}

async function clickDownload(user: ReturnType<typeof userEvent.setup>) {
  await user.click(await screen.findByRole("button", { name: "Word-bestand downloaden" }));
}

beforeEach(() => downloadSpy.mockClear());

describe("ExportOverview", () => {
  it("toont vóór de download wie er in het bestand komt: alleen goedgekeurde kandidaten, met het aantal", async () => {
    mockBackend(approvedAndOpen);
    renderWithQuery(<ExportOverview searchId={SEARCH_ID} />);
    expect(screen.getByText("Goedgekeurde kandidaten laden…")).toBeInTheDocument();

    const list = await screen.findByRole("list");
    const names = within(list).getAllByRole("listitem").map((item) => item.querySelector("strong")?.textContent);
    expect(names).toEqual(["Lotte Voorbeeld", "Jan Jansen-Fictief"]); // hoogste score eerst, zonder Pieter (open)
    expect(screen.getByText(/2 kandidaten, door jou goedgekeurd/)).toBeInTheDocument();
  });

  it("waarschuwt vóór de download als er nog kandidaten te beoordelen zijn, met een link terug", async () => {
    mockBackend(approvedAndOpen); // Pieter staat nog open
    renderWithQuery(<ExportOverview searchId={SEARCH_ID} />);

    const note = await screen.findByRole("note");
    expect(note).toHaveTextContent("Nog 1 kandidaat te beoordelen. Die komt niet in het bestand.");
    expect(within(note).getByRole("link", { name: "Eerst verder met beoordelen" })).toHaveAttribute(
      "href",
      `/searches/${SEARCH_ID}/review`,
    );
    // Downloaden kan wel: de recruiter beslist zelf of hij eerst verder gaat.
    expect(screen.getByRole("button", { name: "Word-bestand downloaden" })).toBeEnabled();
  });

  it("waarschuwt niet als alle kandidaten zijn beoordeeld", async () => {
    mockBackend([fixture("kand-sterk", "approved"), fixture("kand-naam-nl", "approved")]);
    renderWithQuery(<ExportOverview searchId={SEARCH_ID} />);

    await screen.findByRole("button", { name: "Word-bestand downloaden" });
    expect(screen.queryByRole("note")).toBeNull();
  });

  it("zet de link om de lijst aan te passen direct onder de lijst", async () => {
    mockBackend(approvedAndOpen);
    renderWithQuery(<ExportOverview searchId={SEARCH_ID} />);

    const list = await screen.findByRole("list");
    const link = screen.getByRole("link", { name: "Pas je besluiten aan" });
    expect(link).toHaveAttribute("href", `/searches/${SEARCH_ID}/review`);
    expect(list.compareDocumentPosition(link) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(link.compareDocumentPosition(screen.getByRole("button", { name: "Word-bestand downloaden" })) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it("haalt de exportgegevens pas op als de recruiter op downloaden klikt (de backend legt die aanroep vast)", async () => {
    const counter = mockBackend(approvedAndOpen);
    const user = userEvent.setup();
    renderWithQuery(<ExportOverview searchId={SEARCH_ID} />);

    await screen.findByRole("button", { name: "Word-bestand downloaden" });
    expect(counter.exportCalls).toBe(0);
    expect(downloadSpy).not.toHaveBeenCalled();

    await clickDownload(user);
    await waitFor(() => expect(downloadSpy).toHaveBeenCalledTimes(1));
    expect(counter.exportCalls).toBe(1);
  });

  it("downloadt een Word-bestand met een nette naam en meldt dat het gelukt is", async () => {
    mockBackend(approvedAndOpen);
    const user = userEvent.setup();
    renderWithQuery(<ExportOverview searchId={SEARCH_ID} />);

    await clickDownload(user);

    expect(await screen.findByText(/Het Word-bestand met 2 kandidaten is gedownload/)).toBeInTheDocument();
    // Klaar: de weg terug naar het overzicht.
    expect(screen.getByRole("link", { name: "Terug naar mijn zoekopdrachten" })).toHaveAttribute("href", "/searches");
    const [blob, fileName] = downloadSpy.mock.calls[0];
    expect(blob.size).toBeGreaterThan(1000);
    expect(fileName).toMatch(/^kandidaten-inspecteur-voedselveiligheid-\d{4}-\d{2}-\d{2}\.docx$/);
    expect(fileName).not.toMatch(/lotte|voorbeeld|jansen/i);
  });

  it("is standaard geanonimiseerd: geen namen en geen links in het bestand, wel de inhoud en de AI-markering", async () => {
    mockBackend(approvedAndOpen);
    const user = userEvent.setup();
    renderWithQuery(<ExportOverview searchId={SEARCH_ID} />);

    expect(await screen.findByRole("checkbox", { name: /Namen en links naar profielen meenemen/ })).not.toBeChecked();
    await clickDownload(user);
    await waitFor(() => expect(downloadSpy).toHaveBeenCalled());

    const text = await downloadedText();
    expect(text).not.toMatch(/Lotte|Voorbeeld|Jansen/);
    expect(text).not.toMatch(/https?:\/\//);
    expect(text).toContain("Kandidaat 1");
    expect(text).toContain("Kandidaat 2");
    expect(text).toContain("[Gemaakt door AI] Matchscore: 91 van 100");
    expect(text).not.toContain("Pieter Proefpersoon");
  });

  it("neemt namen en bronnen alleen mee als de recruiter dat aanvinkt", async () => {
    mockBackend(approvedAndOpen);
    const user = userEvent.setup();
    renderWithQuery(<ExportOverview searchId={SEARCH_ID} />);

    await user.click(await screen.findByRole("checkbox", { name: /Namen en links naar profielen meenemen/ }));
    await clickDownload(user);
    await waitFor(() => expect(downloadSpy).toHaveBeenCalled());

    const text = await downloadedText();
    expect(text).toContain("Kandidaat 1: Lotte Voorbeeld");
    expect(text).toContain("https://orcid.example/0000-0000-0000-0001");
    expect(text).toContain("Dit bestand bevat persoonsgegevens");
  });

  it("zet een kandidaat zonder goedkeuring nooit in het bestand, ook niet als de backend die toch stuurt, en meldt dat", async () => {
    mockBackend(approvedAndOpen, approvedAndOpen); // fout in de backend: ook de openstaande kandidaat komt mee
    const user = userEvent.setup();
    renderWithQuery(<ExportOverview searchId={SEARCH_ID} />);

    await user.click(await screen.findByRole("checkbox", { name: /Namen en links naar profielen meenemen/ }));
    await clickDownload(user);

    // Er staat ook een melding dat Pieter nog open staat; deze gaat over wat de server stuurde.
    const skipped = await screen.findByText(/1 kandidaat die niet is goedgekeurd/);
    expect(skipped.closest("[role='note']")).not.toBeNull();
    const text = await downloadedText();
    expect(text).toContain("Lotte Voorbeeld");
    expect(text).not.toContain("Pieter Proefpersoon");
    expect(screen.getByText(/Het Word-bestand met 2 kandidaten is gedownload/)).toBeInTheDocument();
  });

  it("toont zonder goedgekeurde kandidaten een melding en geen downloadknop", async () => {
    const counter = mockBackend([fixture("kand-sterk", "open")]);
    renderWithQuery(<ExportOverview searchId={SEARCH_ID} />);

    expect(await screen.findByText(/Je hebt nog geen kandidaten goedgekeurd/)).toBeInTheDocument();
    expect(screen.queryByRole("button")).toBeNull();
    // De volgende stap als knop: eerst beoordelen.
    expect(screen.getByRole("link", { name: "Naar kandidaten beoordelen" })).toHaveAttribute(
      "href",
      `/searches/${SEARCH_ID}/review`,
    );
    expect(counter.exportCalls).toBe(0);
  });

  it("maakt geen leeg bestand als de backend bij het downloaden niets goedgekeurds teruggeeft", async () => {
    mockBackend(approvedAndOpen, []); // net afgekeurd in een ander tabblad
    const user = userEvent.setup();
    renderWithQuery(<ExportOverview searchId={SEARCH_ID} />);

    await clickDownload(user);

    expect(await screen.findByRole("alert")).toHaveTextContent("Er is geen bestand gemaakt");
    expect(downloadSpy).not.toHaveBeenCalled();
  });

  it("toont een foutmelding met foutcode als de export mislukt, en downloadt niets", async () => {
    mockBackend(approvedAndOpen);
    server.use(
      http.get(EXPORT_URL, () =>
        HttpResponse.json(
          { type: "about:blank", title: "Er ging iets mis op de server", status: 500, correlationId: "test-0071" },
          { status: 500, headers: { "Content-Type": "application/problem+json" } },
        ),
      ),
    );
    const user = userEvent.setup();
    renderWithQuery(<ExportOverview searchId={SEARCH_ID} />);

    await clickDownload(user);

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Er ging iets mis op de server");
    expect(alert).toHaveTextContent("Foutcode: test-0071");
    expect(alert).toHaveTextContent("Er is niets gedownload");
    expect(downloadSpy).not.toHaveBeenCalled();
    expect(screen.getByRole("button", { name: "Word-bestand downloaden" })).toBeEnabled(); // opnieuw proberen kan
  });

  it("toont een foutmelding als het downloaden zelf mislukt", async () => {
    mockBackend(approvedAndOpen);
    downloadSpy.mockImplementationOnce(() => {
      throw new Error("download geblokkeerd");
    });
    const user = userEvent.setup();
    renderWithQuery(<ExportOverview searchId={SEARCH_ID} />);

    await clickDownload(user);

    expect(await screen.findByRole("alert")).toHaveTextContent("Het Word-bestand maken is mislukt");
    expect(screen.queryByText(/is gedownload/)).toBeNull();
  });

  it("toont een foutmelding als de kandidaten niet geladen kunnen worden", async () => {
    server.use(
      http.get(CANDIDATES_URL, () =>
        HttpResponse.json(
          { type: "about:blank", title: "Kandidaten laden is mislukt", status: 500, correlationId: "test-0072" },
          { status: 500, headers: { "Content-Type": "application/problem+json" } },
        ),
      ),
    );
    renderWithQuery(<ExportOverview searchId={SEARCH_ID} />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Foutcode: test-0072");
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("ververst na een export het exportlog van de beheerder", async () => {
    mockBackend(approvedAndOpen);
    const user = userEvent.setup();
    const { queryClient } = renderWithQuery(<ExportOverview searchId={SEARCH_ID} />);
    queryClient.setQueryData(queryKeys.exportLog, []);

    await clickDownload(user);
    await waitFor(() => expect(downloadSpy).toHaveBeenCalled());

    await waitFor(() => expect(queryClient.getQueryState(queryKeys.exportLog)?.isInvalidated).toBe(true));
  });

  it("werkt met de nep-backend zoals in dev:mock: goedkeuren op scherm 5 en daarna exporteren", async () => {
    // Geen eigen handlers: PATCH en /export van mocks/handlers.ts.
    await fetch(`http://localhost/api/v1/candidates/kand-sterk`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ decision: "approved" }),
    });
    const user = userEvent.setup();
    renderWithQuery(<ExportOverview searchId={SEARCH_ID} />);

    await clickDownload(user);
    await waitFor(() => expect(downloadSpy).toHaveBeenCalled());

    const text = await downloadedText();
    expect(text).toContain("Aantal kandidaten: 1.");
    expect(text).toContain("Minstens 3 jaar ervaring met inspecties: Voldaan");
  });
});

describe("openCandidatesText", () => {
  it("gebruikt enkelvoud bij 1 en meervoud bij meer", () => {
    expect(openCandidatesText(1)).toBe("Nog 1 kandidaat te beoordelen. Die komt niet in het bestand.");
    expect(openCandidatesText(7)).toBe("Nog 7 kandidaten te beoordelen. Die komen niet in het bestand.");
  });
});
