import { existsSync } from "node:fs";
import path from "node:path";
import { defineConfig, devices } from "@playwright/test";

// Integratietests (testplan: integratietest): de echte frontend, backend en database samen, zoals in Docker Compose.
// Start eerst de app (frontend/README.md, "Integratietests"). Eén browser is genoeg: hier gaat het om de koppeling
// met de backend. Verschillende browsers en 320 px testen de e2e-tests (playwright.config.ts).

// Lokaal staat SEED_PASSWORD in de .env naast docker-compose.yml. In de pipeline komt hij uit de omgeving.
// Het pad gaat vanaf dit bestand, zodat het niet uitmaakt vanuit welke map je het commando start.
const ENV_FILE = path.join(__dirname, "../.env");
if (!process.env.SEED_PASSWORD && existsSync(ENV_FILE)) process.loadEnvFile(ENV_FILE);

export default defineConfig({
  testDir: "./tests/integration",
  forbidOnly: Boolean(process.env.CI),
  reporter: process.env.CI ? [["github"], ["html", { open: "never" }]] : "list",
  use: {
    // Moet in ALLOWED_ORIGINS van de backend staan, anders weigert die elke POST (CSRF), ook het inloggen.
    baseURL: process.env.INTEGRATION_BASE_URL ?? "http://localhost:3000",
    trace: "retain-on-failure",
  },
  projects: [{ name: "chrome", use: { ...devices["Desktop Chrome"], channel: "chrome" } }],
});
