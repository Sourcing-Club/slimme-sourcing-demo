import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { countsText, ReviewProgress } from "./ReviewProgress";

describe("ReviewProgress", () => {
  it("noemt hoeveel er nog te beoordelen zijn en hoeveel zijn goedgekeurd", () => {
    expect(countsText({ open: 7, approved: 2, total: 9 })).toBe("7 te beoordelen · 2 goedgekeurd");
  });

  it("toont geen knop naar de export zolang niemand is goedgekeurd", () => {
    render(<ReviewProgress searchId="zoek-001" counts={{ open: 3, approved: 0, total: 3 }} />);
    expect(screen.queryByRole("link")).toBeNull();
  });

  it("toont de knop naar de export met het aantal goedgekeurde kandidaten", () => {
    render(<ReviewProgress searchId="zoek-001" counts={{ open: 1, approved: 2, total: 3 }} />);
    expect(screen.getByRole("link", { name: "Naar export (2)" })).toHaveAttribute("href", "/searches/zoek-001/export");
    expect(screen.queryByText(/alle kandidaten beoordeeld/)).toBeNull();
  });

  it("zegt het als alles is beoordeeld, en wijst op de export als er iemand is goedgekeurd", () => {
    const { rerender } = render(<ReviewProgress searchId="zoek-001" counts={{ open: 0, approved: 2, total: 2 }} />);
    expect(screen.getByText(/Je hebt alle kandidaten beoordeeld. Zet de goedgekeurde kandidaten in een Word-bestand./)).toBeInTheDocument();

    rerender(<ReviewProgress searchId="zoek-001" counts={{ open: 0, approved: 0, total: 0 }} />);
    expect(screen.queryByText(/alle kandidaten beoordeeld/)).toBeNull();
  });

  it("toont op scherm 4 ook de knop naar beoordelen, met export als tweede knop", () => {
    render(<ReviewProgress searchId="zoek-001" counts={{ open: 1, approved: 2, total: 3 }} showReviewLink />);

    const links = screen.getAllByRole("link");
    expect(links.map((link) => link.textContent)).toEqual(["Kandidaten beoordelen", "Naar export (2)"]);
    expect(links[0]).toHaveAttribute("href", "/searches/zoek-001/review");
    expect(links[0]).toHaveClass("utrecht-button-link--primary-action");
    expect(links[1]).toHaveClass("utrecht-button-link--secondary-action");
  });
});
