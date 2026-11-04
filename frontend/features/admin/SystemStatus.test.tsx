import { describe, expect, it } from "vitest";
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { makeQueryClient } from "@/api/query-client";
import type { Health } from "@/api/types";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { SystemStatus, summarize } from "./SystemStatus";

const HEALTH = "*/api/v1/health";

const allUp: Health = {
  checks: [
    { id: "api", name: "Backend / API", state: "up" },
    { id: "database", name: "Database", state: "up" },
  ],
};

function serverError(correlationId: string) {
  return HttpResponse.json(
    { title: "Er ging iets mis op de server", status: 500, correlationId },
    { status: 500, headers: { "Content-Type": "application/problem+json" } },
  );
}

describe("summarize", () => {
  it("zegt dat alles werkt als er geen storing is", () => {
    expect(summarize(allUp.checks)).toBe("Alles werkt.");
  });

  it("noemt alle onderdelen met een storing", () => {
    const checks = allUp.checks.map((check) => ({ ...check, state: "down" as const }));
    expect(summarize(checks)).toBe("Storing bij: Backend / API en Database.");
  });
});

describe("SystemStatus", () => {
  it("toont eerst een laadmelding en daarna per onderdeel de status als tekst", async () => {
    renderWithQuery(<SystemStatus />);

    expect(screen.getByRole("status")).toHaveTextContent("Status ophalen…");
    const items = await screen.findAllByRole("listitem");
    const statuses = items.map((item) => [
      within(item).getByRole("heading", { level: 3 }).textContent,
      within(item).getByText(/^(Werkt|Storing)$/).textContent,
    ]);
    expect(statuses).toEqual([
      ["Backend / API", "Werkt"],
      ["Database", "Werkt"],
      ["AI-model (Ollama)", "Werkt"],
      ["ORCID (bron)", "Werkt"],
      ["LinkedIn (bron)", "Storing"],
    ]);
  });

  it("noemt de storing bovenaan, met de tijd van controleren, en laat een schermlezer dat voorlezen", async () => {
    renderWithQuery(<SystemStatus />);

    await screen.findByText(/Storing bij/);
    expect(screen.getByRole("status")).toHaveTextContent(
      /^Storing bij: LinkedIn \(bron\)\. Gecontroleerd om \d{2}:\d{2}:\d{2}\.$/,
    );
  });

  it("controleert opnieuw bij elk bezoek aan het scherm, ook als de vorige keer net geweest is", async () => {
    let calls = 0;
    server.use(
      http.get(HEALTH, () => {
        calls += 1;
        return HttpResponse.json(allUp);
      }),
    );
    // De echte QueryClient: die bewaart data standaard 30 s, en dat mag hier niet gelden.
    const { queryClient, unmount } = renderWithQuery(<SystemStatus />, makeQueryClient());
    await screen.findByText(/Alles werkt/);
    unmount();

    renderWithQuery(<SystemStatus />, queryClient);
    await waitFor(() => expect(calls).toBe(2));
  });

  it("toont een fout van de API met de foutcode en zonder status", async () => {
    server.use(http.get(HEALTH, () => serverError("test-500")));
    renderWithQuery(<SystemStatus />);

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Er ging iets mis op de server");
    expect(alert).toHaveTextContent("Foutcode: test-500");
    expect(screen.queryByRole("list")).toBeNull();
  });

  it("controleert opnieuw met de knop en toont de nieuwe status", async () => {
    let calls = 0;
    server.use(
      http.get(HEALTH, () => {
        calls += 1;
        return HttpResponse.json(calls === 1 ? { checks: [{ ...allUp.checks[0], state: "down" }] } : allUp);
      }),
    );
    renderWithQuery(<SystemStatus />);
    expect(await screen.findByText(/Storing bij: Backend \/ API/)).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Opnieuw controleren" }));

    expect(await screen.findByText(/Alles werkt/)).toBeInTheDocument();
    expect(calls).toBe(2);
  });

  it("toont geen oude status meer als opnieuw controleren mislukt", async () => {
    let calls = 0;
    server.use(
      http.get(HEALTH, () => {
        calls += 1;
        return calls === 1 ? HttpResponse.json(allUp) : serverError("test-opnieuw");
      }),
    );
    renderWithQuery(<SystemStatus />);
    expect(await screen.findByText(/Alles werkt/)).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Opnieuw controleren" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Foutcode: test-opnieuw");
    await waitFor(() => expect(screen.queryByText(/Alles werkt/)).toBeNull());
    expect(screen.queryByRole("list")).toBeNull();
  });
});
