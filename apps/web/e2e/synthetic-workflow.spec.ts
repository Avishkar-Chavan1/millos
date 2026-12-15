import { expect, test } from "@playwright/test";

test("synthetic mobile workflow keeps two mills separate", async ({ page }) => {
  const suffix = Date.now().toString(36);
  const password = "Synthetic-Demo-Password-32!";
  const register = async (mill: string, email: string) => {
    await page.goto("/register");
    await page.waitForFunction(() => {
      const form = document.querySelector("form.auth-form");
      return form && Object.keys(form).some((key) => key.startsWith("__reactProps$"));
    });
    await page.getByLabel("Your name").fill("Synthetic Tester");
    await page.getByLabel("Mill or organization").fill(mill);
    await page.getByLabel("Work email").fill(email);
    await page.getByLabel("Password").fill(password);
    await page.getByRole("button", { name: "Create workspace" }).click();
    await expect(page).toHaveURL(/\/workspace$/, { timeout: 30_000 });
  };

  await register("Synthetic Mill A", `synthetic-a-${suffix}@example.com`);
  await page.goto("/workspace/equipment");
  await page.getByLabel("Equipment tag").fill(`SYN-${suffix}`);
  await page.getByLabel("Equipment name").fill("Synthetic pump");
  await page.getByLabel("Category").fill("Synthetic pump category");
  await page.getByRole("button", { name: "Register equipment" }).click();
  await expect(page.getByText(`SYN-${suffix}`)).toBeVisible();

  await page.goto("/workspace/production");
  await page.getByLabel("Metric name").fill("synthetic_output");
  await page.getByLabel("Value").fill("12.5");
  await page.getByLabel("Unit", { exact: true }).fill("tonne");
  await page.getByLabel("Shift label").fill("Synthetic A shift");
  await page.locator('input[name="event_at"]').fill("2026-12-10T10:00");
  await page.getByRole("button", { name: "Save production record" }).click();
  await expect(page.getByText("synthetic_output")).toBeVisible({ timeout: 30_000 });

  await page.goto("/workspace/breakdowns");
  await page.getByLabel("Equipment", { exact: true }).selectOption({ index: 1 });
  await page.getByLabel("Breakdown category").fill("Synthetic leak");
  await page.locator('input[name="started_at"]').fill("2026-12-10T09:10");
  await page.getByLabel("Report notes").fill("Synthetic demo only");
  await page.getByRole("button", { name: "Report breakdown" }).click();
  await expect(page.getByText("Synthetic leak")).toBeVisible();

  await page.goto("/workspace/handovers");
  await page.getByLabel("Shift name").fill("Synthetic A shift");
  await page.locator('input[name="shift_started_at"]').fill("2026-12-10T08:00");
  await page.locator('input[name="shift_ended_at"]').fill("2026-12-10T16:00");
  await page.getByLabel("Shift summary").fill("Synthetic shift summary");
  await page.getByLabel("Pending actions").fill("Check synthetic pump");
  await page.getByLabel("Related breakdown (optional)").selectOption({ label: "Synthetic leak · open" });
  await page.getByRole("button", { name: "Submit handover" }).click();
  await expect(page.getByText("Synthetic shift summary")).toBeVisible();

  await page.goto("/workspace/daily?day=2026-12-10");
  await expect(page.getByRole("button", { name: /Juice extraction.*Not reported/ })).toBeVisible();
  await page.getByLabel("Cane crushed (t)").fill("1234");
  await page.getByRole("button", { name: "Save reading" }).click();
  await expect(page.getByRole("status")).toHaveText("Reading saved.");
  await page.reload();
  await expect(page.getByRole("button", { name: /Juice extraction.*1,234 t/ })).toBeVisible();
  await page.getByRole("button", { name: /Juice clarification/ }).click();
  await page.getByLabel("Clear juice pH (pH)").fill("7");
  await page.getByLabel(/Reading time/).selectOption("2026-12-10T03:40:00.000Z");
  await page.getByRole("button", { name: "Save reading" }).click();
  await expect(page.getByRole("status")).toHaveText("Reading saved.");
  await page.getByRole("button", { name: /Centrifugation/ }).click();
  await expect(page.getByRole("heading", { name: "Centrifuge cycles" })).toBeVisible();
  await page.getByText("Synthetic leak · Not reported").click();
  await expect(page.locator("details[open]")).toContainText("Check synthetic pump");
  await expect(page.locator("details[open]")).toContainText("Synthetic pump");
  await page.goto("/workspace/operations");
  await expect(page.getByText("No shift reports for this date. Create a handover to start.")).toBeVisible();
  await page.getByLabel("Shift start date").fill("2026-12-10");
  await expect(page.getByLabel("Shift production in tonnes")).toContainText("1,234 t");
  await page.goto("/workspace/daily?day=2026-12-10");
  await page.getByText("Synthetic leak · Not reported").click();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.screenshot({ path: "test-results/daily-mobile.png", fullPage: true });
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.screenshot({ path: "test-results/daily-desktop.png", fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole("link", { name: "Open breakdown" }).click();
  await expect(page).toHaveURL(/\/workspace\/breakdowns\?record=/);
  await expect(page.getByRole("row").filter({ hasText: "Synthetic leak" })).toBeVisible();

  await register("Synthetic Mill B", `synthetic-b-${suffix}@example.com`);
  await page.goto("/workspace/daily?day=2026-12-10");
  await expect(page.getByText(/No saved shifts start/)).toBeVisible();
  await page.goto("/workspace/production");
  await expect(page.getByText("No production records have been entered.")).toBeVisible();
  await page.goto("/workspace/equipment");
  await expect(page.getByText("No equipment has been registered for this mill.")).toBeVisible();
});

test("manager can archive equipment and void production with reasons", async ({ page }) => {
  const suffix = Date.now().toString(36);
  await page.goto("/register");
  await page.waitForFunction(() => {
    const form = document.querySelector("form.auth-form");
    return form && Object.keys(form).some((key) => key.startsWith("__reactProps$"));
  });
  await page.getByLabel("Your name").fill("Synthetic Manager");
  await page.getByLabel("Mill or organization").fill("Synthetic Archive Mill");
  await page.getByLabel("Work email").fill(`synthetic-archive-${suffix}@example.com`);
  await page.getByLabel("Password").fill("Synthetic-Demo-Password-32!");
  await page.getByRole("button", { name: "Create workspace" }).click();
  await expect(page).toHaveURL(/\/workspace$/, { timeout: 30_000 });

  await page.goto("/workspace/equipment");
  await page.getByLabel("Equipment tag").fill(`SYN-ARCH-${suffix}`);
  await page.getByLabel("Equipment name").fill("Synthetic retired asset");
  await page.getByLabel("Category").fill("pump");
  await page.getByRole("button", { name: "Register equipment" }).click();
  await expect(page.getByText(`SYN-ARCH-${suffix}`)).toBeVisible();
  await page.getByRole("button", { name: "Archive", exact: true }).click();
  await page.getByLabel("Archive reason").fill("Synthetic asset retired");
  await page.getByRole("button", { name: "Confirm archive" }).click();
  await expect(page.getByText("Synthetic asset retired")).toBeVisible();

  await page.goto("/workspace/production");
  await page.getByLabel("Metric name").fill("synthetic_void_metric");
  await page.getByLabel("Value").fill("1");
  await page.getByLabel("Unit", { exact: true }).fill("tonne");
  await page.getByLabel("Shift label").fill("Synthetic A shift");
  await page.locator('input[name="event_at"]').fill("2026-12-10T10:00");
  await page.getByRole("button", { name: "Save production record" }).click();
  await expect(page.getByText("synthetic_void_metric")).toBeVisible();
  await page.getByRole("button", { name: "Void", exact: true }).click();
  await page.getByLabel("Void reason").fill("Synthetic measurement invalid");
  await page.getByRole("button", { name: "Confirm void" }).click();
  await expect(page.getByText("Voided: Synthetic measurement invalid")).toBeVisible();
});
