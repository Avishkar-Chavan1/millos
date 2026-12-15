import { expect, test } from "@playwright/test";

test("public batch replay preserves provenance, survives reload and isolates test faults", async ({ page }) => {
  await page.goto("/register");
  await page.getByLabel("Your name").fill("Replay Tester");
  await page.getByLabel("Mill or organization").fill("Historical Replay Test Mill");
  await page.getByLabel("Work email").fill(`replay-${Date.now()}@example.com`);
  await page.getByLabel("Password").fill("Synthetic-Demo-Password-32!");
  await page.getByRole("button", { name: "Create workspace" }).click();
  await expect(page).toHaveURL(/\/workspace$/);
  await page.goto("/workspace/replay");
  await expect(page.getByRole("heading", { name: "Historical replay", exact: true })).toBeVisible();
  await expect(page.getByText("HISTORICAL REPLAY — NOT LIVE PLANT DATA", { exact: true })).toBeVisible();
  await expect(page.getByText(/30 dated batch records/)).toBeVisible();
  await page.getByText("Source, licence and import rules", { exact: true }).click();
  await expect(page.getByRole("link", { name: "CC BY 4.0", exact: true })).toHaveAttribute("href", "https://creativecommons.org/licenses/by/4.0/");
  await page.getByText("Source, licence and import rules", { exact: true }).click();
  await page.getByLabel("Missing-delivery test").selectOption("5");
  await page.getByLabel("Dry matter lower test limit (%)", { exact: true }).fill("1");
  await page.getByLabel("Dry matter upper test limit (%)", { exact: true }).fill("2");
  await page.getByRole("button", { name: "Create replay", exact: true }).click();
  await expect(page.getByTestId("replay-progress")).toContainText("0 / 30");
  for (let n = 1; n <= 11; n++) {
    await page.getByRole("button", { name: "Next batch", exact: true }).click();
    await expect(page.getByTestId("replay-progress")).toContainText(`${n} / 30`);
  }
  await expect(page.getByRole("alert").filter({ hasText: "Test threshold alert" })).toBeVisible();
  await expect(page.getByTestId("replay-progress")).toContainText("2 test drops");
  await page.reload();
  await expect(page.getByTestId("replay-progress")).toContainText("11 / 30");
  await page.getByRole("button", { name: "Simulate outage", exact: true }).click();
  await expect(page.getByRole("button", { name: "Next batch", exact: true })).toBeDisabled();
  await expect(page.getByText(/Delivery is suspended locally/)).toBeVisible();
  await page.getByRole("button", { name: "Restore delivery", exact: true }).click();
  // An actual transport failure pauses playback without losing the saved position.
  await page.route("**/api/millos/replay/sessions/*/advance", route => route.abort());
  await page.getByRole("button", { name: "Next batch", exact: true }).click();
  await expect(page.getByRole("button", { name: "Retry connection", exact: true })).toBeVisible();
  await expect(page.getByTestId("replay-progress")).toContainText("11 / 30");
  await page.unroute("**/api/millos/replay/sessions/*/advance");
  await page.getByRole("button", { name: "Retry connection", exact: true }).click();
  await page.getByLabel("Playback interval").selectOption("1000");
  await page.getByRole("button", { name: "Play", exact: true }).click();
  await expect(page.getByTestId("replay-progress")).toContainText("12 / 30");
  await page.getByRole("button", { name: "Pause", exact: true }).click();
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.screenshot({ path: "test-results/replay-desktop.png", fullPage: true, animations: "disabled" });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({ path: "test-results/replay-mobile.png", fullPage: true, animations: "disabled" });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export replay", exact: true }).click();
  expect((await download).suggestedFilename()).toBe("millos-historical-batch-replay.json");
  await page.goto("/workspace");
  await expect(page.getByText("Your process workspace is ready").filter({ visible: true })).toBeVisible();
});
