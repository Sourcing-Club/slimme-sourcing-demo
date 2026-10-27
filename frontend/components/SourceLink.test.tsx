import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { SourceLink } from "./SourceLink";

describe("SourceLink", () => {
  it("maakt een veilige https-link klikbaar en opent die veilig in een nieuw venster", () => {
    render(<SourceLink url="https://orcid.org/0000-0000-0000-0000">ORCID-profiel</SourceLink>);

    const link = screen.getByRole("link", { name: /ORCID-profiel/ });
    expect(link).toHaveAttribute("href", "https://orcid.org/0000-0000-0000-0000");
    expect(link).toHaveAttribute("target", "_blank");
    expect(link).toHaveAttribute("rel", "noopener noreferrer");
  });

  it("vertelt een schermlezer dat de link een nieuw venster opent", () => {
    render(<SourceLink url="https://voorbeeld.nl">Bron</SourceLink>);
    expect(screen.getByRole("link")).toHaveAccessibleName(/opent in een nieuw venster/);
  });

  it.each([
    ["javascript-link", "javascript:alert(1)"],
    ["http zonder s", "http://voorbeeld.nl"],
    ["geen link", undefined],
  ])("maakt van een %s geen klikbare link", (_naam, url) => {
    render(<SourceLink url={url}>LinkedIn-profiel</SourceLink>);

    expect(screen.queryByRole("link")).toBeNull();
    expect(screen.getByText(/LinkedIn-profiel/)).toBeInTheDocument();
    expect(screen.getByText("(bron niet te openen)")).toBeInTheDocument();
  });
});
