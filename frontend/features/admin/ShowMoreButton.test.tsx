import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ShowMoreButton } from "./ShowMoreButton";

describe("ShowMoreButton", () => {
  it("biedt in een ingekorte lijst 'Toon meer' aan, zonder aantal; een schermlezer hoort ook waarvan", () => {
    render(<ShowMoreButton expanded={false} onToggle={() => {}} controls="lijst" subject="fouten" />);

    const button = screen.getByRole("button", { name: "Toon meer fouten" });
    expect(button).toHaveAttribute("aria-expanded", "false");
    expect(button).toHaveAttribute("aria-controls", "lijst");
    expect(button.querySelector(".rhc-visually-hidden")).toHaveTextContent("fouten");
  });

  it("biedt in een volle lijst 'Toon minder' aan", () => {
    render(<ShowMoreButton expanded onToggle={() => {}} controls="lijst" subject="fouten" />);

    expect(screen.getByRole("button", { name: "Toon minder fouten" })).toHaveAttribute("aria-expanded", "true");
  });

  it("geeft een klik door", async () => {
    const onToggle = vi.fn();
    render(<ShowMoreButton expanded={false} onToggle={onToggle} controls="lijst" subject="fouten" />);

    await userEvent.click(screen.getByRole("button"));
    expect(onToggle).toHaveBeenCalledOnce();
  });
});
