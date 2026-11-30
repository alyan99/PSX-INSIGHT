import {defineConfig} from "@playwright/test";

export default defineConfig({
  testDir:"./e2e",testMatch:"**/*.e2e.ts",workers:1,
  outputDir:"../.local/playwright-results",
  webServer:{
    command:"node node_modules/next/dist/bin/next start -H 127.0.0.1 -p 3108",
    url:"http://127.0.0.1:3108",
    env:{DATA_MODE:"demo",API_ORIGIN:"http://127.0.0.1:8000"},
    reuseExistingServer:false
  },
  use:{baseURL:"http://127.0.0.1:3108",channel:"msedge",headless:true},
});
