import { expect, test } from "@playwright/test";
import { randomBytes } from "node:crypto";

const apiBase = process.env.E2E_API_BASE_URL || "http://127.0.0.1:8000";

test("employee signs in, creates and filters a ticket, updates it, and comments", async ({ page, request }) => {
  test.setTimeout(60_000);
  const email = `fs05-${Date.now()}@example.com`;
  const password = `E2e_${randomBytes(24).toString("base64url")}!Aa9`;
  const registration = await request.post(`${apiBase}/users`, {
    data: { name: "FS05 Synthetic Employee", email, password },
  });
  expect(registration.status()).toBe(201);

  await page.goto("/");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Every request, on time." })).toBeVisible();

  await page.getByLabel("Title").fill("FS05 synthetic headset request");
  await page.getByLabel("Description").fill("A fictional headset request created by the Playwright acceptance test.");
  await page.getByLabel("Priority", { exact: true }).first().selectOption("urgent");
  await page.getByRole("button", { name: "Create ticket" }).click();
  const ticket = page.getByRole("button", { name: "Open ticket FS05 synthetic headset request" });
  await expect(ticket).toBeVisible({ timeout: 20_000 });
  await expect(ticket).toContainText("Due");

  const priorityFilter = page.getByRole("group", { name: "Filter tickets" }).getByRole("combobox").nth(1);
  await priorityFilter.selectOption("low");
  await expect(page.getByText("No matching tickets")).toBeVisible();
  await priorityFilter.selectOption("urgent");
  await expect(ticket).toBeVisible();
  await ticket.click();

  await expect(page.getByRole("heading", { name: /Ticket #/ })).toBeVisible();
  await expect(page.getByText(/SLA due/)).toBeVisible();
  await page.getByLabel("Update status").selectOption("in_progress");
  await page.getByLabel("Add a comment").fill("Synthetic comment: replacement approved for the training exercise.");
  await page.getByRole("button", { name: "Add comment" }).click();
  await expect(page.getByText("Synthetic comment: replacement approved for the training exercise.")).toBeVisible();
  await expect(page.getByLabel("Update status")).toHaveValue("in_progress");
  await expect(page.getByRole("region", { name: "Ticket summary" })).toContainText("In progress");
});
