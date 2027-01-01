import { test, expect, setup, signIn } from "./servers";
import { mkdirSync } from "node:fs";
import { join } from "node:path";

setup();
test("guided activity and impact use the existing workspaces", async ({ page }) => {
  const errors: string[] = [];
  const capture = async (name: string) => {
    const dir = process.env.MULE_SCREENSHOT_DIR;
    if (!dir) return;
    mkdirSync(dir, { recursive: true });
    if (name === "overview") {
      await expect(page.locator(".recharts-wrapper").first()).toBeVisible();
      await expect(page.getByText("Loading records…", { exact: true })).toHaveCount(0);
    }
    if (name === "activity-comparison") {
      await page.getByTestId("comparison").scrollIntoViewIfNeeded();
    }
    if (name === "impact-simulator") {
      await page.getByTestId("impact").scrollIntoViewIfNeeded();
    }
    await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
    await page.screenshot({ path: join(dir, name + ".png"), fullPage: false });
  };
  page.on("pageerror", e => errors.push(e.message));
  await page.goto("/");
  await signIn(page);
  await expect(page.getByRole("button", { name: "Is This Suspicious or Legitimate?" })).toBeEnabled();
  await capture("overview");
  await page.getByRole("button", { name: "Is This Suspicious or Legitimate?" }).click();
  await expect(page.getByRole("heading", { name: /Observe activity/ })).toBeVisible();
  await expect(page.getByLabel("Activity reference")).toHaveValue("payroll");
  await page.getByRole("button", { name: "Next step" }).click();
  await expect(page.getByTestId("comparison")).toBeVisible();
  await capture("activity-comparison");
  await page.getByRole("button", { name: "Next step" }).click();
  await page.getByText("Evidence and uncertainty", { exact: true }).click();
  await page.getByRole("button", { name: "Next step" }).click();
  await page.getByRole("button", { name: "Return to Dashboard" }).click();
  await page.getByRole("button", { name: "Can Your Investigation Team Handle the Workload?" }).click();
  await expect(page.getByTestId("impact")).toBeVisible();
  await capture("impact-simulator");
  await page.getByRole("button", { name: "Next step" }).click();
  await page.getByRole("button", { name: "Next step" }).click();
  await page.getByLabel("Analysts", { exact: true }).fill("1");
  await expect(page.getByTestId("impact")).toContainText("48");
  await page.getByRole("button", { name: "Reset assumptions" }).click();
  expect(errors).toEqual([]);
});
