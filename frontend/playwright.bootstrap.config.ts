import { defineConfig, type Project } from "@playwright/test";

const includeFirefox = process.env.PW_BOOTSTRAP_FIREFOX === "1";

const projects: Project[] = [
  {
    name: "chromium",
    use: { browserName: "chromium", baseURL: "http://127.0.0.1:8010" },
  },
];
if (includeFirefox)
  projects.push({
    name: "firefox",
    use: { browserName: "firefox", baseURL: "http://127.0.0.1:8012" },
  });

const server = (port: number) => ({
  command: `cd .. && E2E_BOOTSTRAP_ONLY=1 E2E_APP_ORIGIN=http://127.0.0.1:${port} uv run uvicorn scripts.e2e_server:app --host 127.0.0.1 --port ${port}`,
  url: `http://127.0.0.1:${port}/health/ready`,
  reuseExistingServer: false,
  timeout: 30000,
});

export default defineConfig({
  testDir: "./e2e",
  testMatch: "bootstrap.spec.ts",
  workers: 1,
  retries: 0,
  timeout: 120000,
  reporter: [
    ["list"],
    ["json", { outputFile: "../docs/evidence/browser-bootstrap-results.json" }],
  ],
  use: {
    baseURL: "http://127.0.0.1:8010",
    actionTimeout: 15000,
    viewport: { width: 1440, height: 900 },
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  webServer: includeFirefox ? [server(8010), server(8012)] : server(8010),
  projects,
});
