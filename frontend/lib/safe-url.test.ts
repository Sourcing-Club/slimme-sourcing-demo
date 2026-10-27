import { describe, expect, it } from "vitest";
import { toSafeHttpsUrl } from "./safe-url";

describe("toSafeHttpsUrl", () => {
  it("laat een gewone https-link door", () => {
    expect(toSafeHttpsUrl("https://orcid.org/0000-0000-0000-0000")).toBe(
      "https://orcid.org/0000-0000-0000-0000",
    );
  });

  it("haalt spaties aan begin en eind weg", () => {
    expect(toSafeHttpsUrl("  https://voorbeeld.nl/profiel  ")).toBe("https://voorbeeld.nl/profiel");
  });

  it.each([
    ["javascript-link", "javascript:alert(1)"],
    ["javascript met hoofdletters en spatie", " JaVaScRiPt:alert(1)"],
    ["javascript met regeleinde erin", "java\nscript:alert(1)"],
    ["data-link", "data:text/html,<script>alert(1)</script>"],
    ["vbscript-link", "vbscript:msgbox(1)"],
    ["http zonder s", "http://voorbeeld.nl"],
    ["ftp", "ftp://voorbeeld.nl/bestand"],
    ["relatief pad", "/kandidaten/1"],
    ["protocol-relatief", "//kwaadaardig.example"],
    ["inloggegevens in de link", "https://gebruiker:wachtwoord@voorbeeld.nl"],
    ["lege tekst", "   "],
    ["geen geldige url", "geen url"],
  ])("weigert %s", (_naam, invoer) => {
    expect(toSafeHttpsUrl(invoer)).toBeNull();
  });

  it("weigert waarden die geen tekst zijn", () => {
    expect(toSafeHttpsUrl(undefined)).toBeNull();
    expect(toSafeHttpsUrl(null)).toBeNull();
    expect(toSafeHttpsUrl(42)).toBeNull();
    expect(toSafeHttpsUrl({ href: "https://voorbeeld.nl" })).toBeNull();
  });

  it("weigert extreem lange links", () => {
    expect(toSafeHttpsUrl(`https://voorbeeld.nl/${"a".repeat(3000)}`)).toBeNull();
  });
});
