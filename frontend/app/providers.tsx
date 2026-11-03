"use client";

import { Suspense, useState, type ReactNode } from "react";
import dynamic from "next/dynamic";
import { QueryClientProvider } from "@tanstack/react-query";
import { makeQueryClient } from "@/api/query-client";

// Alleen met `npm run dev:mock`: dan antwoordt MSW met fictieve data in plaats van de backend.
// ⚠️ TIJDELIJK – alles met API_MOCKING / MockServiceWorker gaat weg als de backend er is (met seeder).
// Zie "Tijdelijk: weg als de backend er is" in frontend/README.md.
const API_MOCKING = process.env.NEXT_PUBLIC_API_MOCKING === "enabled";

const MockServiceWorker = dynamic(() => import("@/mocks/MockServiceWorker"), { ssr: false });

export function Providers({ children }: { children: ReactNode }) {
  // Eén QueryClient per browsertab (niet gedeeld tussen gebruikers op de server).
  const [queryClient] = useState(makeQueryClient);
  // Met mocking pas renderen als de nep-backend draait, anders gaan de eerste verzoeken langs MSW heen.
  const [mockReady, setMockReady] = useState(!API_MOCKING);
  const [onMockReady] = useState(() => () => setMockReady(true));

  return (
    <QueryClientProvider client={queryClient}>
      {API_MOCKING && (
        // Eigen Suspense-grens: alleen dit stukje wordt in de browser gerenderd, niet de hele layout.
        <Suspense fallback={null}>
          <MockServiceWorker onReady={onMockReady} />
        </Suspense>
      )}
      {mockReady ? children : null}
    </QueryClientProvider>
  );
}
