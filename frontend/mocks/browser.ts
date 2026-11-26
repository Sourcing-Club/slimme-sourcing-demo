import { setupWorker } from "msw/browser";
import { handlers } from "./handlers";

// Nep-backend in de browser, alleen met NEXT_PUBLIC_API_MOCKING=enabled (`npm run dev:mock` en de e2e-tests).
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
