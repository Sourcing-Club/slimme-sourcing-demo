import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { SafeText } from "./SafeText";

describe("SafeText", () => {
  it("toont HTML uit een profiel als tekst en voert niets uit (XSS)", () => {
    const payload = '<img src=x onerror="alert(1)"><script>alert(2)</script>';
    const { container } = render(<SafeText text={`Ervaring met keuringen ${payload}`} />);

    expect(container.querySelector("img")).toBeNull();
    expect(container.querySelector("script")).toBeNull();
    expect(screen.getByText(/Ervaring met keuringen/)).toHaveTextContent(payload);
  });

  it("maakt van lege regels nieuwe alinea's", () => {
    const { container } = render(<SafeText text={"Eerste alinea.\n\nTweede alinea."} />);

    const paragraphs = container.querySelectorAll("p");
    expect(paragraphs).toHaveLength(2);
    expect(paragraphs[0]).toHaveTextContent("Eerste alinea.");
    expect(paragraphs[1]).toHaveTextContent("Tweede alinea.");
  });

  it("houdt enkele regeleinden binnen een alinea", () => {
    const { container } = render(<SafeText text={"Regel 1\nRegel 2"} />);

    expect(container.querySelectorAll("p")).toHaveLength(1);
    expect(container.querySelector("p")?.textContent).toBe("Regel 1\nRegel 2");
  });

  it.each([undefined, null, "", "   \n  "])("toont een melding als er geen tekst is (%j)", (leeg) => {
    render(<SafeText text={leeg} />);
    expect(screen.getByText("Geen tekst beschikbaar.")).toBeInTheDocument();
  });

  it("gebruikt de eigen melding voor lege tekst", () => {
    render(<SafeText text="" emptyText="Geen samenvatting." />);
    expect(screen.getByText("Geen samenvatting.")).toBeInTheDocument();
  });
});
