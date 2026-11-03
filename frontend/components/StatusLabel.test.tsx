import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { StatusLabel } from "./StatusLabel";

describe("StatusLabel", () => {
  it.each([
    ["running", "Bezig"],
    ["done", "Klaar"],
    ["failed", "Fout"],
  ] as const)("toont status %s als tekst: %s", (status, text) => {
    render(<StatusLabel status={status} />);

    expect(screen.getByText(text)).toBeInTheDocument();
  });
});
