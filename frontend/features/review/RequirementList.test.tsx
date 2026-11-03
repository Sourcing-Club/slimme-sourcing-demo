import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { Requirement, SourceRef } from "@/api/types";
import { RequirementList } from "./RequirementList";

const sources: SourceRef[] = [{ id: "bron-1", source: "orcid", label: "ORCID-profiel", url: "https://orcid.example/1" }];

const requirements: Requirement[] = [
  { id: "eis-1", label: "BIG-registratie", status: "met", explanation: "Staat op het profiel.", sourceId: "bron-1" },
  { id: "eis-2", label: "3 jaar ervaring", status: "partial", explanation: "Deels aangetoond.", sourceId: null },
  { id: "eis-3", label: "Nederlands B2", status: "unknown", explanation: "Niet te vinden.", sourceId: null },
  { id: "eis-4", label: "Dierenarts", status: "not_met", explanation: "Geen diploma gevonden.", sourceId: null },
];

describe("RequirementList", () => {
  it("toont de Nederlandse labels voor alle vier de statussen", () => {
    render(<RequirementList requirements={requirements} sources={sources} />);

    expect(screen.getByText("Voldaan")).toBeInTheDocument();
    expect(screen.getByText("Deels")).toBeInTheDocument();
    expect(screen.getByText("Onbekend")).toBeInTheDocument();
    expect(screen.getByText("Niet voldaan")).toBeInTheDocument();
  });

  it("toont de uitleg altijd met een AI-label (norm: 100%)", () => {
    render(<RequirementList requirements={requirements} sources={sources} />);
    expect(screen.getAllByText("Gemaakt door AI")).toHaveLength(requirements.length);
  });

  it("maakt de bron klikbaar als sourceId een bekende bron heeft", () => {
    render(<RequirementList requirements={requirements} sources={sources} />);
    expect(screen.getByRole("link", { name: /ORCID-profiel/ })).toHaveAttribute("href", "https://orcid.example/1");
  });

  it("toont 'Geen bron bekend' zonder sourceId, zonder een link te verzinnen", () => {
    render(<RequirementList requirements={[requirements[1]]} sources={sources} />);
    expect(screen.getByText("Geen bron bekend.")).toBeInTheDocument();
    expect(screen.queryByRole("link")).toBeNull();
  });

  it("maakt een javascript:-bron niet klikbaar", () => {
    const unsafeSources: SourceRef[] = [{ id: "bron-2", source: "linkedin", label: "LinkedIn-profiel", url: "javascript:alert(1)" }];
    render(
      <RequirementList
        requirements={[{ ...requirements[0], sourceId: "bron-2" }]}
        sources={unsafeSources}
      />,
    );
    expect(screen.queryByRole("link")).toBeNull();
    expect(screen.getByText(/LinkedIn-profiel/)).toBeInTheDocument();
  });

  it("toont een XSS-payload in de uitleg als platte tekst, nooit als HTML", () => {
    const payload = `<img src=x onerror="alert('xss')">`;
    render(
      <RequirementList requirements={[{ ...requirements[0], explanation: payload }]} sources={sources} />,
    );
    expect(screen.getByText(payload)).toBeInTheDocument();
    expect(document.querySelector("img")).toBeNull();
  });

  it("toont een melding als er geen eisen zijn", () => {
    render(<RequirementList requirements={[]} sources={sources} />);
    expect(screen.getByText("Geen eisen bekend voor deze kandidaat.")).toBeInTheDocument();
  });
});
