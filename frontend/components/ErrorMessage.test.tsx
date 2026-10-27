import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ErrorMessage } from "./ErrorMessage";

describe("ErrorMessage", () => {
  it("meldt de fout direct aan schermlezers", () => {
    render(<ErrorMessage title="Laden mislukt" />);

    expect(screen.getByRole("alert")).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 2, name: "Laden mislukt" })).toBeInTheDocument();
  });

  it("toont de uitleg en de foutcode uit de backend", () => {
    render(<ErrorMessage title="Laden mislukt" detail="Probeer het later opnieuw." correlationId="c-123" />);

    expect(screen.getByText("Probeer het later opnieuw.")).toBeInTheDocument();
    expect(screen.getByText("Foutcode: c-123")).toBeInTheDocument();
  });

  it("toont alleen de titel als er geen uitleg of foutcode is", () => {
    render(<ErrorMessage title="Laden mislukt" />);

    expect(screen.getByRole("alert").querySelectorAll("p")).toHaveLength(0);
    expect(screen.queryByText(/Foutcode/)).toBeNull();
  });
});
