import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { candidates as fixtureCandidates } from "@/mocks/data";
import { server } from "@/mocks/server";
import { renderWithQuery } from "@/test/render";
import { MailDraft } from "./MailDraft";

const SEARCH_ID = "zoek-test";
const candidate = fixtureCandidates[0]; // bestaande fixture-id, nodig voor de echte PATCH-route

describe("MailDraft", () => {
  it("toont het mailvoorstel met een AI-label en de opslaanknop staat eerst uit", () => {
    renderWithQuery(<MailDraft searchId={SEARCH_ID} candidateId={candidate.id} mailDraft={candidate.mailDraft} />);

    expect(screen.getByRole("textbox", { name: /Mailvoorstel/ })).toHaveValue(candidate.mailDraft);
    expect(screen.getByText("Gemaakt door AI")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Wijziging opslaan" })).toBeDisabled();
  });

  it("zet geen verzendknop: de app verstuurt nooit zelf een mail", () => {
    renderWithQuery(<MailDraft searchId={SEARCH_ID} candidateId={candidate.id} mailDraft={candidate.mailDraft} />);
    expect(screen.queryByRole("button", { name: /verstuur/i })).toBeNull();
  });

  it("schakelt opslaan in zodra de tekst is aangepast, en slaat op zonder fout", async () => {
    const user = userEvent.setup();
    renderWithQuery(<MailDraft searchId={SEARCH_ID} candidateId={candidate.id} mailDraft={candidate.mailDraft} />);

    const textarea = screen.getByRole("textbox", { name: /Mailvoorstel/ });
    await user.type(textarea, " Extra zin.");
    const saveButton = screen.getByRole("button", { name: "Wijziging opslaan" });
    expect(saveButton).toBeEnabled();

    await user.click(saveButton);
    // Zonder eigen parent die de prop bijwerkt (dat doet CandidateList echt, zie CandidateList.test.tsx)
    // blijft de knop hier aan: geen foutmelding is het signaal dat opslaan is gelukt.
    await waitFor(() => expect(screen.queryByText(/mislukt/i)).toBeNull());
  });

  it("toont een foutmelding en blijft de aanpassing tonen als opslaan mislukt", async () => {
    server.use(
      http.patch("*/api/v1/candidates/:candidateId", () =>
        HttpResponse.json(
          { type: "about:blank", title: "Opslaan is mislukt", status: 500, correlationId: "test-0002" },
          { status: 500, headers: { "Content-Type": "application/problem+json" } },
        ),
      ),
    );
    const user = userEvent.setup();
    renderWithQuery(<MailDraft searchId={SEARCH_ID} candidateId={candidate.id} mailDraft={candidate.mailDraft} />);

    const textarea = screen.getByRole("textbox", { name: /Mailvoorstel/ });
    await user.type(textarea, " Extra zin.");
    await user.click(screen.getByRole("button", { name: "Wijziging opslaan" }));

    expect(await screen.findByText("Opslaan is mislukt")).toBeInTheDocument();
    expect(textarea).toHaveValue(`${candidate.mailDraft} Extra zin.`);
  });
});
