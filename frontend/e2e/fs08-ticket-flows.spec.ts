import { expect, test, type Page, type APIRequestContext } from "@playwright/test";
import { randomBytes } from "node:crypto";

const apiBase = process.env.E2E_API_BASE_URL || "http://127.0.0.1:8000";

type Account = { email: string; password: string };

async function createAccount(request: APIRequestContext): Promise<Account> {
  const email = `fs08-${Date.now()}-${randomBytes(3).toString("hex")}@example.com`;
  const password = `E2e_${randomBytes(24).toString("base64url")}!Aa9`;
  const registration = await request.post(`${apiBase}/users`, {
    data: { name: "FS08 Synthetic Employee", email, password },
  });
  expect(registration.status(), await registration.text()).toBe(201);
  return { email, password };
}

async function signIn(page: Page, account: Account) {
  await page.goto("/");
  await page.getByLabel("Email").fill(account.email);
  await page.getByLabel("Password").fill(account.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Every request, on time." })).toBeVisible();
}

async function createTicket(page: Page, title: string) {
  await page.getByLabel("Title").fill(title);
  await page.getByLabel("Description").fill("Fictional FS08 end-to-end training ticket.");
  await page.getByRole("button", { name: "Create ticket" }).click();
  const card = page.getByRole("button", { name: `Open ticket ${title}` });
  await expect(card).toBeVisible({ timeout: 15_000 });
  return card;
}

test("E2E flow 1: employee creates, updates, and closes a ticket", async ({ page, request }) => {
  const account = await createAccount(request);
  await signIn(page, account);
  const title = `FS08 close flow ${Date.now()}`;
  await (await createTicket(page, title)).click();
  const status = page.getByLabel("Update status");
  await status.selectOption("in_progress");
  await expect(status).toHaveValue("in_progress");
  await status.selectOption("closed");
  await expect(status).toHaveValue("closed");
});

test("E2E flow 2: status filter finds the updated ticket and it can be closed", async ({ page, request }) => {
  const account = await createAccount(request);
  await signIn(page, account);
  const title = `FS08 filter flow ${Date.now()}`;
  await (await createTicket(page, title)).click();
  const status = page.getByLabel("Update status");
  await status.selectOption("in_progress");
  await expect(status).toHaveValue("in_progress");
  await page.getByRole("button", { name: "Close detail" }).click();
  const filters = page.getByRole("group", { name: "Filter tickets" });
  await filters.getByRole("combobox").nth(0).selectOption("in_progress");
  await expect(page.getByRole("button", { name: `Open ticket ${title}` })).toBeVisible();
  await page.getByRole("button", { name: `Open ticket ${title}` }).click();
  await page.getByLabel("Update status").selectOption("closed");
  await expect(page.getByLabel("Update status")).toHaveValue("closed");
});

test("E2E flow 3: employee comments on a ticket then closes it", async ({ page, request }) => {
  const account = await createAccount(request);
  await signIn(page, account);
  const title = `FS08 comment flow ${Date.now()}`;
  await (await createTicket(page, title)).click();
  const comment = `Synthetic follow-up ${Date.now()}`;
  await page.getByLabel("Add a comment").fill(comment);
  await page.getByRole("button", { name: "Add comment" }).click();
  await expect(page.getByText(comment)).toBeVisible();
  await page.getByLabel("Update status").selectOption("closed");
  await expect(page.getByLabel("Update status")).toHaveValue("closed");
});
