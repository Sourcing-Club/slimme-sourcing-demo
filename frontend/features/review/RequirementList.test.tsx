import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { Requirement, SourceRef } from "@/api/types";
import { RequirementList } from "./RequirementList";

const sources: SourceRef[] = [{ id: "bron-1", methodId: "orcid", label: "ORCID-profiel", url: "https://orcid.example/1" }];

const requirements: Requirement[] = [
  { id: "eis-1", label: "Passend diploma", status: "met", explanation: "Staat op het profiel.", sourceId: "bron-1" },
  { id: "eis-2", label: "3 jaar ervaring", status: "partial", explanation: "Deels aangetoond.", sourceId: null },
  { id: "eis-3", label: "Nederlands B2", status: "unknown", explanation: "Niet te vinden.", sourceId: null },
  { id: "eis-4", label: "Rijbewijs B", status: "not_met", explanation: "Geen rijbewijs gevonden.", sourceId: null },
];

describe("RequirementList", () => {
  it("toont de Nederlandse namen voor alle vier de statussen", () => {
    render(<RequirementList requirements={requirements} sources={sources} />);

    expect(screen.getByText("Voldaan")).toBeInTheDocument();
    expect(screen.getByText("Deels")).toBeInTheDocument();
    expect(screen.getByText("Onbekend")).toBeInTheDocument();
    expect(screen.getByText("Niet voldaan")).toBeInTheDocument();
  });

  it("toont de uitleg van elke eis met een AI-label (norm: 100%)", () => {
    const { container } = render(<RequirementList requirements={requirements} sources={sources} />);
    expect(container.querySelectorAll("[data-ai-label]")).toHaveLength(requirements.length);
  });

  it("maakt de bron klikbaar als sourceId een bekende bron heeft", () => {
    render(<RequirementList requirements={requirements} sources={sources} />);
    expect(screen.getByRole("link", { name: /^ORCID\W/ })).toHaveAttribute("href", "https://orcid.example/1");
  });

  it("toont 'Geen bron bekend' zonder sourceId, zonder een link te verzinnen", () => {
    render(<RequirementList requirements={[requirements[1]]} sources={sources} />);
    expect(screen.getByText("Geen bron bekend.")).toBeInTheDocument();
    expect(screen.queryByRole("link")).toBeNull();
  });

  it("toont 'Geen bron bekend' als sourceId naar een bron wijst die niet bestaat", () => {
    render(<RequirementList requirements={[{ ...requirements[0], sourceId: "bestaat-niet" }]} sources={sources} />);
    expect(screen.getByText("Geen bron bekend.")).toBeInTheDocument();
  });

  it("maakt een javascript:-bron niet klikbaar", () => {
    const unsafe: SourceRef[] = [{ id: "bron-2", methodId: "github", label: "GitHub-profiel", url: "javascript:alert(1)" }];
    render(<RequirementList requirements={[{ ...requirements[0], sourceId: "bron-2" }]} sources={unsafe} />);
    expect(screen.queryByRole("link")).toBeNull();
    expect(screen.getByText("GitHub", { exact: false, selector: ".source-link--unavailable" })).toBeInTheDocument();
  });

  it("toont een XSS-payload in de uitleg als platte tekst, nooit als HTML", () => {
    const payload = `<img src=x onerror="alert('xss')">`;
    render(<RequirementList requirements={[{ ...requirements[0], explanation: payload }]} sources={sources} />);
    expect(screen.getByText(payload)).toBeInTheDocument();
    expect(document.querySelector("img")).toBeNull();
  });

  it("toont kort (kaart op scherm 5) per eis de status, de eis en de bron, zonder uitleg en zonder eigen AI-label", () => {
    const { container } = render(<RequirementList compact requirements={requirements} sources={sources} />);

    expect(screen.getByText("Passend diploma")).toBeInTheDocument();
    expect(screen.getByText("Niet voldaan")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /^ORCID\W/ })).toHaveAttribute("href", "https://orcid.example/1");
    expect(screen.queryByText("Staat op het profiel.")).toBeNull();
    // Het label staat één keer boven het blok (CandidateCard), niet per eis.
    expect(container.querySelectorAll("[data-ai-label]")).toHaveLength(0);
  });

  it("toont een melding als er geen eisen zijn, ook als de AI-dienst ze nog niet heeft beoordeeld (null)", () => {
    const { rerender } = render(<RequirementList requirements={[]} sources={sources} />);
    expect(screen.getByText("De eisen zijn voor deze kandidaat nog niet beoordeeld.")).toBeInTheDocument();

    rerender(<RequirementList requirements={null} sources={sources} />);
    expect(screen.getByText("De eisen zijn voor deze kandidaat nog niet beoordeeld.")).toBeInTheDocument();
  });
});
