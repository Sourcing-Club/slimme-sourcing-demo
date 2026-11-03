"use client";

import { useEffect } from "react";

// Start de nep-backend in de browser (alleen `npm run dev:mock`).
// Wordt geladen met next/dynamic + ssr:false: msw/browser bestaat niet op de server.
// ⚠️ TIJDELIJK – weg als de backend er is (met seeder). Zie "Tijdelijk: weg als de backend er is" in frontend/README.md.
export default function MockServiceWorker({ onReady }: { onReady: () => void }) {
  useEffect(() => {
    let cancelled = false;
    import("./browser")
      .then(({ startMockWorker }) => startMockWorker())
      .catch(() => {
        // Lukt het niet, dan gaan verzoeken gewoon naar de echte backend (en zie je die fout in het scherm).
      })
      .finally(() => {
        if (!cancelled) onReady();
      });
    return () => {
      cancelled = true;
    };
  }, [onReady]);

  return null;
}
