import AxeBuilder from "@axe-core/playwright";
import { test, expect } from "./fixtures";

test("policies are readable before and after sign-in with attribution", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto("/");

  const attribution = page.getByText(
    "Copyright © 2024–2026 RafalW3bCraft · Built by RafalW3bCraft",
  );
  await expect(attribution).toBeVisible();

  await page.getByRole("button", { name: "Policies & legal" }).click();
  await expect(
    page.getByRole("heading", { name: "Policies & legal", level: 1 }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Privacy Policy", level: 2 }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Terms of Service" }).click();
  await expect(
    page.getByRole("heading", { name: "Terms of Service", level: 2 }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Terms of Service" }),
  ).toHaveAttribute("aria-current", "true");
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);

  await page.getByRole("button", { name: "Back to sign in" }).click();
  await page.getByLabel("Username", { exact: true }).fill("browser-owner");
  await page
    .getByLabel("Password", { exact: true })
    .fill("fictional-browser-password");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Assistant", exact: true }),
  ).toBeVisible();

  await page.getByRole("button", { name: "Policies", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Policies", exact: true }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Open Source and Attribution" })
    .click();
  await expect(
    page.getByRole("heading", { name: "Open Source and Attribution" }),
  ).toBeVisible();
  await expect(page.getByText("MIT License").first()).toBeVisible();
  await expect(page.getByText(/RafalW3bCraft/).first()).toBeVisible();

  await page
    .getByRole("button", { name: "Subprocessors and Providers" })
    .click();
  await expect(page.locator(".markdown-table-wrap table")).toBeVisible();
  await expect(
    page.locator(".markdown-table-wrap th").filter({ hasText: "Provider" }),
  ).toBeVisible();
  await expect(attribution).toBeVisible();
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);

  await page.setViewportSize({ width: 375, height: 812 });
  await page.getByRole("button", { name: "Privacy Policy" }).click();
  await expect(
    page.getByRole("heading", { name: "Privacy Policy", level: 2 }),
  ).toBeVisible();
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  expect(overflow).toBeLessThanOrEqual(1);
  expect(errors).toEqual([]);
});
