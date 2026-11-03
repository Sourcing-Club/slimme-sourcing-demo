import { describe, expect, it } from "vitest";
import { toNewSearchRequest, validateNewSearch, type NewSearchValues } from "./validate-new-search";

const valid: NewSearchValues = {
  inputType: "text",
  text: "Wij zoeken een toezichthoudend dierenarts.",
  url: "",
  file: null,
  region: "eu",
  methodIds: ["orcid"],
};

const pdf = (name = "vacature.pdf", size = 1000) => {
  const file = new File(["%PDF-1.7"], name, { type: "application/pdf" });
  Object.defineProperty(file, "size", { value: size });
  return file;
};

describe("validateNewSearch", () => {
  it("geeft geen fouten bij geldige invoer", () => {
    expect(validateNewSearch(valid)).toEqual({});
  });

  it("meldt een lege vacature, geen zoekgebied en geen zoekmethode", () => {
    const errors = validateNewSearch({ ...valid, text: "   ", region: "", methodIds: [] });

    expect(errors).toEqual({
      vacancy: "Plak de tekst van de vacature.",
      region: "Kies waar we zoeken: in Nederland of in de hele EU.",
      methods: "Kies minstens één zoekmethode.",
    });
  });

  it("accepteert alleen Nederland of de hele EU als zoekgebied", () => {
    expect(validateNewSearch({ ...valid, region: "nl" }).region).toBeUndefined();
    expect(validateNewSearch({ ...valid, region: "world" }).region).toBeDefined();
  });

  it.each(["", "werkenbij.example/vacature", "http://werkenbij.example/vacature", "javascript:alert(1)"])(
    "weigert de link %j",
    (url) => {
      expect(validateNewSearch({ ...valid, inputType: "url", url }).vacancy).toBeDefined();
    },
  );

  it("accepteert een https-link", () => {
    expect(validateNewSearch({ ...valid, inputType: "url", url: "https://werkenbij.example/vacature/1" })).toEqual({});
  });

  it("meldt een ontbrekend bestand, een verkeerd bestandstype en een te groot bestand", () => {
    const fileErrors = (file: File | null) => validateNewSearch({ ...valid, inputType: "file", file }).vacancy;

    expect(fileErrors(null)).toBe("Kies een bestand met de vacature.");
    expect(fileErrors(pdf("vacature.exe"))).toBe("Kies een pdf- of docx-bestand.");
    expect(fileErrors(pdf("vacature.pdf", 5 * 1024 * 1024 + 1))).toBe(
      "Het bestand is te groot. Kies een bestand van maximaal 5 MB.",
    );
  });

  it("accepteert pdf en docx, ook met hoofdletters in de extensie", () => {
    expect(validateNewSearch({ ...valid, inputType: "file", file: pdf("VACATURE.PDF") })).toEqual({});
    expect(validateNewSearch({ ...valid, inputType: "file", file: pdf("vacature.docx") })).toEqual({});
  });
});

describe("toNewSearchRequest", () => {
  it("neemt alleen de gekozen invoer mee, zonder spaties eromheen", () => {
    const request = toNewSearchRequest({ ...valid, text: "  Vacature  ", url: "https://andere.example" });

    expect(request).toEqual({ vacancy: { type: "text", text: "Vacature" }, region: "eu", methodIds: ["orcid"] });
  });

  it("geeft het gekozen bestand door", () => {
    const file = pdf();
    expect(toNewSearchRequest({ ...valid, inputType: "file", file }).vacancy).toEqual({ type: "file", file });
  });
});
