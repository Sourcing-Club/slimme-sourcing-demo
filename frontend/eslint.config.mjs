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
  globalIgnores([".next/**", "out/**", "build/**", "next-env.d.ts"]),
]);

export default eslintConfig;
