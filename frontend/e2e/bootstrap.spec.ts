import AxeBuilder from "@axe-core/playwright";
import { test, expect } from "./fixtures";

test("first-time owner onboarding, provider setup, AI request, refresh and re-login", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  const username = "owner-" + crypto.randomUUID().slice(0, 8);
  const password = "fictional-onboarding-password";

  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Your personal engineering assistant" }),
  ).toBeVisible();
  await expect(
    page.getByText(
      "Copyright © 2024–2026 RafalW3bCraft · Built by RafalW3bCraft",
    ),
  ).toBeVisible();

  await expect(
    page.getByLabel("Bootstrap token", { exact: true }),
  ).toHaveAccessibleDescription(
    /On Render,.*Environment.*BOOTSTRAP_TOKEN.*local setup.*\.env\.runtime/,
  );
  await page.getByLabel("Username", { exact: true }).fill(username);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page
    .getByLabel("Bootstrap token", { exact: true })
    .fill("test-only-bootstrap-token-not-used-in-production");
  await page.getByRole("button", { name: "Create owner account" }).click();
  await expect(
    page.getByRole("heading", { name: "Assistant", exact: true }),
  ).toBeVisible();

  for (const name of [
    "Sandbox",
    "Memory",
    "Skills",
    "Settings",
    "Activity",
    "Account",
    "Policies",
    "Assistant",
  ]) {
    await page.getByRole("button", { name, exact: true }).click();
    await expect(
      page.getByRole("heading", { name, exact: true, level: 1 }),
    ).toBeVisible();
  }

  await page.getByRole("button", { name: "Settings", exact: true }).click();
  const nebius = page.locator("section").filter({
    has: page.getByRole("heading", {
      name: "Nebius · NVIDIA inference",
      exact: true,
    }),
  });
  const importButton = page.getByRole("button", {
    name: "Import configured server credentials",
  });
  await page.getByLabel("Operator password", { exact: true }).fill(password);
  await importButton.click();
  await expect(page.getByText(/Imported nebius\./)).toBeVisible();
  await expect(
    page.getByText(/Skipped github\. Set GITHUB_REPOSITORY/),
  ).toBeVisible();
  await page.getByLabel("Operator password", { exact: true }).fill(password);
  await importButton.click();
  await expect(
    page.getByText(/No new credentials were imported/),
  ).toBeVisible();
  await nebius
    .getByRole("button", { name: "Test connection", exact: true })
    .click();
  await expect(nebius.getByText("Ready", { exact: true })).toBeVisible();

  await page.getByRole("button", { name: "Memory", exact: true }).click();
  await page.getByLabel("Preference or fact").fill("Onboarding preference");
  await page
    .getByLabel("What should I remember?")
    .fill("Keep answers concise.");
  await page.getByRole("button", { name: "Save memory", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Onboarding preference" }),
  ).toBeVisible();

  await page.getByRole("button", { name: "Assistant", exact: true }).click();
  await page
    .getByLabel("What needs your attention?")
    .fill("Review the retry tests and document the next step.");
  await page.getByRole("button", { name: "Run task", exact: true }).click();
  const details = page.getByRole("region", { name: "Run details" });
  await expect(details.locator(".status.succeeded")).toBeVisible({
    timeout: 20000,
  });
  await expect(
    details
      .locator(".result")
      .getByText(
        "Offline browser fixture: review the retry tests and document the next step.",
      ),
  ).toBeVisible();
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);

  await page.getByText("Usage and limits", { exact: true }).click();
  await expect(page.getByText(/Latest inference: 50 tokens/)).toBeVisible({
    timeout: 15000,
  });
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Assistant", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Memory", exact: true }).click();
  await expect(
    page.getByText("Keep answers concise.", { exact: true }),
  ).toBeVisible();

  await page.getByRole("button", { name: "Assistant", exact: true }).click();
  await page.getByLabel("Conversation").selectOption({ index: 1 });
  await expect(
    page.getByText(
      "Offline browser fixture: review the retry tests and document the next step.",
    ),
  ).toBeVisible();

  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(
    page.getByRole("button", { name: "Sign in", exact: true }),
  ).toBeVisible();
  await page.getByLabel("Username", { exact: true }).fill(username);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Assistant", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Memory", exact: true }).click();
  await expect(
    page.getByText("Keep answers concise.", { exact: true }),
  ).toBeVisible();
  expect(errors).toEqual([]);
});
