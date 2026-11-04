import { describe, expect, it } from "vitest";
import { daysLeft, formatDate, retentionText } from "./format";

const NOW = new Date("2026-11-03T12:00:00Z");

describe("formatDate", () => {
  it("toont de datum als dd-mm-jjjj", () => {
    expect(formatDate("2026-10-01T08:00:00Z")).toBe("01-10-2026");
  });

  it("gebruikt de Nederlandse tijd, ook vlak voor middernacht UTC", () => {
    expect(formatDate("2026-10-01T23:30:00Z")).toBe("02-10-2026");
  });
});

describe("daysLeft", () => {
  it("telt een begonnen dag mee", () => {
    expect(daysLeft("2026-11-04T13:00:00Z", NOW)).toBe(2);
    expect(daysLeft("2026-12-03T12:00:00Z", NOW)).toBe(30);
  });

  it("geeft nooit minder dan 0, ook als de backend nog niet heeft opgeruimd", () => {
    expect(daysLeft("2026-11-01T12:00:00Z", NOW)).toBe(0);
  });
});

describe("retentionText", () => {
  it("noemt het aantal dagen in gewone taal", () => {
    expect(retentionText("2026-11-13T12:00:00Z", NOW)).toBe("Nog 10 dagen");
    expect(retentionText("2026-11-04T12:00:00Z", NOW)).toBe("Nog 1 dag");
    expect(retentionText("2026-11-03T11:00:00Z", NOW)).toBe("Wordt vandaag verwijderd");
  });
});
