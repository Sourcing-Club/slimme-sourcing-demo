import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { downloadBlob, exportFileName, REVOKE_DELAY_MS } from "./download";

describe("exportFileName", () => {
  const date = new Date("2026-11-10T09:30:00Z");

  it("maakt een naam van de vacature en de datum", () => {
    expect(exportFileName("Inspecteur voedselveiligheid", date)).toBe("kandidaten-inspecteur-voedselveiligheid-2026-11-10.docx");
  });

  it("haalt accenten, leestekens en tekens die niet in een bestandsnaam mogen weg", () => {
    expect(exportFileName('Coördinator / café: "test" <a>?*', date)).toBe("kandidaten-coordinator-cafe-test-a-2026-11-10.docx");
    expect(exportFileName("../../etc/passwd", date)).toBe("kandidaten-etc-passwd-2026-11-10.docx");
  });

  it("kort een lange titel af en eindigt niet op een streepje", () => {
    const name = exportFileName("Senior beleidsmedewerker toezicht en handhaving voedselveiligheid regio Oost", date);
    expect(name).toBe("kandidaten-senior-beleidsmedewerker-toezicht-en-han-2026-11-10.docx");
  });

  it("valt terug op 'zoekopdracht' als er geen bruikbare titel is", () => {
    expect(exportFileName("", date)).toBe("kandidaten-zoekopdracht-2026-11-10.docx");
    expect(exportFileName("日本語 !!!", date)).toBe("kandidaten-zoekopdracht-2026-11-10.docx");
  });

  it("gebruikt de datum in Nederland, ook vlak na middernacht", () => {
    // 23:30 UTC op 10 november is in Nederland al 11 november.
    expect(exportFileName("Test", new Date("2026-11-10T23:30:00Z"))).toBe("kandidaten-test-2026-11-11.docx");
  });
});

describe("downloadBlob", () => {
  const createObjectURL = vi.fn(() => "blob:test-adres");
  const revokeObjectURL = vi.fn();

  beforeEach(() => {
    vi.useFakeTimers();
    // jsdom heeft deze twee functies niet.
    Object.assign(URL, { createObjectURL, revokeObjectURL });
    createObjectURL.mockClear();
    revokeObjectURL.mockClear();
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it("start de download met de goede bestandsnaam en laat geen link achter op de pagina", () => {
    const clicked: { href: string; download: string }[] = [];
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function (this: HTMLAnchorElement) {
      clicked.push({ href: this.href, download: this.download });
    });
    const blob = new Blob(["inhoud"]);

    downloadBlob(blob, "kandidaten-test.docx");

    expect(createObjectURL).toHaveBeenCalledWith(blob);
    expect(clicked).toEqual([{ href: "blob:test-adres", download: "kandidaten-test.docx" }]);
    expect(document.querySelector("a")).toBeNull();
  });

  it("ruimt het tijdelijke adres pas na een tijdje op, zodat de download niet wordt afgebroken", () => {
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});

    downloadBlob(new Blob(["inhoud"]), "kandidaten-test.docx");
    expect(revokeObjectURL).not.toHaveBeenCalled();

    vi.advanceTimersByTime(REVOKE_DELAY_MS);
    expect(revokeObjectURL).toHaveBeenCalledWith("blob:test-adres");
  });
});
