import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

// Unit- en componenttests (testplan: Vitest + Testing Library). E2e staat in tests/e2e (Playwright).
export default defineConfig({
  plugins: [react()],
  resolve: { tsconfigPaths: true },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./vitest.setup.ts"],
    include: ["**/*.test.{ts,tsx}"],
    exclude: ["node_modules/**", ".next/**", "tests/e2e/**"],
    css: false,
    // NL Design System-pakketten importeren CSS; laat Vite ze verwerken in plaats van Node.
    server: { deps: { inline: [/@rijkshuisstijl-community/, /@utrecht/, /@nl-design-system/] } },
    // Testdekking op de kernlogica (testplan: ≥ 70%, `npm run test:coverage`). Ook bestanden zonder test tellen mee.
    // Niet meegeteld: de pagina's in app/ (dun, getest met e2e) en mocks/ en test/ (hulp voor de tests).
    coverage: {
      provider: "v8",
      include: ["api/**/*.{ts,tsx}", "auth/**/*.{ts,tsx}", "components/**/*.{ts,tsx}", "features/**/*.{ts,tsx}", "lib/**/*.{ts,tsx}"],
      exclude: ["**/*.test.{ts,tsx}"],
      thresholds: { lines: 70, statements: 70, functions: 70, branches: 70 },
    },
  },
});
