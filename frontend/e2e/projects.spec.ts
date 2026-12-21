import { type Page } from "@playwright/test";
import { test, expect } from "./fixtures";

async function login(page: Page) {
  await page.goto("/");
  await page.getByLabel("Username", { exact: true }).fill("browser-owner");
  await page
    .getByLabel("Password", { exact: true })
    .fill("fictional-browser-password");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Assistant", exact: true }),
  ).toBeVisible();
}

test("disposable project deletion is blocked by retained memory and succeeds when empty", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await login(page);

  await expect(
    page.getByRole("button", { name: "Delete project" }),
  ).toHaveCount(0);
  await page.getByRole("button", { name: "New project" }).click();
  await page.getByLabel("Project name").fill("Disposable QA");
  await page.getByRole("button", { name: "Create project" }).click();
  await expect(
    page.getByLabel("Project").locator("option", { hasText: "Disposable QA" }),
  ).toHaveCount(1);
  const created = (await (await page.request.get("/api/projects")).json()).find(
    (project: { name: string }) => project.name === "Disposable QA",
  );
  expect(created).toBeTruthy();

  await page.getByRole("button", { name: "Memory", exact: true }).click();
  await page.getByLabel("Memory scope").selectOption(created.id);
  await page.getByLabel("Preference or fact").fill("Disposable project memory");
  await page
    .getByLabel("What should I remember?")
    .fill("Blocks deletion until removed.");
  await page.getByRole("button", { name: "Save memory", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Disposable project memory" }),
  ).toBeVisible();

  await page.getByRole("button", { name: "Assistant", exact: true }).click();
  await page.getByLabel("Project").selectOption(created.id);
  await page.getByRole("button", { name: "Delete project" }).click();
  await page
    .getByRole("button", { name: "Confirm delete Disposable QA" })
    .click();
  await expect(page.getByRole("alert")).toContainText(
    "retained records; deletion is blocked",
  );
  await page.getByRole("button", { name: "Cancel delete" }).click();
  const stillThere = await (await page.request.get("/api/projects")).json();
  expect(
    stillThere.some((project: { id: string }) => project.id === created.id),
  ).toBe(true);

  await page.getByRole("button", { name: "Assistant", exact: true }).click();
  await page.getByRole("button", { name: "New project" }).click();
  await page.getByLabel("Project name").fill("Disposable Empty");
  await page.getByRole("button", { name: "Create project" }).click();
  await expect(
    page
      .getByLabel("Project")
      .locator("option", { hasText: "Disposable Empty" }),
  ).toHaveCount(1);
  const empty = (await (await page.request.get("/api/projects")).json()).find(
    (project: { name: string }) => project.name === "Disposable Empty",
  );
  expect(empty).toBeTruthy();
  await page.getByLabel("Project").selectOption(empty.id);
  await page.getByRole("button", { name: "Delete project" }).click();
  await page
    .getByRole("button", { name: "Confirm delete Disposable Empty" })
    .click();
  await expect(
    page
      .getByLabel("Project")
      .locator("option", { hasText: "Disposable Empty" }),
  ).toHaveCount(0);
  const after = await (await page.request.get("/api/projects")).json();
  expect(after.some((project: { id: string }) => project.id === empty.id)).toBe(
    false,
  );
  await expect(
    page.getByRole("button", { name: "Delete project" }),
  ).toHaveCount(0);
  expect(errors).toEqual([]);
});
