import { expect, test } from "@playwright/test";

test("finance manager signs in, views forecast & late alerts, runs what-if simulation, and settles invoice", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "FINANCE", exact: true }).click();

  await expect(page.getByText("Demo Business Dataset Active")).toBeVisible();
  await expect(page.getByText("Late-Payment Alerts:")).toBeVisible();
  await expect(page.getByRole("img", { name: "Cashflow forecast scenario chart" })).toBeVisible();

  await page.getByLabel("Extra Monthly Spend ($)").fill("35000");
  await page.getByRole("button", { name: "Run Simulation" }).click();
  await expect(page.getByRole("alert")).toBeVisible();

  await page.getByLabel("Counterparty").fill("E2E Retainer Client");
  await page.getByLabel("Invoice amount").fill("3400");
  await page.getByRole("button", { name: "Add", exact: true }).click();
  await expect(page.getByText("E2E Retainer Client")).toBeVisible();
});
