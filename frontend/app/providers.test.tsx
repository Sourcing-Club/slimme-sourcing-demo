import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { useQueryClient } from "@tanstack/react-query";
import { Providers } from "./providers";

function ShowsRetrySetting() {
  const retry = useQueryClient().getDefaultOptions().mutations?.retry;
  return <p>mutatie opnieuw: {String(retry)}</p>;
}

describe("Providers", () => {
  it("geeft de schermen een QueryClient met onze standaardinstellingen", () => {
    render(
      <Providers>
        <ShowsRetrySetting />
      </Providers>,
    );
    expect(screen.getByText("mutatie opnieuw: false")).toBeInTheDocument();
  });
});
