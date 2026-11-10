import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { queryKeys } from "@/api/query-keys";
import type { Candidate } from "@/api/types";
import { SEARCH_ID_WITH_CANDIDATES, testCandidates, XSS_PAYLOAD } from "@/mocks/data";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { CandidateDetail } from "./CandidateDetail";

const router = vi.hoisted(() => ({ push: vi.fn() }));
vi.mock("next/navigation", () => ({ useRouter: () => router }));

const SEARCH_ID = SEARCH_ID_WITH_CANDIDATES;
const REVIEW_HREF = `/searches/${SEARCH_ID}/review`;

function renderDetail(candidateId: string) {
  return renderWithQuery(<CandidateDetail searchId={SEARCH_ID} candidateId={candidateId} />);
}

beforeEach(() => router.push.mockClear());

describe("CandidateDetail", () => {
  it("toont eerst een laadstatus en daarna naam, functie, score, uitleg, samenvatting, eisen, profieltekst en bronnen", async () => {
    renderDetail("kand-sterk");
    expect(screen.getByText("Kandidaat wordt geladen…")).toBeInTheDocument();

    expect(await screen.findByRole("heading", { level: 1, name: "Lotte Voorbeeld" })).toBeInTheDocument();
    expect(screen.getByText("Levensmiddelentechnoloog, voedselveiligheid · België")).toBeInTheDocument();
    expect(screen.getByText("91 van 100")).toBeInTheDocument();
    expect(screen.getByText(/Voldoet aan alle harde eisen/)).toBeInTheDocument();
    expect(screen.getByText(/ervaring in hygiëne-inspecties/)).toBeInTheDocument();
    expect(screen.getByText("Minstens 3 jaar ervaring met inspecties")).toBeInTheDocument();
    expect(screen.getByText(/Werkt bij een \(fictief\) keuringsinstituut/)).toBeInTheDocument();
  });

  it("heeft koppen in een logische volgorde: één h1 en daaronder alleen h2", async () => {
    renderDetail("kand-sterk");
    await screen.findByRole("heading", { level: 1, name: "Lotte Voorbeeld" });

    const levels = screen.getAllByRole("heading").map((heading) => heading.tagName);
    expect(levels).toEqual(["H1", "H2", "H2", "H2", "H2", "H2", "H2"]);
  });

  it("geeft elke AI-tekst een AI-label: score, uitleg, samenvatting en elke eis", async () => {
    const { container } = renderDetail("kand-sterk"); // 1 + 1 + 1 + 3 eisen
    await screen.findByRole("heading", { level: 1, name: "Lotte Voorbeeld" });

    expect(container.querySelectorAll("[data-ai-label]")).toHaveLength(6);
  });

  it("opent bronnen in een nieuw venster met rel='noopener noreferrer'", async () => {
    renderDetail("kand-sterk");
    await screen.findByRole("heading", { level: 1, name: "Lotte Voorbeeld" });

    const external = screen.getAllByRole("link").filter((link) => link.getAttribute("target") === "_blank");
    expect(external.length).toBeGreaterThan(0);
    for (const link of external) {
      expect(link).toHaveAttribute("rel", "noopener noreferrer");
      expect(link.getAttribute("href")).toMatch(/^https:\/\//);
    }
  });

  it("toont een XSS-payload in samenvatting, uitleg, functie en profieltekst als platte tekst", async () => {
    const { container } = renderDetail("kand-xss");
    await screen.findByRole("heading", { level: 1, name: "Sanne Testgeval" });

    // functie + uitleg + samenvatting + eis + profieltekst
    expect(container.textContent?.split(XSS_PAYLOAD).length).toBe(6);
    expect(document.querySelector("script")).toBeNull();
    expect(document.querySelector("img")).toBeNull();
    expect(screen.queryByText("Ervaren", { selector: "b" })).toBeNull(); // <b> uit de samenvatting is tekst gebleven
  });

  it("maakt een javascript:- of http:-bron niet klikbaar", async () => {
    renderDetail("kand-links");
    await screen.findByRole("heading", { level: 1, name: "Eva Fictief" });

    const hrefs = screen.getAllByRole("link").map((link) => link.getAttribute("href") ?? "");
    expect(hrefs.some((href) => href.startsWith("javascript:") || href.startsWith("http:"))).toBe(false);
    // 2 onveilige bronnen: elk 1 keer bij een eis en 1 keer in de bronnenlijst.
    expect(screen.getAllByText("(bron niet te openen)")).toHaveLength(4);
  });

  it("toont geen e-mailadres, ook niet als de backend er per ongeluk één meestuurt", async () => {
    const withEmail = { ...testCandidates[0], email: "lotte@voorbeeld.example" } as Candidate;
    server.use(http.get("*/api/v1/candidates/kand-sterk", () => HttpResponse.json(withEmail)));
    const { container } = renderDetail("kand-sterk");
    await screen.findByRole("heading", { level: 1, name: "Lotte Voorbeeld" });

    expect(container.textContent).not.toContain("lotte@voorbeeld.example");
  });

  it("toont een kandidaat zonder AI-velden en met weinig gegevens zonder AI-label", async () => {
    const { container } = renderDetail("kand-zonder-ai");
    await screen.findByRole("heading", { level: 1, name: "Noor Neppers" });

    expect(container.querySelector("[data-ai-label]")).toBeNull();
    expect(screen.getByText("Nog geen matchscore.")).toBeInTheDocument();
    expect(screen.getByText("Er is nog geen samenvatting.")).toBeInTheDocument();
  });

  it("toont een privéprofiel zonder naam en zonder bronnen", async () => {
    renderDetail("kand-prive");

    expect(await screen.findByRole("heading", { level: 1, name: "Onbekend profiel" })).toBeInTheDocument();
    expect(screen.getByText("Geen bronnen bekend.")).toBeInTheDocument();
    expect(screen.getByText("De bron heeft geen profieltekst.")).toBeInTheDocument();
  });

  it("keurt goed vanaf dit scherm, blijft op het scherm en werkt ook de lijst van scherm 5 bij", async () => {
    const user = userEvent.setup();
    const { queryClient } = renderDetail("kand-sterk");
    queryClient.setQueryData(queryKeys.candidates(SEARCH_ID), structuredClone(testCandidates));
    await screen.findByRole("heading", { level: 1, name: "Lotte Voorbeeld" });

    await user.click(screen.getByRole("button", { name: /Goedkeuren/ }));

    expect(await screen.findByText("Status: Goedgekeurd")).toBeInTheDocument();
    expect(router.push).not.toHaveBeenCalled();
    const list = queryClient.getQueryData<Candidate[]>(queryKeys.candidates(SEARCH_ID));
    expect(list?.find((c) => c.id === "kand-sterk")?.decision).toBe("approved");
  });

  it("gaat na afwijzen terug naar de lijst; de kandidaat is daar dan weg", async () => {
    const user = userEvent.setup();
    const { queryClient } = renderDetail("kand-twijfel");
    queryClient.setQueryData(queryKeys.candidates(SEARCH_ID), structuredClone(testCandidates));
    await screen.findByRole("heading", { level: 1, name: "Pieter Proefpersoon" });

    await user.click(screen.getByRole("button", { name: /Afwijzen/ }));

    await waitFor(() => expect(router.push).toHaveBeenCalledWith(REVIEW_HREF));
    const list = queryClient.getQueryData<Candidate[]>(queryKeys.candidates(SEARCH_ID));
    expect(list?.some((c) => c.id === "kand-twijfel")).toBe(false);
  });

  it("blijft op het scherm en toont een melding als afwijzen mislukt", async () => {
    server.use(
      http.patch("*/api/v1/candidates/:candidateId", () =>
        HttpResponse.json(
          { type: "about:blank", title: "Besluit opslaan is mislukt", status: 500, correlationId: "test-0061" },
          { status: 500, headers: { "Content-Type": "application/problem+json" } },
        ),
      ),
    );
    const user = userEvent.setup();
    renderDetail("kand-twijfel");
    await screen.findByRole("heading", { level: 1, name: "Pieter Proefpersoon" });

    await user.click(screen.getByRole("button", { name: /Afwijzen/ }));

    expect(await screen.findByText("Besluit opslaan is mislukt")).toBeInTheDocument();
    expect(screen.getByText("Foutcode: test-0061")).toBeInTheDocument();
    expect(router.push).not.toHaveBeenCalled();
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
