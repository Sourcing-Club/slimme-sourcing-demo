import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  {
    rules: {
      // Harde regel (AGENTS.md §3): tekst van bronnen en AI nooit als HTML tonen.
      "react/no-danger": "error",
    },
  },
  // public/mockServiceWorker.js wordt gegenereerd door MSW (npx msw init).
  globalIgnores([".next/**", "out/**", "build/**", "next-env.d.ts", "public/mockServiceWorker.js"]),
]);

export default eslintConfig;
