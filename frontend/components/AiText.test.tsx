import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { AiLabel } from "./AiLabel";
import { AiText } from "./AiText";

describe("AiLabel", () => {
  it("toont zichtbaar dat de tekst door AI is gemaakt", () => {
    render(<AiLabel />);
    expect(screen.getByText(/Gemaakt door AI/)).toBeVisible();
  });

  it("geeft schermlezers de uitleg mee zonder tooltip", () => {
    const { container } = render(<AiLabel />);
    const label = container.querySelector("[data-ai-label]");

    expect(label).toHaveTextContent("Gemaakt door AI. Controleer deze tekst zelf.");
    expect(label).not.toHaveAttribute("title");
  });
});

describe("AiText", () => {
  it("zet altijd een AI-label bij de tekst", () => {
    const { container } = render(<AiText title="Waarom voorgesteld" text="Heeft 6 jaar keuringservaring." />);

    expect(container.querySelectorAll("[data-ai-label]")).toHaveLength(1);
    expect(screen.getByText("Waarom voorgesteld")).toBeInTheDocument();
    expect(screen.getByText("Heeft 6 jaar keuringservaring.")).toBeInTheDocument();
  });

  it("toont ook een label als de AI geen tekst gaf", () => {
    const { container } = render(<AiText text={null} emptyText="Geen uitleg gemaakt." />);

    expect(container.querySelector("[data-ai-label]")).not.toBeNull();
    expect(screen.getByText("Geen uitleg gemaakt.")).toBeInTheDocument();
  });

  it("toont AI-tekst met HTML veilig als tekst", () => {
    const { container } = render(<AiText text={'<a href="javascript:alert(1)">klik</a>'} />);

    expect(container.querySelector("a")).toBeNull();
    expect(screen.getByText('<a href="javascript:alert(1)">klik</a>')).toBeInTheDocument();
  });
});
