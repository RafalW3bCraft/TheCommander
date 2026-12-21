import { type Page } from "@playwright/test";
import { test, expect } from "./fixtures";
import AxeBuilder from "@axe-core/playwright";
async function login(page: Page) {
  await page.goto("/");
  await page.getByLabel("Username", { exact: true }).fill("browser-owner");
  await page
    .getByLabel("Password", { exact: true })
    .fill("fictional-browser-password");
  const loginResponse = page.waitForResponse(
    (response) =>
      response.url().endsWith("/api/auth/login") &&
      response.request().method() === "POST",
  );
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  expect((await loginResponse).status(), "real sign-in must succeed").toBe(200);
  await expect(
    page.getByRole("heading", { name: "Assistant", exact: true }),
  ).toBeVisible();
}
test("desktop owner memory connections three skills approvals and receipts", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await login(page);
  await expect(
    page.getByRole("button", { name: "Start dictation", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Memory", exact: true }).click();
  await page.getByLabel("Preference or fact").fill("Browser preference");
  await page
    .getByLabel("What should I remember?")
    .fill("Use three short bullets.");
  await page
    .getByLabel("Memory expiry (optional, your browser’s local time)")
    .fill("2030-01-01T12:00");
  await page.getByRole("button", { name: "Save memory", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Browser preference" }),
  ).toBeVisible();
  await page.reload();
  await page.getByRole("button", { name: "Memory", exact: true }).click();
  await expect(
    page.getByText("Use three short bullets.", { exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Edit Browser preference" }).click();
  await page
    .getByLabel("What should I remember?")
    .fill("Use concise paragraphs.");
  await page.getByRole("button", { name: "Save correction" }).click();
  await expect(
    page.getByText("Use concise paragraphs.", { exact: true }),
  ).toBeVisible();
  const memories = await (await page.request.get("/api/memory")).json();
  expect(
    memories.find(
      (memory: { key: string; expires_at: string }) =>
        memory.key === "Browser preference",
    ).expires_at,
  ).toBeTruthy();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export memory" }).click();
  expect((await download).suggestedFilename()).toBe("thecommander-memory.json");
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  for (const name of [
    "Nebius · NVIDIA inference",
    "GitHub",
    "Tavily research",
    "Workspace notes",
  ]) {
    const section = page
      .locator("section")
      .filter({ has: page.getByRole("heading", { name, exact: true }) });
    if (name !== "Workspace notes")
      await section
        .getByLabel("API credential", { exact: true })
        .fill("offline-fixture-secret");
    if (name === "GitHub")
      await section
        .getByLabel("Repository", { exact: true })
        .fill("fictional/browser");
    if (name === "Tavily research")
      await section
        .getByLabel("Approved research domains (comma separated)")
        .fill("docs.python.org");
    await section
      .getByRole("button", {
        name:
          name === "Workspace notes" ? "Enable workspace" : "Save connection",
        exact: true,
      })
      .click();
    await section
      .getByRole("button", { name: "Test connection", exact: true })
      .click();
    await expect(section.getByText("Ready", { exact: true })).toBeVisible();
  }
  await page.getByRole("button", { name: "Skills", exact: true }).click();
  for (const name of [
    "Engineering briefing",
    "Follow-through",
    "Research to action",
  ]) {
    const section = page
      .locator("section")
      .filter({ has: page.getByRole("heading", { name, exact: true }) });
    await section
      .getByLabel("What needs your attention?")
      .fill("Review retry handling for " + name);
    await section
      .getByRole("button", { name: "Run task", exact: true })
      .click();
    const details = page.getByRole("region", { name: "Run details" });
    if (name === "Research to action") {
      await expect(
        details.getByText("waiting approval", { exact: true }),
      ).toBeVisible({ timeout: 20000 });
      await details.getByRole("button", { name: "Edit proposal" }).click();
      await details.getByLabel("Issue title").fill("Reviewed retry safety");
      await details
        .getByRole("button", { name: "Save and require new approval" })
        .click();
      await expect(
        details.getByRole("heading", { name: "Reviewed retry safety" }),
      ).toBeVisible();
      await details
        .getByRole("button", { name: "Approve this exact issue" })
        .click();
      await expect(
        details.getByRole("link", { name: "Open verified issue ↗" }),
      ).toHaveAttribute(
        "href",
        "https://github.com/fictional/browser/issues/1",
        { timeout: 15000 },
      );
    } else
      await expect(
        details
          .getByText("succeeded", { exact: true })
          .filter({ visible: true }),
      ).toBeVisible({ timeout: 20000 });
    await details.getByRole("button", { name: "Close details" }).click();
  }
  await page.getByRole("button", { name: "Activity", exact: true }).click();
  await expect(page.locator(".run-item")).toHaveCount(3);
  await page.screenshot({
    path: "../docs/evidence/browser-desktop.png",
    fullPage: true,
  });
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.getByRole("button", { name: "Memory", exact: true }).click();
  await page.getByRole("button", { name: "Delete Browser preference" }).click();
  await expect(
    page.getByRole("heading", { name: "Browser preference" }),
  ).toHaveCount(0);
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(
    page.getByRole("button", { name: "Sign in", exact: true }),
  ).toBeVisible();
  expect(errors).toEqual([]);
});
test("mobile keyboard schedule survives closed page and can be edited paused deleted", async ({
  page,
  context,
}) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await login(page);
  const me = await (await page.request.get("/api/auth/me")).json();
  for (const kind of ["nebius", "workspace"])
    expect(
      (
        await page.request.put("/api/connections/" + kind, {
          headers: { "X-CSRF-Token": me.csrf },
          data: {
            secret: "offline-fixture-secret",
            enabled: true,
            revision: (
              await (await page.request.get("/api/connections")).json()
            ).find((c: { kind: string }) => c.kind === kind).revision,
          },
        })
      ).ok(),
    ).toBeTruthy();
  await page
    .getByLabel("Scheduled task")
    .fill("Offline browser scheduled follow-through");
  const future = new Date(Date.now() + 60000);
  const local = new Date(future.getTime() - future.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 16);
  await page.getByLabel("First run (your browser’s local time)").fill(local);
  await page
    .getByRole("button", { name: "Schedule task", exact: true })
    .click();
  await expect(
    page.getByRole("heading", {
      name: "Offline browser scheduled follow-through",
    }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Pause", exact: true }).click();
  await expect(page.getByText("paused", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Edit schedule" }).click();
  const past = new Date(Date.now() - 60000);
  await page
    .getByLabel("First run (your browser’s local time)")
    .fill(
      new Date(past.getTime() - past.getTimezoneOffset() * 60000)
        .toISOString()
        .slice(0, 16),
    );
  await page
    .getByRole("button", { name: "Save schedule", exact: true })
    .click();
  await page.getByRole("button", { name: "Resume", exact: true }).click();
  await expect(page.getByText("paused", { exact: true })).toHaveCount(0);
  await page.close();
  const next = await context.newPage();
  await next.setViewportSize({ width: 375, height: 812 });
  await next.goto("/");
  await expect(
    next.getByRole("heading", { name: "Assistant", exact: true }),
  ).toBeVisible();
  await expect(
    next
      .getByRole("button")
      .filter({ hasText: "Offline browser scheduled follow-through" })
      .first(),
  ).toContainText("succeeded", { timeout: 15000 });
  await next.keyboard.press("Tab");
  expect(await next.evaluate(() => document.activeElement?.tagName)).not.toBe(
    "BODY",
  );
  expect(
    await next.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBeTruthy();
  await next.screenshot({
    path: "../docs/evidence/browser-mobile.png",
    fullPage: true,
  });
  expect((await new AxeBuilder({ page: next }).analyze()).violations).toEqual(
    [],
  );
  await next.getByRole("button", { name: "Delete schedule" }).click();
  await expect(
    next.getByRole("heading", {
      name: "Offline browser scheduled follow-through",
    }),
  ).toHaveCount(0);
});

test("expired session returns to sign-in and tablet navigation remains usable", async ({
  page,
  context,
}) => {
  await page.setViewportSize({ width: 768, height: 1024 });
  await login(page);
  await page.getByText("Usage and limits", { exact: true }).click();
  await expect(page.getByText(/Daily limits:/)).toBeVisible();
  for (const destination of [
    "Memory",
    "Skills",
    "Settings",
    "Activity",
    "Assistant",
  ]) {
    await page.getByRole("button", { name: destination, exact: true }).click();
    await expect(
      page.getByRole("heading", { name: destination, exact: true }),
    ).toBeVisible();
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  }
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBeTruthy();
  await page.screenshot({
    path: "../docs/evidence/browser-tablet.png",
    fullPage: true,
  });
  await context.clearCookies();
  // Either the next navigation or the background poll detects the expired
  // session; both paths must end at the sign-in screen without app navigation.
  await page
    .getByRole("button", { name: "Memory", exact: true })
    .click({ timeout: 3000 })
    .catch(() => {});
  await expect(
    page.getByRole("button", { name: "Sign in", exact: true }),
  ).toBeVisible({ timeout: 15000 });
  await expect(page.getByRole("navigation", { name: "Primary" })).toHaveCount(
    0,
  );
});

test("delayed responses preserve memory search, edits, selected notes and cancelled runs", async ({
  page,
}) => {
  await login(page);
  const me = await (await page.request.get("/api/auth/me")).json();
  const headers = { "X-CSRF-Token": me.csrf };
  for (const key of ["Race Alpha", "Race Beta"])
    expect(
      (
        await page.request.post("/api/memory", {
          headers,
          data: { key, content: key, kind: "explicit" },
        })
      ).ok(),
    ).toBeTruthy();
  await page.getByRole("button", { name: "Memory", exact: true }).click();
  await page.getByRole("button", { name: "Edit Race Alpha" }).click();
  let releaseSave!: () => void;
  const saveGate = new Promise<void>((resolve) => {
    releaseSave = resolve;
  });
  let saveArrived!: () => void;
  const saveSeen = new Promise<void>((resolve) => {
    saveArrived = resolve;
  });
  await page.route("**/api/memory/*", async (route) => {
    if (route.request().method() !== "PUT") return route.continue();
    const response = await route.fetch();
    saveArrived();
    await saveGate;
    await route.fulfill({ response });
  });
  await page.getByLabel("What should I remember?").fill("Corrected Alpha");
  await page.getByRole("button", { name: "Save correction" }).click();
  await saveSeen;
  await expect(
    page.getByRole("button", { name: "Edit Race Beta" }),
  ).toBeDisabled();
  await expect(
    page.getByRole("button", { name: "Cancel edit" }),
  ).toBeDisabled();
  await page.getByLabel("Search memory").fill("Race Beta");
  await expect(
    page.getByRole("heading", { name: "Race Alpha", exact: true }),
  ).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: "Cancel edit" }),
  ).toBeDisabled();
  releaseSave();
  await expect(
    page.getByRole("button", { name: "Edit Race Beta" }),
  ).toBeEnabled();
  await expect(
    page.getByRole("heading", { name: "Race Alpha", exact: true }),
  ).toHaveCount(0);
  await expect(page.getByLabel("Search memory")).toHaveValue("Race Beta");
  await page.getByRole("button", { name: "Edit Race Beta" }).click();
  await page.getByRole("button", { name: "Delete Race Beta" }).click();
  await expect(
    page.getByRole("heading", { name: "Remember something" }),
  ).toBeVisible();
  await page.unroute("**/api/memory/*");

  for (const kind of ["nebius", "workspace", "github", "tavily"])
    expect(
      (
        await page.request.put("/api/connections/" + kind, {
          headers,
          data: {
            revision: (
              await (await page.request.get("/api/connections")).json()
            ).find((c: { kind: string }) => c.kind === kind).revision,
            secret: "offline-fixture-secret",
            enabled: true,
            repository: "fictional/browser",
            domains: ["docs.python.org"],
          },
        })
      ).ok(),
    ).toBeTruthy();
  for (const name of ["race-alpha.md", "race-beta.md"])
    expect(
      (
        await page.request.post("/api/notes", {
          headers,
          data: { name, content: "Content of " + name },
        })
      ).ok(),
    ).toBeTruthy();
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page.getByRole("button", { name: "Load saved notes" }).click();
  let releaseNote!: () => void;
  const noteGate = new Promise<void>((resolve) => {
    releaseNote = resolve;
  });
  let noteArrived!: () => void;
  const noteSeen = new Promise<void>((resolve) => {
    noteArrived = resolve;
  });
  await page.route("**/api/notes/race-alpha.md", async (route) => {
    const response = await route.fetch();
    noteArrived();
    await noteGate;
    await route.fulfill({ response });
  });
  await page
    .getByRole("button", { name: "race-alpha.md", exact: true })
    .click();
  await noteSeen;
  await page.getByRole("button", { name: "race-beta.md", exact: true }).click();
  await expect(
    page.getByText("Content of race-beta.md", { exact: true }),
  ).toBeVisible();
  const deliveredNote = page.waitForResponse("**/api/notes/race-alpha.md");
  releaseNote();
  await (await deliveredNote).finished();
  await page.evaluate(
    () =>
      new Promise<void>((resolve) =>
        requestAnimationFrame(() => requestAnimationFrame(() => resolve())),
      ),
  );
  await expect(
    page.getByRole("heading", { name: "race-beta.md" }),
  ).toBeVisible();
  await expect(
    page.getByText("Content of race-beta.md", { exact: true }),
  ).toBeVisible();
  await page.unroute("**/api/notes/race-alpha.md");

  await page.getByRole("button", { name: "Skills", exact: true }).click();
  const research = page.locator("section").filter({
    has: page.getByRole("heading", { name: "Research to action", exact: true }),
  });
  await research
    .getByLabel("What needs your attention?")
    .fill("Race approval cancellation");
  await research.getByRole("button", { name: "Run task", exact: true }).click();
  const details = page.getByRole("region", { name: "Run details" });
  await expect(
    details.getByText("waiting approval", { exact: true }),
  ).toBeVisible({ timeout: 20000 });
  let releasePoll!: () => void;
  const pollGate = new Promise<void>((resolve) => {
    releasePoll = resolve;
  });
  let pollArrived!: () => void;
  const pollSeen = new Promise<void>((resolve) => {
    pollArrived = resolve;
  });
  let held = false;
  await page.route(/\/api\/runs\/[^/]+$/, async (route) => {
    if (held || route.request().method() !== "GET") return route.continue();
    held = true;
    const response = await route.fetch();
    pollArrived();
    await pollGate;
    await route.fulfill({ response });
  });
  try {
    await pollSeen;
    await details.getByRole("button", { name: "Cancel further work" }).click();
    await expect(details.locator(".status.cancelled")).toBeVisible({
      timeout: 15000,
    });
    const deliveredPoll = page.waitForResponse(/\/api\/runs\/[^/]+$/);
    releasePoll();
    await (await deliveredPoll).finished();
    await page.evaluate(
      () =>
        new Promise<void>((resolve) =>
          requestAnimationFrame(() => requestAnimationFrame(() => resolve())),
        ),
    );
    await expect(details.locator(".status.cancelled")).toBeVisible({
      timeout: 15000,
    });
    await expect(
      details.getByRole("button", { name: "Approve this exact issue" }),
    ).toHaveCount(0);
  } finally {
    releasePoll();
  }
});

test("conversation switching ignores delayed history", async ({ page }) => {
  await login(page);
  const me = await (await page.request.get("/api/auth/me")).json();
  const headers = { "X-CSRF-Token": me.csrf };
  const first = await (
    await page.request.post("/api/runs", {
      headers,
      data: { prompt: "History race alpha" },
    })
  ).json();
  const second = await (
    await page.request.post("/api/runs", {
      headers,
      data: { prompt: "History race beta" },
    })
  ).json();
  await page.reload();
  await expect(
    page
      .getByRole("combobox", { name: "Conversation", exact: true })
      .locator("option", { hasText: "History race alpha" }),
  ).toHaveCount(1);
  let release!: () => void;
  let arrived!: () => void;
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  const seen = new Promise<void>((resolve) => {
    arrived = resolve;
  });
  const path = "**/api/conversations/" + first.conversation_id + "/messages";
  await page.route(path, async (route) => {
    const response = await route.fetch();
    arrived();
    await gate;
    await route.fulfill({ response });
  });
  try {
    await page
      .getByRole("combobox", { name: "Conversation", exact: true })
      .selectOption(first.conversation_id);
    await Promise.race([
      seen,
      new Promise((_, reject) =>
        setTimeout(
          () => reject(new Error("History request did not arrive")),
          10000,
        ),
      ),
    ]);
    await page
      .getByRole("combobox", { name: "Conversation", exact: true })
      .selectOption(second.conversation_id);
    await expect(
      page.locator(".message").filter({ hasText: "History race beta" }),
    ).toBeVisible();
    const delivered = page.waitForResponse(path);
    release();
    await (await delivered).finished();
    await page.evaluate(
      () =>
        new Promise<void>((resolve) =>
          requestAnimationFrame(() => requestAnimationFrame(() => resolve())),
        ),
    );
    const visibleHistory = await page.locator(".message").allTextContents();
    expect(visibleHistory.join(" ")).not.toContain("History race alpha");
    expect(visibleHistory.join(" ")).toContain("History race beta");
    await expect(
      page.locator(".message").filter({ hasText: "History race beta" }),
    ).toBeVisible();
    await page
      .getByRole("combobox", { name: "Conversation", exact: true })
      .selectOption("");
    await expect(page.locator(".message")).toHaveCount(0);
  } finally {
    release();
    if (!page.isClosed()) await page.unroute(path);
  }
});

test("settings persist and expose redacted health and privacy controls", async ({
  page,
}) => {
  await login(page);
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page
    .getByRole("button", { name: "Model and limits", exact: true })
    .click();
  await page.getByLabel("Response token limit").fill("512");
  await page.getByRole("button", { name: "Save model and limits" }).click();
  await expect(page.getByRole("status")).toContainText("Settings saved");
  await page.reload();
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page
    .getByRole("button", { name: "Model and limits", exact: true })
    .click();
  await expect(page.getByLabel("Response token limit")).toHaveValue("512");
  await page.getByRole("button", { name: "System", exact: true }).click();
  await expect(
    page.getByText("ENCRYPTION_KEY: configured", { exact: true }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Data and privacy", exact: true })
    .click();
  await page.getByRole("button", { name: "Manage memory" }).click();
  await expect(
    page.getByRole("heading", { name: "Memory", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  await page
    .getByRole("button", { name: "Model and limits", exact: true })
    .click();
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  await page.screenshot({
    path: "../docs/evidence/browser-settings.png",
    fullPage: true,
  });
});

test("empty memory and revoked inference show recoverable persisted states", async ({
  page,
}) => {
  await login(page);
  await page.getByRole("button", { name: "Memory", exact: true }).click();
  await page.getByLabel("Search memory").fill("no-match-disconnection-check");
  await expect(page.locator(".empty")).toContainText("No memories match");

  await page.getByRole("button", { name: "Settings", exact: true }).click();
  const nebius = page.locator("section").filter({
    has: page.getByRole("heading", {
      name: "Nebius · NVIDIA inference",
      exact: true,
    }),
  });
  await nebius.locator('input[type="password"]').fill("offline-fixture-secret");
  await nebius
    .getByRole("button", { name: "Save connection", exact: true })
    .click();
  await nebius.getByRole("button", { name: "Revoke", exact: true }).click();
  await expect(nebius.getByText("Removed", { exact: true })).toBeVisible();
  await nebius.locator('input[type="password"]').fill("placeholder");
  await nebius
    .getByRole("button", { name: "Save connection", exact: true })
    .click();
  await expect(nebius.getByRole("alert")).toContainText(
    "Enter a real provider credential",
  );
  await expect(nebius.getByText("Removed", { exact: true })).toBeVisible();

  await page.getByRole("button", { name: "Assistant", exact: true }).click();
  const prompt = "Do not infer after the owner revoked the connection";
  await page
    .getByLabel("What needs your attention?", { exact: true })
    .fill(prompt);
  const created = page.waitForResponse(
    (response) =>
      response.url().endsWith("/api/runs") &&
      response.request().method() === "POST",
  );
  await page.getByRole("button", { name: "Run task", exact: true }).click();
  const run = await (await created).json();
  const details = page.getByRole("region", { name: "Run details" });
  await expect(details.getByRole("alert")).toContainText(
    "Configure the nebius connection first",
  );
  const persisted = await (
    await page.request.get("/api/runs/" + run.id)
  ).json();
  expect(persisted.status).toBe("failed");
  expect(
    persisted.events.some(
      (event: { kind: string }) => event.kind === "inference",
    ),
  ).toBe(false);
  await page.reload();
  await page.getByRole("button").filter({ hasText: prompt }).click();
  await expect(details.getByRole("alert")).toContainText(
    "Configure the nebius connection first",
  );
  await page.screenshot({
    path: "../docs/evidence/browser-disconnected.png",
    fullPage: true,
  });
});
