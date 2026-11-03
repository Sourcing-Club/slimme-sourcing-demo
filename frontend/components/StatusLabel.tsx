import type { ProgressStatus } from "@/api/types";

const STATUS_LABELS: Record<ProgressStatus, string> = {
  running: "Bezig",
  done: "Klaar",
  failed: "Fout",
};

// Status als tekst, niet alleen als kleur (WCAG 1.4.1). Te gebruiken voor een zoekopdracht én voor een bron (scherm 4).
export function StatusLabel({ status }: { status: ProgressStatus }) {
  return <span>{STATUS_LABELS[status]}</span>;
}
