import { describe, expect, it } from "vitest";
import { http, HttpResponse } from "msw";
import { server } from "@/mocks/server";
import { createSearch, toSearchFormData } from "./endpoints";

describe("toSearchFormData", () => {
  it("zet alleen de gekozen invoer, het zoekgebied en alle zoekmethoden in de velden", () => {
    const form = toSearchFormData({
      vacancy: { type: "text", text: "Wij zoeken een data-analist." },
      region: "nl",
      methodIds: ["orcid", "github"],
    });

    expect(form.get("vacancyText")).toBe("Wij zoeken een data-analist.");
    expect(form.has("vacancyUrl")).toBe(false);
    expect(form.has("vacancyFile")).toBe(false);
    expect(form.get("region")).toBe("nl");
    expect(form.getAll("methodIds")).toEqual(["orcid", "github"]);
  });

  it("stuurt een bestand mee als bestand", () => {
    const file = new File(["%PDF-1.7"], "vacature.pdf", { type: "application/pdf" });
    const form = toSearchFormData({ vacancy: { type: "file", file }, region: "eu", methodIds: ["orcid"] });

    expect((form.get("vacancyFile") as File).name).toBe("vacature.pdf");
    expect(form.has("vacancyText")).toBe(false);
  });
});

describe("createSearch", () => {
  it("stuurt de link naar POST /searches en geeft het id uit het 202-antwoord terug", async () => {
    let received: FormData | undefined;
    server.use(
      http.post("*/api/v1/searches", async ({ request }) => {
        received = await request.formData();
        return HttpResponse.json({ id: "zoek-123" }, { status: 202 });
      }),
    );

    const created = await createSearch({
      vacancy: { type: "url", url: "https://werkenbij.example/vacature/1" },
      region: "eu",
      methodIds: ["github"],
    });

    expect(created).toEqual({ id: "zoek-123" });
    expect(received?.get("vacancyUrl")).toBe("https://werkenbij.example/vacature/1");
    expect(received?.get("region")).toBe("eu");
  });
});
