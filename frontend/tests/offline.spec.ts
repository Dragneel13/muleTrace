import { test, expect } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { resolve } from "node:path";

test("Offline production bundle and default replay", async ({ page }) => {
  const cwd = resolve("..");
  const env = {
    ...process.env,
    MULE_LOCAL_PORT: "18589",
    MULE_NO_BROWSER: "1",
    GEMINI_API_KEY: "",
    MULE_DB: "data/offline-" + Date.now() + ".sqlite",
  };
  const launch = (action: string) =>
    execFileSync(
      resolve(cwd, ".venv/Scripts/python.exe"),
      ["-m", "backend.launcher", action],
      { cwd, env, windowsHide: true, timeout: 75000 },
    );
  const origin = "http://127.0.0.1:18589";
  const external: string[] = [];
  await page.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (url.origin === origin) return route.continue();
    external.push(url.origin);
    return route.abort();
  });
  launch("start");
  try {
    await page.goto(origin);
    await expect(page.getByLabel("Dataset")).toHaveValue("replay");
    await expect(page.getByText("95,04,852", { exact: true })).toBeVisible();
    await page.goto(origin + "/#/alerts?dataset=replay&tx=2146");
    await page.getByRole("button", { name: "Copilot", exact: true }).click();
    await page
      .getByLabel("Analyst question")
      .fill("Which factors drove the score up?");
    await page.getByRole("button", { name: "Ask", exact: true }).click();
    await expect(page.locator(".copilot")).toContainText("98.6439");
    await expect(page.locator(".copilot")).toContainText("local ·");
    expect(external).toEqual([]);
    await page.screenshot({
      path: "../.cloud-state/offline/copilot/offline.png",
    });
  } finally {
    launch("stop");
  }
});
