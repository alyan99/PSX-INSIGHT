import { defineConfig, globalIgnores } from "eslint/config";
import ts from "typescript-eslint";
import next from "@next/eslint-plugin-next";

export default defineConfig([
  globalIgnores([".next/**", "next-env.d.ts"]),
  ...ts.configs.recommended,
  { files: ["**/*.{ts,tsx}"], extends: [next.configs["core-web-vitals"]] },
]);
