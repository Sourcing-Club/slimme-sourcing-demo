import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { SEARCH_ID_WITH_CANDIDATES, testCandidates } from "@/mocks/data";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { MailDraft, MAX_MAIL_LENGTH } from "./MailDraft";

const SEARCH_ID = SEARCH_ID_WITH_CANDIDATES;
const candidate = testCandidates[0]; // bestaat in de nep-backend, nodig voor de PATCH-route
const draft = candidate.mailDraft ?? "";

function renderDraft(mailDraft: string | null = draft) {
  return renderWithQuery(<MailDraft searchId={SEARCH_ID} candidateId={candidate.id} mailDraft={mailDraft} />);
}

describe("MailDraft", () => {
  it("toont het voorstel met een AI-label; de opslaanknop staat eerst uit", () => {
    const { container } = renderDraft();

    expect(screen.getByRole("textbox", { name: /Mailvoorstel/ })).toHaveValue(draft);
    expect(container.querySelectorAll("[data-ai-label]")).toHaveLength(1);
    expect(screen.getByRole("button", { name: "Wijziging opslaan" })).toBeDisabled();
  });

  it("heeft geen verzendknop: de app verstuurt nooit zelf een mail", () => {
    renderDraft();
    expect(screen.queryByRole("button", { name: /verstu|verzend/i })).toBeNull();
    expect(screen.getAllByRole("button")).toHaveLength(1);
  });

  it("toont zonder voorstel een leeg tekstvak zonder AI-label", () => {
    const { container } = renderDraft(null);

    expect(screen.getByRole("textbox", { name: /Mailvoorstel/ })).toHaveValue("");
    expect(container.querySelector("[data-ai-label]")).toBeNull();
    expect(screen.getByText(/Er is nog geen voorstel/)).toBeInTheDocument();
  });

  it("stuurt de aangepaste tekst naar de backend", async () => {
    let sentBody: unknown;
    server.use(
      http.patch("*/api/v1/candidates/:candidateId", async ({ request }) => {
        sentBody = await request.json();
        return HttpResponse.json({ ...candidate, mailDraft: `${draft} Extra zin.`, mailDraftEditedByUser: true });
      }),
    );
    const user = userEvent.setup();
    renderDraft();

    await user.type(screen.getByRole("textbox", { name: /Mailvoorstel/ }), " Extra zin.");
    await user.click(screen.getByRole("button", { name: "Wijziging opslaan" }));

    await waitFor(() => expect(sentBody).toEqual({ mailDraft: `${draft} Extra zin.` }));
  });

  it("toont een foutmelding en houdt de aanpassing vast als opslaan mislukt", async () => {
    server.use(
      http.patch("*/api/v1/candidates/:candidateId", () =>
        HttpResponse.json(
          { type: "about:blank", title: "Opslaan is mislukt", status: 500, correlationId: "test-0002" },
          { status: 500, headers: { "Content-Type": "application/problem+json" } },
        ),
      ),
    );
    const user = userEvent.setup();
    renderDraft();

    const textarea = screen.getByRole("textbox", { name: /Mailvoorstel/ });
    await user.type(textarea, " Extra zin.");
    await user.click(screen.getByRole("button", { name: "Wijziging opslaan" }));

    expect(await screen.findByText("Opslaan is mislukt")).toBeInTheDocument();
    expect(screen.getByText("Foutcode: test-0002")).toBeInTheDocument();
    expect(textarea).toHaveValue(`${draft} Extra zin.`);
  });

  it("laat een te lange tekst niet opslaan en zegt waarom", async () => {
    const user = userEvent.setup();
    renderDraft("kort");

    const textarea = screen.getByRole("textbox", { name: /Mailvoorstel/ });
    await user.clear(textarea);
    await user.click(textarea);
    await user.paste("a".repeat(MAX_MAIL_LENGTH + 1));

    expect(screen.getByText(/De tekst is te lang/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Wijziging opslaan" })).toBeDisabled();
  });

  it("toont HTML in het voorstel als gewone tekst in het tekstvak", () => {
    const payload = `<img src=x onerror="alert('xss')">`;
    renderDraft(payload);

    expect(screen.getByRole("textbox", { name: /Mailvoorstel/ })).toHaveValue(payload);
    expect(document.querySelector("img")).toBeNull();
  });
});
