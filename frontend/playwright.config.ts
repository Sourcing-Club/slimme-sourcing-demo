import { defineConfig, devices } from "@playwright/test";

// E2e-tests (testplan: systeemtest, risico R8 cross-browser). Ze draaien tegen de nep-backend (MSW) in de
// browser, net als `npm run dev:mock`. Zo is er geen backend, database of taalmodel nodig in de pipeline.
const PORT = 3100;

export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  reporter: process.env.CI ? [["github"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: `http://localhost:${PORT}`,
    trace: "retain-on-failure",
  },
  // De echte Chrome en Edge (channel), niet alleen Chromium: de NVWA-werkplek gebruikt Edge.
  projects: [
    { name: "chrome", use: { ...devices["Desktop Chrome"], channel: "chrome" } },
    { name: "edge", use: { ...devices["Desktop Edge"], channel: "msedge" } },
    // Kleinste breedte uit de eis: 320 px, als telefoon (touch, mobiele viewport).
    { name: "mobile-320", use: { ...devices["Pixel 7"], channel: "chrome", viewport: { width: 320, height: 640 } } },
  ],
  // Een productiebuild met de nep-backend aan. NEXT_PUBLIC_-variabelen gaan bij `next build` in de code.
  webServer: {
    command: `npm run build && npm run start -- --port ${PORT}`,
    url: `http://localhost:${PORT}/login`,
    env: { NEXT_PUBLIC_API_MOCKING: "enabled", NEXT_TELEMETRY_DISABLED: "1" },
    reuseExistingServer: !process.env.CI,
    timeout: 180_000,
  },
});
