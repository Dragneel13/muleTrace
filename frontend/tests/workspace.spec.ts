import { signIn, cloud, setup, test, expect, start, stop, backend } from "./servers";
import { readFileSync } from "node:fs";
setup();
test("Analyst workflow, isolated SQLite and nine responsive workspaces", async ({
  page,
}) => {
  page.setDefaultTimeout(18000);
  const errors: string[] = [];
  page.on("pageerror", (e) => {
    console.log(e.message);
    errors.push(e.message);
  });
  page.on("response", (r) => {
    if (r.status() >= 400) console.log(r.status(), r.url());
  });
  page.on("dialog", (d) => d.accept());
  const click = async (name: string) =>
    page.getByRole("button", { name, exact: true }).first().click();
  const label = (s: string) => page.getByLabel(s, { exact: true }).first();
  const txt = (s: string) => page.getByText(s, { exact: false }).first();
  const shot = async (name: string) => {
    console.log("capture", name);
    for (const [width, height] of [
      [768, 1024],
      [1366, 768],
      [1440, 900],
    ]) {
      await page.setViewportSize({ width, height });
      await page.waitForTimeout(550);
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
      ).toBeLessThanOrEqual(width);
      await page.screenshot({
        fullPage: width === 1440,
        path: (cloud ? "../.cloud-state/screenshots/" : "../.cloud-state/offline/") + "" + width + "/" + name + ".png",
      });
    }
  };
  await page.goto("/");
  await signIn(page);
  await expect(label("Dataset")).toHaveValue("replay");
  await expect(page.locator(".origin")).toContainText("simulated INR");
  await expect(txt(cloud ? "67,384" : "95,04,852")).toBeVisible();
  await expect(page.locator("tbody tr").first()).toBeVisible();
  await page.waitForTimeout(600);
  await shot("overview");
  await page.setViewportSize({ width: 1024, height: 720 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(1024);
  await page.setViewportSize({ width: 1366, height: 768 });
  await click("Risk Alerts");
  await expect(page.locator("tbody").first()).toContainText("₹");
  await shot("india-alerts");
  await label("Dataset").selectOption("benchmark");
  await click("Next");
  await expect(txt("page 2")).toBeVisible();
  await click("Previous");
  await label("ascending").selectOption("true");
  await label("tier").selectOption("high");
  await label("Alert ID match").selectOption("account");
  await label("q").fill("1009483043");
  await expect(
    page.getByRole("cell", { name: "2146", exact: true }),
  ).toBeVisible();
  await label("Alert ID match").selectOption("transaction");
  await label("q").fill("2146");
  await expect(page.locator(".queue tbody tr")).toHaveCount(1);
  await expect(
    page.getByRole("cell", { name: "2146", exact: true }),
  ).toBeVisible();
  await page.getByRole("cell", { name: "2146", exact: true }).click();
  await expect(txt("increasing")).toBeVisible();
  await shot("alerts");
  await click("Sender 1009483043");
  await expect(txt("Investigation priority")).toBeVisible();
  await expect(page.locator("tbody tr").first()).toBeVisible();
  await expect(txt("Loading records")).toHaveCount(0);
  await shot("accounts");
  await click("Investigate account");
  await click("Explore");
  await expect(txt("Saved ·")).toBeVisible();
  const before = page.url();
  await click("Expand account");
  await expect.poll(() => page.url()).not.toBe(before);
  await page.locator(".graphcol tbody tr").first().click();
  await expect(txt("Transaction #")).toBeVisible();
  await expect(page.locator(".graphcol tr.chosen")).toHaveCount(1);
  await page.getByRole("button", { name: "Trace funds" }).click();
  await click("Run trace");
  await expect(txt("Allocation by hop")).toBeVisible();
  await label("Direction").selectOption("backward");
  await click("Run trace");
  await expect(txt("upstream")).toBeVisible();
  await label("Dataset").selectOption("case1");
  await label("Seed type").selectOption("transaction");
  await label("Seed ID").fill("-1100");
  await label("Direction").selectOption("forward");
  await label("Principal").fill("13000");
  await click("Run trace");
  await expect(txt("12,000.00")).toBeVisible();
  await expect(page.locator(".flowValue").first()).toContainText("₹");
  await shot("trails");
  await click("Save to case");
  await label("New case title").fill("Transfer review");
  await label("Evidence reason").fill("Allocation check");
  await click("Confirm save");
  await expect(txt("Evidence saved")).toBeVisible();
  await click("Network Explorer");
  await label("Hops").selectOption("5");
  await click("Explore");
  await expect(txt("Candidate for review")).toBeVisible();
  await shot("network");
  const graph = page.locator(".canvas");
  const pos = await graph.evaluate((el) => {
    const cy = (el as any)._cyreg.cy;
    return cy
      .edges()
      .filter((e) => e.id() === "t-1100")[0]
      .renderedMidpoint();
  });
  await graph.hover({ position: pos });
  await expect(page.getByRole("tooltip")).toContainText("-1100");
  await graph.click({ position: pos });
  await expect(txt("Transaction #-1100")).toBeVisible();
  await expect(page.locator(".graphcol tr.chosen")).toHaveCount(1);
  await page.getByRole("button", { name: "Save to case" }).first().click();
  await label("Evidence reason").fill("Network context");
  await click("Confirm save");
  await expect(txt("Attached evidence")).toBeVisible();
  await expect(txt("investigation ·")).toBeVisible();
  await label("Add note reason").fill("Reviewed allocation");
  await click("Add note");
  await expect(txt("Reviewed allocation")).toBeVisible();
  await label("outcome").selectOption("Needs Investigation");
  await label("Record decision reason").fill("Review graph");
  await click("Record decision");
  await expect(txt("Needs Investigation · Review graph")).toBeVisible();
  await stop(backend);
  await start();
  await page.reload();
  await expect(txt("Reviewed allocation")).toBeVisible();
  await expect(txt("Needs Investigation · Review graph")).toBeVisible();
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    page.getByText("Export evidence package", { exact: false }).click(),
  ]);
  const saved = JSON.parse(readFileSync(await download.path(), "utf8"));
  expect(saved.evidence).toHaveLength(2);
  expect(saved.notes[0].body.reason).toBe("Reviewed allocation");
  expect(saved.decisions[0].body.outcome).toBe("Needs Investigation");
  await shot("cases");
  await click("Demo Replay");
  await click("Start simulation");
  await expect(txt("1/8 observed")).toBeVisible();
  await expect(page.locator(".graphcol tbody tr")).toHaveCount(1);
  await label("Playback speed").selectOption("30");
  await click("play");
  await expect(txt("Playing")).toBeVisible();
  await click("pause");
  await expect(txt("Paused")).toBeVisible();
  await click("reset");
  await expect(txt("1/8 observed")).toBeVisible();
  await click("step");
  await expect(txt("2/8 observed")).toBeVisible();
  await label("Seek").press("End");
  await expect(txt("8/8 observed")).toBeVisible();
  await expect(page.locator(".discovery")).toBeVisible();
  await shot("demo");
  for (const i of [0, 2, 3, 4]) {
    await label("Scenario").selectOption(String(i));
    await click("Start simulation");
    await expect(label("Seek")).toBeVisible();
    await label("Seek").press("End");
    await expect(page.locator(".finding")).toContainText(
      {
        0: "6 accounts · 5 events",
        2: "3 accounts · 5 events",
        3: "3 accounts · 2 events",
        4: "121 accounts · 120 events",
      }[i]!,
    );
    if (i === 2) await expect(txt("Circular transfer")).toBeVisible();
    if (i === 4) await shot("payroll");
    await expect(
      txt(i >= 3 ? "Below candidate rule" : "Candidate for review"),
    ).toBeVisible();
  }
  await click("Model Evaluation");
  await expect(txt("Adding context")).toBeVisible();
  await expect(page.locator(".chart svg").first()).toBeVisible();
  await shot("evaluation");
  await click("Data Management");
  await expect(txt("9,504,852").or(txt(cloud ? "67,384" : "95,04,852")).first()).toBeVisible();
  await shot("data");
  await page.locator(".catalog summary").first().click();
  await expect(page.locator(".catalog[open]")).toHaveCount(1);
  await label("Dataset").selectOption("replay");
  await click("Risk Alerts");
  await expect(page.locator(".origin")).toContainText(
    "localized benchmark replay",
  );
  await expect(page.locator("tbody").first()).toContainText("₹");
  await label("q").fill("NONEXISTENT");
  await expect(txt("No matching records")).toBeVisible();
  await label("Search type").selectOption("Transaction");
  await label("Search by ID").fill("0");
  await label("Search by ID").press("Enter");
  await expect(txt("Transaction not found")).toBeVisible();
  if (cloud) {
    await page.getByRole("button", {name:"Sign out"}).click();
    await expect(page.getByLabel("Demo access code")).toBeVisible();
    await page.reload();
    await expect(page.getByLabel("Demo access code")).toBeVisible();
  }
  expect(errors).toEqual([]);
});
