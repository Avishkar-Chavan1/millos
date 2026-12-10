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
  await page.getByLabel("Report notes").fill("Synthetic demo only");
  await page.getByRole("button", { name: "Report breakdown" }).click();
  await expect(page.getByText("Synthetic leak")).toBeVisible();

  await page.goto("/workspace/handovers");
  await page.getByLabel("Shift name").fill("Synthetic A shift");
  await page.locator('input[name="shift_started_at"]').fill("2026-12-10T08:00");
  await page.locator('input[name="shift_ended_at"]').fill("2026-12-10T16:00");
  await page.getByLabel("Shift summary").fill("Synthetic shift summary");
  await page.getByLabel("Pending actions").fill("Check synthetic pump");
  await page.getByRole("button", { name: "Submit handover" }).click();
  await expect(page.getByText("Synthetic shift summary")).toBeVisible();

  await register("Synthetic Mill B", `synthetic-b-${suffix}@example.com`);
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
