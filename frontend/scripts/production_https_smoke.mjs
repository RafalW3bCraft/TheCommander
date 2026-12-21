// Local PRODUCTION=true HTTPS smoke with a self-signed certificate.
// Verifies security headers, Secure/HttpOnly/SameSite cookies and browser persistence.
import assert from "node:assert/strict";
import { chromium } from "playwright";

const baseURL = process.env.BASE_URL ?? "https://127.0.0.1:8443";
const bootstrapToken = process.env.BOOTSTRAP_TOKEN;
const username = "prod-owner-" + crypto.randomUUID().slice(0, 8);
const password = "fictional-production-password";
if (!bootstrapToken) throw new Error("BOOTSTRAP_TOKEN is required");

const browser = await chromium.launch();
const context = await browser.newContext({
  ignoreHTTPSErrors: true,
  viewport: { width: 1440, height: 900 },
});
const page = await context.newPage();
const pageErrors = [];
page.on("pageerror", (error) => pageErrors.push(error.message));

async function sessionCookie() {
  const cookies = await context.cookies(baseURL);
  return cookies.find((cookie) => cookie.name === "commander_session");
}

try {
  const response = await page.goto(baseURL, { waitUntil: "networkidle" });
  assert(response, "navigation response");
  const headers = await response.allHeaders();
  assert.equal(headers["strict-transport-security"], "max-age=31536000");
  assert.match(headers["content-security-policy"] ?? "", /default-src 'self'/);
  assert.equal(headers["x-content-type-options"], "nosniff");
  assert.equal(headers["referrer-policy"], "no-referrer");
  assert.equal(headers["cache-control"], "no-store");

  await page.getByLabel("Username", { exact: true }).fill(username);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page
    .getByLabel("Bootstrap token", { exact: true })
    .fill(bootstrapToken);
  await page.getByRole("button", { name: "Create owner account" }).click();
  await page
    .getByRole("heading", { name: "Assistant", exact: true })
    .waitFor({ timeout: 15000 });

  const cookie = await sessionCookie();
  assert(cookie, "session cookie present");
  assert.equal(cookie.secure, true, "cookie must be Secure");
  assert.equal(cookie.httpOnly, true, "cookie must be HttpOnly");
  assert.equal(cookie.sameSite, "Strict", "cookie must be SameSite=Strict");

  const nav = page.getByRole("navigation", { name: "Primary" });
  await nav.getByRole("button", { name: "Memory", exact: true }).click();
  await page
    .getByLabel("Preference or fact")
    .fill("HTTPS production preference");
  await page
    .getByLabel("What should I remember?")
    .fill("Secure cookies persist over HTTPS.");
  await page.getByRole("button", { name: "Save memory", exact: true }).click();
  await page
    .getByRole("heading", { name: "HTTPS production preference" })
    .waitFor();

  await page.reload({ waitUntil: "networkidle" });
  await page.getByRole("heading", { name: "Assistant", exact: true }).waitFor();
  await nav.getByRole("button", { name: "Memory", exact: true }).click();
  await page.getByText("Secure cookies persist over HTTPS.").waitFor();

  await page.getByRole("button", { name: "Sign out" }).click();
  await page.getByRole("button", { name: "Sign in", exact: true }).waitFor();
  await page.getByLabel("Username", { exact: true }).fill(username);
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await page.getByRole("heading", { name: "Assistant", exact: true }).waitFor();
  const reloginCookie = await sessionCookie();
  assert.equal(reloginCookie?.secure, true);
  await nav.getByRole("button", { name: "Memory", exact: true }).click();
  await page.getByText("Secure cookies persist over HTTPS.").waitFor();

  assert.deepEqual(pageErrors, []);
  console.log(
    JSON.stringify(
      {
        status: "ok",
        baseURL,
        productionMode: true,
        headers: {
          hsts: headers["strict-transport-security"],
          csp: headers["content-security-policy"],
          nosniff: headers["x-content-type-options"],
          referrerPolicy: headers["referrer-policy"],
          cacheControl: headers["cache-control"],
        },
        cookie: {
          name: cookie.name,
          secure: cookie.secure,
          httpOnly: cookie.httpOnly,
          sameSite: cookie.sameSite,
        },
        persistence: "memory survived reload, sign-out and re-login over HTTPS",
        pageErrors,
      },
      null,
      2,
    ),
  );
} catch (error) {
  console.error(error);
  process.exitCode = 1;
} finally {
  await browser.close();
}
