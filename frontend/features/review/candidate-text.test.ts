import { describe, expect, it } from "vitest";
import { candidateDisplayName, candidateMeta, candidatePlace, cleanHeadline, profileSnippet, sortByScore, sourceName } from "./candidate-text";

describe("candidateDisplayName", () => {
  it("geeft de naam van het profiel", () => {
    expect(candidateDisplayName({ name: "Lotte Voorbeeld" })).toBe("Lotte Voorbeeld");
  });

  it("geeft 'Onbekend profiel' als de naam leeg is of alleen spaties heeft", () => {
    expect(candidateDisplayName({ name: "" })).toBe("Onbekend profiel");
    expect(candidateDisplayName({ name: "   " })).toBe("Onbekend profiel");
  });
});

describe("candidatePlace", () => {
  it("noemt het land niet dubbel als de plaats het al noemt", () => {
    expect(candidatePlace({ location: "Gent, België", country: "België" })).toBe("Gent, België");
  });

  it("zet het land achter de plaats als de plaats het niet noemt", () => {
    expect(candidatePlace({ location: "Gent", country: "België" })).toBe("Gent, België");
  });

  it("geeft alleen het land zonder plaats (ook als de backend geen location stuurt), en alleen de plaats zonder land", () => {
    expect(candidatePlace({ location: " ", country: "Nederland" })).toBe("Nederland");
    expect(candidatePlace({ country: "Nederland" })).toBe("Nederland");
    expect(candidatePlace({ location: "Arnhem", country: "" })).toBe("Arnhem");
  });
});

describe("candidateMeta", () => {
  it("zet functie en plaats achter elkaar", () => {
    expect(candidateMeta({ headline: "Inspecteur", location: "Arnhem, Nederland", country: "Nederland" })).toBe(
      "Inspecteur · Arnhem, Nederland",
    );
    expect(candidateMeta({ headline: "Inspecteur", country: "Nederland" })).toBe("Inspecteur · Nederland");
  });

  it("laat een leeg deel weg", () => {
    expect(candidateMeta({ headline: "", location: "", country: "België" })).toBe("België");
  });

  it("geeft een melding als er niets bekend is", () => {
    expect(candidateMeta({ headline: "", location: "", country: " " })).toBe("Weinig gegevens bekend.");
  });
});

describe("sortByScore", () => {
  it("zet de hoogste score eerst en kandidaten zonder score achteraan", () => {
    const sorted = sortByScore([{ score: 40 }, { score: null }, { score: 91 }, { score: 0 }]);
    expect(sorted.map((c) => c.score)).toEqual([91, 40, 0, null]);
  });

  it("verandert de lijst die je meegeeft niet", () => {
    const input = [{ score: 1 }, { score: 2 }];
    sortByScore(input);
    expect(input.map((c) => c.score)).toEqual([1, 2]);
  });
});

describe("cleanHeadline", () => {
  it("haalt een streepje of ander leesteken aan het begin weg", () => {
    expect(cleanHeadline("- Data-analist")).toBe("Data-analist");
    expect(cleanHeadline(" | Inspecteur")).toBe("Inspecteur");
    expect(cleanHeadline("Data-analist - ministerie")).toBe("Data-analist - ministerie");
  });

  it("wordt gebruikt in de regel onder de naam", () => {
    expect(candidateMeta({ headline: "- Data-analist", country: "Nederland" })).toBe("Data-analist · Nederland");
  });
});

describe("profileSnippet", () => {
  it("haalt de standaardzinnen van LinkedIn weg en houdt de rest", () => {
    const profileText =
      "Data-analist · Opleiding: Voorbeeldhogeschool · Locatie: Nederland · 28 connecties op LinkedIn. Bekijk het profiel van Testpersoon op LinkedIn, een professionele…";
    expect(profileSnippet({ profileText })).toBe("Data-analist · Opleiding: Voorbeeldhogeschool · Locatie: Nederland");
  });

  it("laat een gewone tekst ongemoeid", () => {
    expect(profileSnippet({ profileText: "Werkt bij een (fictief) inspectiebureau." })).toBe("Werkt bij een (fictief) inspectiebureau.");
  });
});

describe("sourceName", () => {
  it("toont de naam van de bron zonder '-profiel'", () => {
    expect(sourceName("LinkedIn-profiel")).toBe("LinkedIn");
    expect(sourceName("ORCID-profiel")).toBe("ORCID");
    expect(sourceName("Publicatie")).toBe("Publicatie");
  });
});
