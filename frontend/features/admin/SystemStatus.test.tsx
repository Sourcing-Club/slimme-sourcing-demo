import { describe, expect, it } from "vitest";
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { makeQueryClient } from "@/api/query-client";
import { queryKeys } from "@/api/query-keys";
import type { Health, SearchMethod } from "@/api/types";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { SystemStatus, summarize } from "./SystemStatus";

const HEALTH = "*/api/v1/health";
const SEARCH_METHODS = "*/api/v1/search-methods";

const healthUp: Health = { checks: [{ id: "api", name: "Backend / API", state: "up" }] };
const methodsUp: SearchMethod[] = [{ id: "orcid", name: "ORCID", state: "up" }];

function serverError(correlationId: string) {
  return HttpResponse.json(
    { title: "Er ging iets mis op de server", status: 500, correlationId },
    { status: 500, headers: { "Content-Type": "application/problem+json" } },
  );
}

/** Naam en status van elke kaart, in volgorde. */
function cardStatuses() {
  return screen.getAllByRole("listitem").map((item) => [
    within(item).getByRole("heading", { level: 4 }).textContent,
    within(item).getByText(/^(Werkt|Storing)$/).textContent,
  ]);
}

describe("summarize", () => {
  it("zegt dat alles werkt als er geen storing is", () => {
    expect(summarize([...healthUp.checks, ...methodsUp])).toBe("Alles werkt.");
  });

  it("noemt alle onderdelen met een storing", () => {
    const down = [...healthUp.checks, ...methodsUp].map((item) => ({ ...item, state: "down" as const }));
    expect(summarize(down)).toBe("Storing bij: Backend / API en ORCID.");
  });
});

describe("SystemStatus", () => {
  it("toont eerst een laadmelding en daarna het systeem en de zoekmethoden met hun status als tekst", async () => {
    renderWithQuery(<SystemStatus />);

    expect(screen.getByRole("status")).toHaveTextContent("Status ophalen…");
    await screen.findByRole("heading", { name: "Zoekmethoden" });
    expect(screen.getByRole("heading", { level: 3, name: "Systeem" })).toBeInTheDocument();
    expect(cardStatuses()).toEqual([
      ["Backend / API", "Werkt"],
      ["Database", "Werkt"],
      ["AI-model (Open WebUI)", "Werkt"],
      ["ORCID", "Werkt"],
      ["GitHub", "Storing"],
    ]);
  });

  it("haalt de zoekmethoden uit dezelfde plek als scherm 3 (zelfde endpoint en cache)", async () => {
    const { queryClient } = renderWithQuery(<SystemStatus />);

    await screen.findByRole("heading", { name: "Zoekmethoden" });
    const cached = queryClient.getQueryData<SearchMethod[]>(queryKeys.searchMethods);
    expect(cached?.map((method) => method.id)).toEqual(["orcid", "github"]);
  });

  it("noemt de storing bovenaan, met de tijd van controleren, en laat een schermlezer dat voorlezen", async () => {
    renderWithQuery(<SystemStatus />);

    await screen.findByText(/Storing bij/);
    expect(screen.getByRole("status")).toHaveTextContent(/^Storing bij: GitHub\. Gecontroleerd om \d{2}:\d{2}:\d{2}\.$/);
  });

  it("toont een fout bij het systeem, en de zoekmethoden gewoon", async () => {
    server.use(http.get(HEALTH, () => serverError("test-health")));
    renderWithQuery(<SystemStatus />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Foutcode: test-health");
    expect(cardStatuses()).toEqual([
      ["ORCID", "Werkt"],
      ["GitHub", "Storing"],
    ]);
    // Geen samenvatting: die zou "alles werkt" kunnen zeggen terwijl het systeem onbekend is.
    expect(screen.queryByRole("status")).toBeNull();
  });

  it("toont een fout bij de zoekmethoden, en het systeem gewoon", async () => {
    server.use(http.get(SEARCH_METHODS, () => serverError("test-methods")));
    renderWithQuery(<SystemStatus />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Foutcode: test-methods");
    expect(cardStatuses()).toHaveLength(3);
    expect(screen.queryByRole("status")).toBeNull();
  });

  it("controleert systeem en zoekmethoden opnieuw met de knop en toont de nieuwe status", async () => {
    let calls = 0;
    server.use(
      http.get(HEALTH, () => HttpResponse.json(healthUp)),
      http.get(SEARCH_METHODS, () => {
        calls += 1;
        return HttpResponse.json(calls === 1 ? [{ ...methodsUp[0], state: "down" }] : methodsUp);
      }),
    );
    renderWithQuery(<SystemStatus />);
    expect(await screen.findByText(/Storing bij: ORCID/)).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Opnieuw controleren" }));

    expect(await screen.findByText(/Alles werkt/)).toBeInTheDocument();
    expect(calls).toBe(2);
  });

  it("toont geen oude status meer als opnieuw controleren mislukt", async () => {
    let calls = 0;
    server.use(
      http.get(HEALTH, () => {
        calls += 1;
        return calls === 1 ? HttpResponse.json(healthUp) : serverError("test-opnieuw");
      }),
    );
    renderWithQuery(<SystemStatus />);
    expect(await screen.findByText("Backend / API")).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Opnieuw controleren" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Foutcode: test-opnieuw");
    await waitFor(() => expect(screen.queryByText("Backend / API")).toBeNull());
  });

  it("controleert opnieuw bij elk bezoek aan het scherm, ook als de vorige keer net geweest is", async () => {
    let calls = 0;
    server.use(
      http.get(HEALTH, () => {
        calls += 1;
        return HttpResponse.json(healthUp);
      }),
    );
    // De echte QueryClient: die bewaart data standaard 30 s, en dat mag hier niet gelden.
    const { queryClient, unmount } = renderWithQuery(<SystemStatus />, makeQueryClient());
    await screen.findByText("Backend / API");
    unmount();

    renderWithQuery(<SystemStatus />, queryClient);
    await waitFor(() => expect(calls).toBe(2));
  });
});
