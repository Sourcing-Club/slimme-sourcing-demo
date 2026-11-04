"use client";

import { SecondaryActionButton } from "@rijkshuisstijl-community/components-react";

type ShowMoreButtonProps = {
  /** Is alles te zien (true) of alleen een deel (false)? */
  expanded: boolean;
  onToggle: () => void;
  /** id van de tabel (of het vak) dat langer of korter wordt. */
  controls: string;
  /**
   * Waarvan meer, bijv. "fouten". Alleen voor een schermlezer: in beeld zegt de kop van het blok het al.
   * Er staan drie van deze knoppen op het beheerscherm; zo is elke knop toch te onderscheiden.
   */
  subject: string;
};

/**
 * Knop bij een ingekorte lijst op het beheerscherm: "Toon meer" of "Toon minder".
 * Bewust zonder aantal: dat zegt weinig als de lijst lang wordt. Standaard kort, zodat de blokken op een telefoon passen.
 */
export function ShowMoreButton({ expanded, onToggle, controls, subject }: ShowMoreButtonProps) {
  return (
    <SecondaryActionButton type="button" aria-expanded={expanded} aria-controls={controls} onClick={onToggle}>
      {/* Spatie buiten de verborgen tekst, anders leest een schermlezer "Toon meerfouten". */}
      {expanded ? "Toon minder" : "Toon meer"} <span className="rhc-visually-hidden">{subject}</span>
    </SecondaryActionButton>
  );
}
