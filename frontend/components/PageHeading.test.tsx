import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { PageHeading } from "./PageHeading";

describe("PageHeading", () => {
  it("zet de context vóór de h1 in de HTML, in dezelfde volgorde als op het scherm", () => {
    const { container } = render(<PageHeading context="Vacature: Data-analist" title="Kandidaten beoordelen" />);

    const heading = screen.getByRole("heading", { level: 1, name: "Kandidaten beoordelen" });
    const context = screen.getByText("Vacature: Data-analist");
    expect(context.compareDocumentPosition(heading) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(container.querySelectorAll("h1")).toHaveLength(1);
  });

  it("werkt ook zonder context, en zet iets ernaast (bijv. een status-label)", () => {
    render(<PageHeading title="Lotte Voorbeeld" aside={<span>Goedgekeurd</span>} />);

    expect(screen.getByRole("heading", { level: 1, name: "Lotte Voorbeeld" })).toBeInTheDocument();
    expect(screen.getByText("Goedgekeurd")).toBeInTheDocument();
  });
});
