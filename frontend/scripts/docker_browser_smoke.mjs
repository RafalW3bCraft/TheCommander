// Real-browser smoke against a locally running production Docker image.
// Requires: BASE_URL, BOOTSTRAP_TOKEN. Uses fictional data only.
import assert from "node:assert/strict";
import { chromium } from "playwright";

const baseURL = process.env.BASE_URL ?? "http://127.0.0.1:18001";
const bootstrapToken = process.env.BOOTSTRAP_TOKEN;
const shotDir = process.env.SHOT_DIR ?? "../docs/evidence";
const checkDocuments = process.env.DOCUMENTS === "1";
const username = "docker-owner-" + crypto.randomUUID().slice(0, 8);
const password = "fictional-docker-password";
if (!bootstrapToken) throw new Error("BOOTSTRAP_TOKEN is required");

const pageErrors = [];
const serverErrors = [];
const browser = await chromium.launch();
const context = await browser.newContext({
  viewport: { width: 1440, height: 900 },
});
const page = await context.newPage();
page.on("pageerror", (error) => pageErrors.push(error.message));
page.on("response", (response) => {
  if (response.status() >= 500)
    serverErrors.push(`${response.status()} ${response.url()}`);
});

try {
  await page.goto(baseURL, { waitUntil: "networkidle" });
  await page
    .getByRole("heading", { name: "Your personal engineering assistant" })
    .waitFor();
  await page
    .getByText("Copyright © 2024–2026 RafalW3bCraft · Built by RafalW3bCraft")
    .waitFor();
  await page.screenshot({ path: `${shotDir}/docker-browser-login.png` });

  await page.getByRole("button", { name: "Policies & legal" }).click();
  await page
    .getByRole("heading", { name: "Policies & legal", level: 1 })
    .waitFor();
  await page
    .getByRole("heading", { name: "Privacy Policy", level: 2 })
    .waitFor();
  await page
    .getByRole("button", { name: "Subprocessors and Providers" })
    .click();
  await page.locator(".markdown-table-wrap table").waitFor();
  await page.screenshot({ path: `${shotDir}/docker-browser-policies.png` });
  await page.getByRole("button", { name: "Back to sign in" }).click();

  await page.getByLabel("Username", { exact: true }).fill(username);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page
    .getByLabel("Bootstrap token", { exact: true })
    .fill(bootstrapToken);
  await page.getByRole("button", { name: "Create owner account" }).click();
  await page
    .getByRole("heading", { name: "Assistant", exact: true })
    .waitFor({ timeout: 15000 });

  const nav = page.getByRole("navigation", { name: "Primary" });
  for (const name of [
    "Documents",
    "Sandbox",
    "Run code",
    "Use browser",
    "Memory",
    "Skills",
    "Settings",
    "Activity",
    "Account",
    "Policies",
    "Assistant",
  ]) {
    await nav.getByRole("button", { name, exact: true }).click();
    await page.getByRole("heading", { name, exact: true, level: 1 }).waitFor();
  }
  await page.screenshot({ path: `${shotDir}/docker-browser-assistant.png` });

  await nav.getByRole("button", { name: "Memory", exact: true }).click();
  await page.getByLabel("Preference or fact").fill("Docker smoke preference");
  await page
    .getByLabel("What should I remember?")
    .fill("Persist across reload and login.");
  await page.getByRole("button", { name: "Save memory", exact: true }).click();
  await page
    .getByRole("heading", { name: "Docker smoke preference" })
    .waitFor();
  await page.screenshot({ path: `${shotDir}/docker-browser-memory.png` });

  if (checkDocuments) {
    await nav.getByRole("button", { name: "Documents", exact: true }).click();
    await page.getByText(/Test double active/).waitFor();
    await page
      .getByLabel("Document (PNG, JPEG or PDF)")
      .setInputFiles("../hackathons/bharatgen/examples/clean_bill.png");
    await page
      .getByRole("button", { name: "Upload and verify", exact: true })
      .click();
    const row = page
      .getByRole("button")
      .filter({ hasText: "clean_bill.png" })
      .first();
    await row.waitFor({ timeout: 15000 });
    await row.locator(".decision-abstain").waitFor({ timeout: 30000 });
    await page.screenshot({ path: `${shotDir}/docker-browser-documents.png` });
  }

  await page.reload({ waitUntil: "networkidle" });
  await page.getByRole("heading", { name: "Assistant", exact: true }).waitFor();
  await nav.getByRole("button", { name: "Memory", exact: true }).click();
  await page.getByText("Persist across reload and login.").waitFor();

  await page.getByRole("button", { name: "Sign out" }).click();
  await page.getByRole("button", { name: "Sign in", exact: true }).waitFor();
  await page.getByLabel("Username", { exact: true }).fill(username);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.getByRole("heading", { name: "Assistant", exact: true }).waitFor();
  await nav.getByRole("button", { name: "Memory", exact: true }).click();
  await page.getByText("Persist across reload and login.").waitFor();

  assert.deepEqual(pageErrors, [], "page errors");
  assert.deepEqual(serverErrors, [], "server errors");
  console.log(
    JSON.stringify(
      {
        status: "ok",
        baseURL,
        pages: 11,
        policies: "verified",
        memory: "persisted across reload and re-login",
        documents: checkDocuments
          ? "uploaded and processed (test double)"
          : "skipped",
        pageErrors,
        serverErrors,
      },
      null,
      2,
    ),
  );
} catch (error) {
  await page
    .screenshot({ path: `${shotDir}/docker-browser-failure.png` })
    .catch(() => {});
  console.error(error);
  process.exitCode = 1;
} finally {
  await browser.close();
}
