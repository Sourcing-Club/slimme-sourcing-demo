import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import tsconfigPaths from "vite-tsconfig-paths";

// Unit- en componenttests (testplan: Vitest + Testing Library). E2e komt later met Playwright.
export default defineConfig({
  plugins: [tsconfigPaths(), react()],
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./vitest.setup.ts"],
    include: ["**/*.test.{ts,tsx}"],
    exclude: ["node_modules/**", ".next/**", "tests/e2e/**"],
    css: false,
    // NL Design System-pakketten importeren CSS; laat Vite ze verwerken in plaats van Node.
    server: { deps: { inline: [/@rijkshuisstijl-community/, /@utrecht/, /@nl-design-system/] } },
  },
});
