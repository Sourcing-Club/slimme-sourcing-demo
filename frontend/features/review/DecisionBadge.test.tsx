import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { DecisionBadge } from "./DecisionBadge";

describe("DecisionBadge", () => {
  it("noemt de status in tekst, met 'Status:' ervoor voor een schermlezer", () => {
    const { container, rerender } = render(<DecisionBadge decision="open" />);
    expect(container.textContent).toBe("Status: Te beoordelen");
    expect(screen.getByText("Te beoordelen", { exact: false })).toHaveClass("decision-badge--open");

    rerender(<DecisionBadge decision="approved" />);
    expect(container.textContent).toBe("Status: Goedgekeurd");
  });

  it("toont niets voor een afgewezen kandidaat: die is verwijderd", () => {
    const { container } = render(<DecisionBadge decision="rejected" />);
    expect(container).toBeEmptyDOMElement();
  });
});
