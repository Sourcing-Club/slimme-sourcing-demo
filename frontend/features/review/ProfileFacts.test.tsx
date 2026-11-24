import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { SourceRef } from "@/api/types";
import { XSS_PAYLOAD } from "@/mocks/data";
import { detailEntries, ProfileFacts } from "./ProfileFacts";

const sources: SourceRef[] = [
  { id: "bron-1", methodId: "linkedin-xray", label: "LinkedIn-profiel", url: "https://linkedin.example/in/voorbeeld" },
  { id: "bron-2", methodId: "github", label: "GitHub-profiel", url: "javascript:alert(1)" },
];

/** De waarde (dd) bij een label (dt). */
function valueOf(label: string) {
  const key = screen.getByText(label, { selector: "dt" });
  return key.nextElementSibling as HTMLElement;
}

describe("ProfileFacts", () => {
  it("toont de gegevens van de bron als label en waarde, in een definitielijst", () => {
    render(<ProfileFacts details={{ Opleiding: "Master Voorbeeld (fictief)", Sinds: "2019-03 - heden" }} sources={[]} />);

    expect(valueOf("Opleiding")).toHaveTextContent("Master Voorbeeld (fictief)");
    expect(valueOf("Sinds")).toHaveTextContent("2019-03 - heden");
    expect(document.querySelector("dl")).toBeInTheDocument();
  });

  it("maakt bij 'Gevonden via' alleen https-bronnen klikbaar", () => {
    render(<ProfileFacts details={{}} sources={sources} />);

    const value = valueOf("Gevonden via");
    expect(within(value).getByRole("link", { name: /LinkedIn-profiel/ })).toHaveAttribute(
      "href",
      "https://linkedin.example/in/voorbeeld",
    );
    expect(within(value).getAllByRole("link")).toHaveLength(1);
    expect(within(value).getByText("(bron niet te openen)")).toBeInTheDocument();
  });

  it("zegt het als er geen bron is, zonder een link te verzinnen", () => {
    render(<ProfileFacts sources={[]} />);
    expect(valueOf("Gevonden via")).toHaveTextContent("Geen bron bekend.");
    expect(screen.queryByRole("link")).toBeNull();
  });

  it("toont de tekst van het profiel alleen als die is meegegeven, als platte tekst", () => {
    const { rerender } = render(<ProfileFacts sources={[]} />);
    expect(screen.queryByText("Uit het profiel")).toBeNull();

    rerender(<ProfileFacts sources={[]} profileText={`Over mij: ${XSS_PAYLOAD}`} details={{ Opleiding: XSS_PAYLOAD }} />);
    expect(valueOf("Uit het profiel")).toHaveTextContent(`Over mij: ${XSS_PAYLOAD}`);
    expect(valueOf("Opleiding")).toHaveTextContent(XSS_PAYLOAD);
    expect(document.querySelector("img, script")).toBeNull();
  });
});

describe("detailEntries", () => {
  it("laat lege labels en waarden weg en haalt spaties weg", () => {
    expect(detailEntries({ " Opleiding ": " Hbo ", Leeg: "  ", "": "zonder label" })).toEqual([["Opleiding", "Hbo"]]);
  });

  it("werkt ook als de backend geen gegevens stuurt", () => {
    expect(detailEntries(undefined)).toEqual([]);
  });
});
