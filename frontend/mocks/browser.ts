import { setupWorker } from "msw/browser";
import { handlers } from "./handlers";

// Nep-backend in de browser, alleen met `npm run dev:mock` (zie app/providers.tsx).
// ⚠️ TIJDELIJK – weg als de backend er is (met seeder). Zie "Tijdelijk: weg als de backend er is" in frontend/README.md.
export const worker = setupWorker(...handlers);

let started: Promise<unknown> | null = null;

/**
 * Start de worker één keer. React draait effects in dev twee keer (StrictMode);
 * een tweede worker.start() geeft een fout ("already enabled network").
 */
export function startMockWorker(): Promise<unknown> {
  started ??= worker.start({ onUnhandledFrame: "bypass", quiet: true });
  return started;
}
