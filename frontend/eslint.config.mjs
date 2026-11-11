import { defineConfig, globalIgnores } from "eslint/config";
import nextRules from "eslint-config-next/core-web-vitals";
import typescriptRules from "eslint-config-next/typescript";

const eslintConfig = defineConfig([
  ...nextRules,
  ...typescriptRules,
  {
    rules: {
      // Voorkomt beveiligingsproblemen zoals cross-site scripting (XSS).
      "react/no-danger": "error",
    },
  },
  // public/mockServiceWorker.js wordt gegenereerd door MSW (npx msw init).
  // ⚠️ TIJDELIJK (dev:mock) – haal de regel weg als dat bestand weg is.
  globalIgnores([".next/**", "out/**", "build/**", "next-env.d.ts", "public/mockServiceWorker.js"]),
  // Rapporten van de tests (npm run test:coverage, npm run test:e2e): gegenereerd, geen eigen code.
  globalIgnores(["coverage/**", "playwright-report/**", "test-results/**"]),
]);

export default eslintConfig;
