import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { countsText, ReviewProgress } from "./ReviewProgress";

describe("ReviewProgress", () => {
  it("noemt hoeveel er nog te beoordelen zijn en hoeveel zijn goedgekeurd", () => {
    expect(countsText({ open: 7, approved: 2, total: 9 })).toBe("7 te beoordelen · 2 goedgekeurd");
  });

  it("toont op scherm 5 geen knoppen, ook niet als er iemand is goedgekeurd (de Word-export is eruit)", () => {
    render(<ReviewProgress searchId="zoek-001" counts={{ open: 1, approved: 2, total: 3 }} />);
    expect(screen.queryByRole("link")).toBeNull();
    expect(screen.queryByText(/export/i)).toBeNull();
    expect(screen.queryByText(/Alles beoordeeld/)).toBeNull();
  });

  it("zegt het als alles is beoordeeld, zonder te wijzen op een export", () => {
    const { rerender } = render(<ReviewProgress searchId="zoek-001" counts={{ open: 0, approved: 2, total: 2 }} />);
    expect(screen.getByText("Alles beoordeeld.")).toBeInTheDocument();
    expect(screen.queryByText(/export/i)).toBeNull();

    rerender(<ReviewProgress searchId="zoek-001" counts={{ open: 0, approved: 0, total: 0 }} />);
    expect(screen.queryByText(/Alles beoordeeld/)).toBeNull();
  });

  it("toont op scherm 4 alleen de knop naar beoordelen", () => {
    render(<ReviewProgress searchId="zoek-001" counts={{ open: 1, approved: 2, total: 3 }} showReviewLink />);

    const links = screen.getAllByRole("link");
    expect(links.map((link) => link.textContent)).toEqual(["Kandidaten beoordelen"]);
    expect(links[0]).toHaveAttribute("href", "/searches/zoek-001/review");
    expect(links[0]).toHaveClass("utrecht-button-link--primary-action");
  });
});
