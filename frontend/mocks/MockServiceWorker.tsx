"use client";

import { useEffect } from "react";

// Start de nep-backend in de browser (`npm run dev:mock` en de e2e-tests, zie app/providers.tsx).
// Wordt geladen met next/dynamic + ssr:false: msw/browser bestaat niet op de server.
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
