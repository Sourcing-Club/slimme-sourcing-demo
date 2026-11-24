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
  // public/mockServiceWorker.js wordt gegenereerd door MSW (npx msw init), voor de nep-backend in de browser.
  globalIgnores([".next/**", "out/**", "build/**", "next-env.d.ts", "public/mockServiceWorker.js"]),
  // Rapporten van de tests (npm run test:coverage, npm run test:e2e, npm run test:integration): gegenereerd, geen eigen code.
  globalIgnores(["coverage/**", "playwright-report/**", "test-results/**", "lighthouse-report/**"]),
]);

export default eslintConfig;
