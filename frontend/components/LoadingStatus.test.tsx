import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { LoadingStatus } from "./LoadingStatus";

describe("LoadingStatus", () => {
  it("leest de standaardtekst voor zonder de focus te verplaatsen", () => {
    render(<LoadingStatus />);

    expect(screen.getByRole("status")).toHaveTextContent("Bezig met laden…");
  });

  it("toont een eigen tekst", () => {
    render(<LoadingStatus text="Zoekopdracht wordt gestart…" />);

    expect(screen.getByRole("status")).toHaveTextContent("Zoekopdracht wordt gestart…");
  });
});
