import { expect } from "vitest";
import { within } from "@testing-library/react";

/**
 * Controle voor een tabel met `.stack-table` (globals.css): op een telefoon wordt elke rij een blokje.
 * - Elke cel kent de kop van zijn kolom (`data-label`); die staat op een telefoon voor de waarde.
 * - De rollen staan er expliciet op. Met `display: block` vergeet Safari anders dat het een tabel is,
 *   en dan hoort een schermlezer geen kolomkoppen meer.
 */
export function expectStackTable(table: HTMLElement) {
  expect(table).toHaveAttribute("role", "table");
  for (const group of table.querySelectorAll("thead, tbody")) expect(group).toHaveAttribute("role", "rowgroup");
  for (const row of table.querySelectorAll("tr")) expect(row).toHaveAttribute("role", "row");
  for (const header of table.querySelectorAll("thead th")) expect(header).toHaveAttribute("role", "columnheader");
  for (const header of table.querySelectorAll('tbody th[scope="row"]')) expect(header).toHaveAttribute("role", "rowheader");

  const headers = within(table)
    .getAllByRole("columnheader")
    .map((header) => header.textContent);
  for (const row of table.querySelectorAll("tbody tr")) {
    Array.from(row.children).forEach((cell, index) => {
      if (cell.tagName !== "TD") return;
      expect(cell).toHaveAttribute("role", "cell");
      expect(cell).toHaveAttribute("data-label", headers[index]);
    });
  }
}
