// Het bestand opslaan op de computer van de recruiter. Er gaat niets naar de server (featurekaart scherm 7).

/** Bestandsnaam zonder namen van kandidaten: alleen de vacature en de datum. */
export function exportFileName(vacancyTitle: string, date = new Date()): string {
  const slug = vacancyTitle
    .normalize("NFKD")
    .replace(/[̀-ͯ]/g, "") // accenten weg: é → e
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 40)
    .replace(/-+$/, "");
  const day = new Intl.DateTimeFormat("sv-SE", { timeZone: "Europe/Amsterdam" }).format(date); // jjjj-mm-dd
  return `kandidaten-${slug || "zoekopdracht"}-${day}.docx`;
}

/** Hoe lang het tijdelijke adres van het bestand blijft bestaan. Direct weghalen kan de download in sommige browsers afbreken. */
export const REVOKE_DELAY_MS = 10_000;

/** Start de download van een Blob in de browser (werkt in Edge en Chrome). */
export function downloadBlob(blob: Blob, fileName: string): void {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = fileName;
  link.hidden = true;
  document.body.append(link);
  link.click();
  link.remove();
  // Het tijdelijke adres opruimen, zodat het bestand niet in het geheugen van de browser blijft staan.
  setTimeout(() => URL.revokeObjectURL(url), REVOKE_DELAY_MS);
}
