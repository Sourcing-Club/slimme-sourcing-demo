import { Activity } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, screen, waitFor } from "@testing-library/react";
import userEvent, { type UserEvent } from "@testing-library/user-event";
import { delay, http, HttpResponse } from "msw";
import { queryKeys } from "@/api/query-keys";
import { server } from "@/mocks/server";
import { makeTestQueryClient, renderWithQuery } from "@/test/render";
import { NewSearchForm } from "./NewSearchForm";

const router = vi.hoisted(() => ({ push: vi.fn() }));
vi.mock("next/navigation", () => ({ useRouter: () => router }));

const SEARCHES = "*/api/v1/searches";

/**
 * Vangt elke POST /searches op. Met `rawBody` de body als tekst: een FormData met een bestand kan Node in de
 * tests niet teruglezen (`request.formData()` faalt dan), de tekst wel.
 */
function captureSearchRequests(): FormData[];
function captureSearchRequests(options: { rawBody: true }): string[];
function captureSearchRequests({ rawBody = false } = {}) {
  const requests: (FormData | string)[] = [];
  server.use(
    http.post(SEARCHES, async ({ request }) => {
      requests.push(rawBody ? await request.text() : await request.formData());
      await delay(20);
      return HttpResponse.json({ id: "zoek-123" }, { status: 202 });
    }),
  );
  return requests;
}

async function renderForm(queryClient = makeTestQueryClient()) {
  const user = userEvent.setup();
  renderWithQuery(<NewSearchForm />, queryClient);
  // Wachten tot de zoekmethoden uit de backend er zijn.
  await screen.findByLabelText("ORCID");
  return user;
}

async function fillInText(user: UserEvent, text = "Wij zoeken een toezichthoudend dierenarts.") {
  await user.type(screen.getByLabelText("Vacaturetekst"), text);
  await user.click(screen.getByLabelText("Hele EU"));
}

const startButton = () => screen.getByRole("button", { name: /Zoeken starten|Bezig met starten/ });

describe("NewSearchForm", () => {
  beforeEach(() => router.push.mockClear());

  it("start de zoekopdracht met de ingevulde gegevens en gaat naar de status (scherm 4)", async () => {
    const requests = captureSearchRequests();
    const user = await renderForm();
    await fillInText(user);
    await user.click(startButton());

    await waitFor(() => expect(router.push).toHaveBeenCalledWith("/searches/zoek-123"));
    expect(requests).toHaveLength(1);
    expect(requests[0]?.get("vacancyText")).toBe("Wij zoeken een toezichthoudend dierenarts.");
    expect(requests[0]?.get("region")).toBe("eu");
    // Alle zoekmethoden uit de backend staan standaard aan.
    expect(requests[0]?.getAll("methodIds")).toEqual(["orcid", "github"]);
  });

  it("laat het overzicht (scherm 2) opnieuw laden, zodat de nieuwe zoekopdracht erin staat", async () => {
    captureSearchRequests();
    const queryClient = makeTestQueryClient();
    queryClient.setQueryData(queryKeys.searches, []);
    const user = await renderForm(queryClient);
    await fillInText(user);
    await user.click(startButton());

    await waitFor(() => expect(router.push).toHaveBeenCalled());
    expect(queryClient.getQueryState(queryKeys.searches)?.isInvalidated).toBe(true);
  });

  it("toont bij lege invoer de fouten bij het veld, zet de focus op het eerste foute veld en start niets", async () => {
    const requests = captureSearchRequests();
    const user = await renderForm();
    await user.click(startButton());

    const text = screen.getByLabelText("Vacaturetekst");
    expect(text).toHaveAttribute("aria-invalid", "true");
    expect(text).toHaveAccessibleDescription(expect.stringContaining("Plak de tekst van de vacature."));
    expect(text).toHaveFocus();
    expect(screen.getByRole("group", { name: "Waar zoeken we?" })).toHaveAccessibleDescription(
      "Kies waar we zoeken: in Nederland of in de hele EU.",
    );
    expect(requests).toHaveLength(0);
    expect(router.push).not.toHaveBeenCalled();
  });

  it("vraagt minstens één zoekmethode", async () => {
    const requests = captureSearchRequests();
    const user = await renderForm();
    await fillInText(user);
    await user.click(screen.getByLabelText("ORCID"));
    await user.click(screen.getByLabelText("GitHub"));
    await user.click(startButton());

    expect(screen.getByRole("group", { name: "Zoekmethoden" })).toHaveAccessibleDescription(
      "Kies minstens één zoekmethode.",
    );
    expect(screen.getByLabelText("ORCID")).toHaveFocus();
    expect(requests).toHaveLength(0);
  });

  it("toont de fout van de API met foutcode, en je kunt het opnieuw proberen", async () => {
    server.use(
      http.post(SEARCHES, () =>
        HttpResponse.json(
          { title: "De vacature kon niet worden gelezen", status: 422, correlationId: "fout-042" },
          { status: 422, headers: { "Content-Type": "application/problem+json" } },
        ),
      ),
    );
    const user = await renderForm();
    await fillInText(user);
    await user.click(startButton());

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("De vacature kon niet worden gelezen");
    expect(alert).toHaveTextContent("Foutcode: fout-042");
    expect(startButton()).toBeEnabled();
    expect(router.push).not.toHaveBeenCalled();
  });

  it("start bij dubbel klikken maar één zoekopdracht", async () => {
    const requests = captureSearchRequests();
    const user = await renderForm();
    await fillInText(user);
    await user.dblClick(startButton());

    await waitFor(() => expect(router.push).toHaveBeenCalledTimes(1));
    expect(requests).toHaveLength(1);
    // Ook na het starten blijft de knop uit, tot scherm 4 er is.
    expect(startButton()).toBeDisabled();
  });

  it("stuurt HTML in de vacaturetekst als gewone tekst mee en voert die niet uit (XSS)", async () => {
    const payload = '<img src=x onerror="alert(1)">Vacature';
    const requests = captureSearchRequests();
    const user = await renderForm();
    await fillInText(user, payload);
    await user.click(startButton());

    await waitFor(() => expect(requests).toHaveLength(1));
    expect(requests[0]?.get("vacancyText")).toBe(payload);
    expect(document.querySelector("img")).toBeNull();
  });

  it("controleert de link en stuurt een https-link mee", async () => {
    const requests = captureSearchRequests();
    const user = await renderForm();
    await user.click(screen.getByLabelText("Link naar de vacature"));
    await user.click(screen.getByLabelText("Nederland"));

    const url = screen.getByLabelText("Link naar de vacature", { selector: "input[type=url]" });
    await user.type(url, "http://werkenbij.example/vacature");
    await user.click(startButton());
    expect(url).toHaveAccessibleDescription(expect.stringContaining("Vul een geldige link in."));

    await user.clear(url);
    await user.type(url, "https://werkenbij.example/vacature");
    await user.click(startButton());

    await waitFor(() => expect(requests).toHaveLength(1));
    expect(requests[0]?.get("vacancyUrl")).toBe("https://werkenbij.example/vacature");
    expect(requests[0]?.has("vacancyText")).toBe(false);
  });

  it("controleert het bestandstype en start met een pdf", async () => {
    const requests = captureSearchRequests({ rawBody: true });
    const user = userEvent.setup({ applyAccept: false });
    renderWithQuery(<NewSearchForm />);
    await screen.findByLabelText("ORCID");
    await user.click(screen.getByLabelText("Bestand uploaden"));
    await user.click(screen.getByLabelText("Hele EU"));

    const fileInput = screen.getByLabelText("Vacaturebestand");
    await user.upload(fileInput, new File(["tekst"], "vacature.txt", { type: "text/plain" }));
    await user.click(startButton());
    expect(fileInput).toHaveAccessibleDescription(expect.stringContaining("Kies een pdf- of docx-bestand."));
    expect(requests).toHaveLength(0);

    await user.upload(fileInput, new File(["%PDF-1.7"], "vacature.pdf", { type: "application/pdf" }));
    expect(screen.getByText("vacature.pdf")).toBeInTheDocument();
    await user.click(startButton());

    await waitFor(() => expect(router.push).toHaveBeenCalledWith("/searches/zoek-123"));
    expect(requests).toHaveLength(1);
    // Het bestand gaat mee met de echte naam en inhoud, en de tekst- en linkvelden niet.
    expect(requests[0]).toContain('name="vacancyFile"; filename="vacature.pdf"');
    expect(requests[0]).toContain("%PDF-1.7");
    expect(requests[0]).not.toContain('name="vacancyText"');
  });

  it("zet een bestand dat je in het sleepveld sleept in het bestandsveld", async () => {
    const user = await renderForm();
    await user.click(screen.getByLabelText("Bestand uploaden"));

    // jsdom accepteert in `input.files` alleen een echte FileList, en die kun je niet zelf maken.
    // Daarom een gewone eigenschap, zoals user-event dat ook doet bij `upload`.
    const fileInput = screen.getByLabelText<HTMLInputElement>("Vacaturebestand");
    Object.defineProperty(fileInput, "files", { configurable: true, writable: true, value: null });
    const pdf = new File(["%PDF-1.7"], "vacature.pdf", { type: "application/pdf" });
    fireEvent.drop(screen.getByText("Sleep het bestand hierheen"), { dataTransfer: { files: [pdf] } });

    // Het formulier leest het bestand uit het bestandsveld; versturen test "controleert het bestandstype".
    expect(fileInput.files?.[0]).toBe(pdf);
    expect(screen.getByText("vacature.pdf")).toBeInTheDocument();
  });

  it("opent de bestandskiezer als je op het sleepveld klikt", async () => {
    const user = await renderForm();
    await user.click(screen.getByLabelText("Bestand uploaden"));
    const openPicker = vi.spyOn(screen.getByLabelText("Vacaturebestand"), "click");

    await user.click(screen.getByText("Kies een bestand"));

    expect(openPicker).toHaveBeenCalledTimes(1);
  });

  it("legt uit dat de zoekmethoden niet geladen konden worden", async () => {
    server.use(http.get("*/api/v1/search-methods", () => HttpResponse.json({ status: 503 }, { status: 503 })));
    renderWithQuery(<NewSearchForm />);

    expect(await screen.findByRole("alert")).toHaveTextContent("De dienst is tijdelijk niet beschikbaar");
  });

  it("begint met een leeg formulier als je na het starten terugkomt op de pagina", async () => {
    captureSearchRequests();
    const user = userEvent.setup();
    // Next bewaart een pagina met <Activity> als je naar een andere pagina gaat.
    const page = (mode: "visible" | "hidden") => (
      <Activity mode={mode}>
        <NewSearchForm />
      </Activity>
    );
    const { rerender } = renderWithQuery(page("visible"));
    await screen.findByLabelText("ORCID");
    await fillInText(user);
    await user.click(startButton());
    await waitFor(() => expect(router.push).toHaveBeenCalled());

    rerender(page("hidden"));
    rerender(page("visible"));

    expect(screen.getByRole("button", { name: "Zoeken starten" })).toBeEnabled();
    expect(screen.getByLabelText("Vacaturetekst")).toHaveValue("");
    expect(screen.getByLabelText("Hele EU")).not.toBeChecked();
  });

  it("waarschuwt dat er geen persoonsgegevens in de vacature mogen", async () => {
    await renderForm();
    expect(screen.getByText(/Zet geen persoonsgegevens in de vacature/)).toBeInTheDocument();
  });
});
