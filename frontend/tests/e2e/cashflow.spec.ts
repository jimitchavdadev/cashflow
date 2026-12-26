import { expect, test } from "@playwright/test";

test("invalid login shows error alert via Enter submit", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Email").fill("finance@cashflow.demo");
  await page.getByLabel("Password").fill("WrongPass!");
  await page.getByLabel("Password").press("Enter");
  await expect(page.getByRole("alert")).toContainText("Invalid credentials");
});

test("full cashflow E2E: RBAC, what-if scenarios, transactions, invoice settle & reload persistence", async ({
  page,
}) => {
  const consoleErrors: string[] = [];
  const pageErrors: string[] = [];
  page.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });
  page.on("pageerror", (err) => pageErrors.push(err.message));

  await page.goto("/");

  // 1. VIEWER RBAC check
  await page.getByRole("button", { name: "VIEWER", exact: true }).click();
  await expect(page.getByText("viewer@cashflow.demo (VIEWER)")).toBeVisible();
  await expect(page.getByLabel("Counterparty")).toHaveCount(0);
  await expect(page.getByLabel("Scenario name")).toHaveCount(0);
  await page.getByRole("button", { name: "Run Simulation" }).click();
  await expect(page.getByRole("button", { name: "Run Simulation" })).toBeEnabled();
  await page.getByRole("button", { name: "Sign Out" }).click();

  // 2. FINANCE login, chart, alerts, accounts, what-if scenario save & delete
  await page.getByRole("button", { name: "FINANCE", exact: true }).click();
  await expect(page.getByText("Demo Business Dataset Active")).toBeVisible();
  await expect(page.getByText("Operating Checking").first()).toBeVisible();
  await expect(page.getByText("Late-Payment Alerts:")).toBeVisible();
  await expect(page.getByRole("img", { name: "Cashflow forecast scenario chart" })).toBeVisible();

  await page.getByLabel("Extra Monthly Spend ($)").fill("35000");
  await page.getByLabel("Scenario name").fill("E2E Stress Case");
  await page.getByRole("button", { name: "Run Simulation" }).click();
  await expect(page.getByText("Cash Shortfall Warning:")).toBeVisible();
  await expect(page.getByRole("button", { name: "E2E Stress Case" })).toBeVisible();
  await page.getByRole("button", { name: "Delete scenario" }).first().click();

  // 3. Record transaction
  await page.getByLabel("Transaction description").fill("E2E Stripe Batch");
  await page.getByLabel("Transaction amount").fill("1000");
  await page.getByRole("button", { name: "Record", exact: true }).click();
  await expect(page.getByText("E2E Stripe Batch")).toBeVisible();

  // 4. Create & Settle invoice + verify persistence across reload
  await page.getByLabel("Invoice direction").selectOption("RECEIVABLE");
  await page.getByLabel("Counterparty").fill("E2E Retainer Client");
  await page.getByLabel("Invoice amount").fill("3400");
  await page.getByRole("button", { name: "Add", exact: true }).click();
  const row = page.locator(".divide-y > div").filter({ hasText: "E2E Retainer Client" }).filter({ hasText: "Settle" }).first();
  await expect(row).toBeVisible();
  await row.getByRole("button", { name: "Settle" }).click();
  await expect(page.getByText("Settled: E2E Retainer Client")).toBeVisible();

  await page.reload();
  await expect(page.getByText("Settled: E2E Retainer Client")).toBeVisible();
  await expect(page.getByText("$66,900")).toBeVisible();

  // 5. Responsive viewports check
  for (const vp of [
    { width: 1280, height: 800 },
    { width: 768, height: 1024 },
    { width: 375, height: 812 },
  ]) {
    await page.setViewportSize(vp);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    expect(overflow).toBe(false);
  }

  await page.getByRole("button", { name: "Sign Out" }).click();
  await expect(page.getByRole("button", { name: "Sign In" })).toBeVisible();
  expect(consoleErrors).toEqual([]);
  expect(pageErrors).toEqual([]);
});
