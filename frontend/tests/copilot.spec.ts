import { signIn, cloud, setup, test, expect, start, stop, backend } from "./servers";
setup();
test("Scoped local copilot and analyst approval", async ({ page }) => {
  page.setDefaultTimeout(15000);
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("dialog", (d) => d.accept());
  const side = page.locator(".copilot");
  const click = (name: string) =>
    page.getByRole("button", { name, exact: true }).first().click();
  const shot = async (name: string) => {
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(350);
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(page.viewportSize()!.width);
    await page.screenshot({
      path: (cloud ? "../.cloud-state/screenshots/" : "../.cloud-state/offline/") + "copilot/" + name + ".png",
    });
  };
  await page.goto("/#/alerts?dataset=benchmark&tx=2146");
  await signIn(page);
  await click("Copilot");
  await click("Why was this transaction flagged?");
  await expect(side).toContainText("98.6439");
  await expect(side).toContainText("pair events");
  await expect(side).toContainText("local ·");
  await expect(side.locator(".citation")).toHaveCount(1);
  await expect(side).toContainText("Downward model shifts");
  await shot("transaction");
  await stop(backend);
  await start();
  const reopened = page.waitForResponse((r) =>
    r.url().includes("/copilot/evidence/"),
  );
  await side.locator(".citation button").first().click();
  await expect(side.getByRole("status")).toBeEmpty();
  expect((await reopened).status()).toBe(200);
  await click("Open network");
  await click("Explore");
  await expect(page.locator(".canvas")).toBeVisible();
  await click("Which patterns were detected?");
  await expect(side).toContainText("Bounded graph");
  await page.getByLabel("Dataset").selectOption("case1");
  await expect(page.locator("article")).toHaveCount(1);
  await expect(side).not.toContainText("98.6439");
  await page.getByLabel("Seed type").selectOption("transaction");
  await page.getByLabel("Seed ID", { exact: true }).fill("-1100");
  await page.getByLabel("Hops").selectOption("5");
  await click("Explore");
  await expect(page.locator(".canvas")).toBeVisible();
  await click("Which patterns were detected?");
  await expect(side).toContainText("split");
  await shot("network");
  await side
    .locator(".citation button")
    .filter({ hasText: "pattern" })
    .first()
    .click();
  await expect(page).toHaveURL(/focus=p/);
  await click("Money Trails");
  await expect(page.locator("article")).toHaveCount(1);
  await page.getByLabel("Principal").fill("13000");
  await click("Run trace");
  await expect(
    page.getByText("Allocation by hop", { exact: false }),
  ).toBeVisible();
  await click("What amount remains unresolved?");
  await expect(side).toContainText("unresolved 1,000");
  await expect(side).toContainText("12,000");
  await shot("trail");
  await click("Save to case");
  await page.getByLabel("New case title").fill("Copilot verification");
  await page.getByLabel("Evidence reason").fill("Trace review");
  await click("Confirm save");
  await expect(page.getByText("Attached evidence")).toBeVisible();
  await click("Draft a case report");
  await expect(side.locator("pre")).toContainText("DRAFT FOR HUMAN REVIEW");
  await expect(page.locator("article")).toHaveCount(1);
  await expect(page.locator("article")).not.toContainText(
    "DRAFT FOR HUMAN REVIEW",
  );
  await shot("draft");
  await click("Approve and save");
  await expect(side).toContainText("Approved draft saved");
  await stop(backend);
  await start();
  await page.reload();
  await expect(page.locator("article")).toContainText("DRAFT FOR HUMAN REVIEW");
  await click("Copilot");
  await click("Demo Replay");
  for (const i of [3, 4]) {
    await page.getByLabel("Scenario", { exact: true }).selectOption(String(i));
    await click("Start simulation");
    await page.getByLabel("Seek").press("End");
    await expect(
      page.getByText(i === 4 ? "120/120 observed" : "2/2 observed", {
        exact: false,
      }),
    ).toBeVisible();
    await click("Why was escalation withheld?");
    await expect(side).toContainText(i === 4 ? "Fan-out" : "device sharing");
    await expect(side).toContainText("0 groups");
    if (i === 4) {
      await expect(page.locator(".finding")).toContainText(
        "0 candidate groups · 121 accounts · 120 events",
      );
      await page.setViewportSize({ width: 768, height: 1024 });
      await expect(side).toBeVisible();
      await shot("compact");
      await page.setViewportSize({ width: 1366, height: 768 });
    }
    await shot(i === 3 ? "device" : "payroll");
  }
  expect(errors).toEqual([]);
});
