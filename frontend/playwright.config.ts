import {defineConfig} from "@playwright/test";

export default defineConfig({
  testDir:"./e2e",testMatch:"**/*.e2e.ts",workers:1,
  outputDir:"../.local/playwright-results",
  use:{baseURL:"http://127.0.0.1:3000",channel:"msedge",headless:true},
});

