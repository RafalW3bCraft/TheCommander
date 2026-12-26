import { type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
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

test("documents upload, verify, review, correct and export", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await login(page);
  const me = await (await page.request.get("/api/auth/me")).json();
  const projectResponse = await page.request.post("/api/projects", {
    headers: { "X-CSRF-Token": me.csrf },
    data: { name: "Document QA" },
  });
  expect(projectResponse.ok()).toBeTruthy();
  const project = await projectResponse.json();

  await page.getByRole("button", { name: "Documents", exact: true }).click();
  await expect(
    page.locator("h1").filter({ hasText: "Documents" }),
  ).toBeVisible();
  await expect(page.getByText(/Test double active/)).toBeVisible();
  await page
    .getByLabel("Document project", { exact: true })
    .selectOption(project.id);

  await page
    .getByLabel("Document (PNG, JPEG or PDF)")
    .setInputFiles("../hackathons/bharatgen/examples/clean_bill.png");
  await page
    .getByRole("button", { name: "Upload and verify", exact: true })
    .click();

  const cleanRow = page
    .getByRole("button")
    .filter({ hasText: "clean_bill.png" })
    .first();
  await expect(cleanRow).toContainText("ACCEPT", { timeout: 20000 });
  await cleanRow.click();

  await expect(
    page.getByRole("heading", { name: "clean_bill.png", exact: true }),
  ).toBeVisible();
  await expect(page.getByText("grand_total", { exact: true })).toBeVisible();
  await expect(page.getByText("1298.00 INR", { exact: true })).toBeVisible();
  await expect(
    page.getByRole("img", { name: /Document page 1 of 1/ }),
  ).toBeVisible();
  await expect(page.getByText("ARITHMETIC_GRAND_TOTAL").first()).toBeVisible();
  await expect(page.getByText("FULL_FOCUSED_AGREEMENT").first()).toBeVisible();

  await page.getByLabel("Corrected final total").fill("1,300.00");
  await page.getByLabel("Review note").fill("Human checked printed line");
  await page
    .getByRole("button", { name: "Save correction", exact: true })
    .click();
  await expect(page.getByText(/Reviewed: correct/)).toBeVisible();
  await expect(page.getByText(/1300.00 INR/).first()).toBeVisible();
  await expect(
    page.getByRole("link", { name: "Export evidence JSON" }),
  ).toBeVisible();

  await page
    .getByLabel("Document (PNG, JPEG or PDF)")
    .setInputFiles("../hackathons/bharatgen/examples/inconsistent_bill.png");
  await page
    .getByRole("button", { name: "Upload and verify", exact: true })
    .click();
  const reviewRow = page
    .getByRole("button")
    .filter({ hasText: "inconsistent_bill.png" })
    .first();
  await expect(reviewRow).toContainText("REVIEW", { timeout: 20000 });
  const filter = page.getByLabel("Filter documents");
  await filter.selectOption("REVIEW");
  await expect(reviewRow).toBeVisible();
  await expect(
    page.getByRole("button").filter({ hasText: "clean_bill.png" }),
  ).toHaveCount(0);
  await filter.selectOption("");
  await reviewRow.click();
  await expect(page.getByText(/tax amounts disagree/i).first()).toBeVisible();

  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBeTruthy();
  await page.screenshot({
    path: "../docs/evidence/documents-mobile.png",
    fullPage: true,
  });
  expect(errors).toEqual([]);
});
