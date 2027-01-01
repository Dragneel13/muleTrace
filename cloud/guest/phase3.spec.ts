import { test, expect, setup, signIn } from "./servers";
import { readFileSync } from "node:fs";
setup();
for (const width of [1366, 390, 1440, 1280, 1024, 768])
  test("Judge " + width, async ({ page }) => {
    test.setTimeout(150000);
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("console", (m) => {
      if (m.type() === "error") errors.push(m.location().url + " " + m.text());
    });
    await page.setViewportSize({ width, height: width === 390 ? 844 : 768 });
    await page.emulateMedia({ reducedMotion: "reduce" });
    const btn = (name: string) =>
      page.getByRole("button", { name, exact: true }).first();
    const click = (name: string) => btn(name).click({ timeout: 9000 });
    const shot = async (name: string) => {
      await page.waitForTimeout(350);
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth - innerWidth,
        ),
        name,
      ).toBeLessThanOrEqual(1);
      await page.screenshot({
        path: "../after/" + width + "/" + name + ".png",
        fullPage: true,
      });
    };
    await page.goto("/");
    await signIn(page);
    const start = btn("Start Guided Investigation");
    await expect(start).toBeEnabled();
    await expect(start).toBeInViewport();
    await shot("entry");
    if (width === 1366) {
      await expect(
        page.getByText("Review priority", { exact: true }).first(),
      ).toBeInViewport();
      await page.getByText("View activity table").first().click();
      const sort = page.getByRole("button", { name: /Period start/ }).first();
      await sort.press("Enter");
      await expect(sort.locator("..")).toHaveAttribute(
        "aria-sort",
        "ascending",
      );
      await page.getByText("View activity table").first().click();
    }
    if (width === 1366 || width === 390) {
      const t = Date.now();
      await start.focus();
      await page.keyboard.press("Enter");
      await click("Reveal subsequent transfers");
      await click("Inspect detected network");
      await expect(page.locator(".canvas").first()).toBeVisible();
      await shot("network");
      console.log(width, "network ms", Date.now() - t);
      await click("Trace original payment");
      await expect(page.getByText(/Allocation by hop/)).toBeVisible();
      await shot("trace");
      await click("Explain with Copilot");
      await page
        .getByText("What amount remains unresolved?", { exact: true })
        .first()
        .click({ timeout: 7000 });
      await expect(page.locator(".citation").first()).toBeVisible();
      await shot("answer");
      console.log(width, "answer ms", Date.now() - t);
      await click("Close copilot");
      await click("Save to case");
      await expect(page.getByRole("dialog")).toBeInViewport();
      await click("Confirm save");
      await expect(page.getByText(/Step 5 of 5/)).toBeVisible();
      const [file] = await Promise.all([
        page.waitForEvent("download"),
        page
          .getByRole("link", { name: /Export evidence package/ })
          .first()
          .click(),
      ]);
      expect(JSON.parse(readFileSync(await file.path(), "utf8"))).toBeTruthy();
      console.log(width, "export ms", Date.now() - t);
      await shot("export");
      const note = page.getByPlaceholder("Analyst note");
      await note.fill("Verify allocation before escalation");
      await page
        .getByRole("button", { name: /^trace · / })
        .first()
        .click();
      await expect(page.getByText(/Allocation by hop/)).toBeVisible();
      await page.goBack();
      await expect(note).toHaveValue("Verify allocation before escalation");
      await click("Exit guide");
    } else {
      await page.goto("/#/network?dataset=case1&tx=-1100&seed=transaction");
      await click("Explore");
      await expect(page.locator(".canvas").first()).toBeVisible();
      await shot("network");
    }
    await page.goto(
      "/#/alerts?dataset=benchmark&match=transaction&q=2146&tx=2146",
    );
    await expect(
      page.getByRole("cell", { name: "2146", exact: true }).first(),
    ).toBeVisible();
    await shot("alerts");
    if (width <= 950) await click("Menu");
    await click("Model Evaluation");
    await page
      .getByText("Investigation impact simulator", { exact: true })
      .click();
    await page.getByLabel("Analysts", { exact: true }).fill("0");
    await expect(page.getByLabel("CTGI capacity")).toHaveAttribute(
      "value",
      "0",
    );
    await shot("impact");
    expect(errors).toEqual([]);
  });

test("Keyboard, 200% reflow, replay reset and modal focus", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1366, height: 768 });
  await page.goto("/");
  await signIn(page);
  const b = (name: string) =>
    page.getByRole("button", { name, exact: true }).first();
  const start = b("Start Guided Investigation");
  await expect(start).toBeEnabled();
  await page.evaluate(() => (document.documentElement.style.zoom = "2"));
  await expect(start).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth - innerWidth,
    ),
  ).toBeLessThanOrEqual(1);
  await page.screenshot({ path: "../after/zoom.png", fullPage: true });
  await page.evaluate(() => (document.documentElement.style.zoom = "1"));
  for (
    let i = 0;
    i < 40 && !(await start.evaluate((el) => el === document.activeElement));
    i++
  )
    await page.keyboard.press("Tab");
  await expect(start).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(b("Reveal subsequent transfers")).toBeVisible();
  const old = page.url();
  page.once("dialog", (d) => d.accept());
  await b("Restart").press("Enter");
  await expect(page).not.toHaveURL(old);
  await b("Back").press("Enter");
  await expect(start).toBeVisible();
  await page.goto(
    "/#/alerts?dataset=benchmark&match=transaction&q=2146&tx=2146",
  );
  const save = b("Save to case");
  await save.press("Enter");
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(save).toBeFocused();
});
test("Slow records, recoverable faults and empty states", async ({ page }) => {
  for (const [route, path] of [
    ["overview", "dashboard"],
    ["alerts", "alerts"],
    ["accounts", "accounts"],
    ["cases", "cases"],
  ]) {
    let release!: () => void;
    const gate = new Promise<void>((resolve) => (release = resolve));
    await page.route(
      "**/api/v1/" + path + "?**",
      async (r) => {
        await gate;
        await r.fulfill({
          status: 503,
          json: { detail: "Temporarily unavailable" },
        });
      },
      { times: 1 },
    );
    await page.goto("/#/" + route + "?dataset=replay");
    await signIn(page);
    try {
      await expect(page.getByText(/Loading records/).first()).toBeVisible({
        timeout: 6000,
      });
    } finally {
      release();
    }
    const retry = page
      .getByRole("button", { name: "Retry", exact: true })
      .first();
    await expect(retry).toBeVisible({ timeout: 7000 });
    const response = page.waitForResponse(
      (r) => r.url().includes("/api/v1/" + path + "?") && r.ok(),
      { timeout: 8000 },
    );
    await retry.click();
    await response;
    await expect(retry).toHaveCount(0);
    console.log(route, "retry recovered");
    await page.goto("about:blank");
  }
  await page.goto("/#/alerts?dataset=benchmark&match=transaction&q=999999999");
  await expect(page.getByText("No matching records").first()).toBeVisible();
});

test("Isolated long records and missing amounts, then live staffing reset", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.route("**/api/v1/alerts?**", async (route) => {
    const response = await route.fetch(),
      body = await response.json();
    body.items = body.items.slice(0, 2).map((e, i) => ({
      ...e,
      id: i ? "900002" : "123456789012345678901234567890",
      currency: "INR",
      amount: i ? null : 12345678.9,
    }));
    await route.fulfill({ response, json: body });
  });
  await page.goto("/#/alerts?dataset=replay");
  await signIn(page);
  const table = page.locator(".queue tbody").first();
  await expect(table).toContainText("123456789012345678901234567890");
  await expect(table).toContainText("₹1,23,45,678.90");
  await expect(table).toContainText("Frozen threshold met");
  await expect(table.locator("tr").nth(1).locator("td").nth(1)).toHaveText("—");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth - innerWidth,
    ),
  ).toBeLessThanOrEqual(1);
  await page.goto("/#/evaluation?dataset=replay");
  await page
    .getByText("Investigation impact simulator", { exact: true })
    .click();
  const capacity = page.getByLabel("CTGI capacity"),
    a = page.getByLabel("Analysts", { exact: true });
  await expect(capacity).toBeVisible();
  const baseline = await capacity.getAttribute("value");
  await a.fill("3");
  await a.fill("0");
  await expect(capacity).toHaveAttribute("value", "0");
  await page.getByRole("button", { name: "Reset assumptions" }).click();
  await expect(capacity).toHaveAttribute("value", baseline!);
});

test("Additional startup retries and failed investigations preserve user inputs", async ({
  page,
}) => {
  for (const [view, resource] of [
    ["data", "datasets"],
    ["demo", "scenarios"],
    ["evaluation", "evaluation/comparison"],
  ]) {
    const path = "/api/v1/" + resource;
    await page.route(
      "**" + path + "*",
      (r) =>
        r.fulfill({ status: 503, json: { detail: "Fixture unavailable" } }),
      { times: 1 },
    );
    await page.goto("/#/" + view + "?dataset=replay");
    await signIn(page);
    const retry = page
      .getByRole("button", { name: "Retry", exact: true })
      .first();
    await expect(retry).toBeVisible({ timeout: 10000 });
    const response = page.waitForResponse(
      (r) => r.url().includes(path) && r.ok(),
    );
    await retry.click();
    await response;
    await expect(retry).toHaveCount(0);
    await page.goto("about:blank");
  }
  for (const [view, path, action] of [
    ["network", "investigations/network", "Explore"],
    ["trails", "traces", "Run trace"],
  ]) {
    await page.goto("/#/" + view + "?dataset=case1&tx=-1100&seed=transaction");
    await signIn(page);
    const submit = page.getByRole("button", { name: action, exact: true });
    const hops = page.getByLabel("Hops");
    await hops.selectOption("4");
    await page.route(
      "**/api/v1/" + path + "*",
      async (r) => {
        await new Promise((res) => setTimeout(res, 650));
        await r.fulfill({ status: 503, json: { detail: "Unavailable" } });
      },
      { times: 1 },
    );
    await submit.click();
    await expect(
      page.getByRole("button", { name: "Searching…" }),
    ).toBeDisabled();
    await expect(page.getByRole("alert").first()).toBeVisible();
    await expect(hops).toHaveValue("4");
    const success = page.waitForResponse(
      (r) => r.url().includes("/api/v1/" + path) && r.ok(),
      { timeout: 12000 },
    );
    await submit.click();
    await success;
    await expect(
      view === "network"
        ? page.locator(".canvas").first()
        : page.getByText(/Allocation by hop/),
    ).toBeVisible();
    await page.goto("about:blank");
  }
});

test("Bounded and empty investigation states", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  for (const [view, path, expected] of [
    ["overview", "dashboard", "No events"],
    ["accounts", "accounts", "No matching records"],
    ["cases", "cases", "No matching records"],
    ["demo", "scenarios", "Replay unavailable"],
  ]) {
    await page.route(
      "**/api/v1/" + path + "*",
      async (route) => {
        const response = await route.fetch(),
          body = await response.json();
        if (path === "dashboard") {
          body.trends = [];
          body.recent = [];
          body.overview.transactions = 0;
          body.overview.alerts = 0;
          body.score_status = "unavailable";
        } else {
          body.items = [];
          body.total = 0;
        }
        await route.fulfill({ response, json: body });
      },
      { times: 1 },
    );
    await page.goto("/#/" + view + "?dataset=replay");
    await signIn(page);
    await expect(
      page.getByText(expected, { exact: false }).first(),
    ).toBeVisible({ timeout: 7500 });
    await page.goto("about:blank");
  }
  await page.goto("/#/trails?dataset=case1&tx=-1100&seed=transaction");
  await signIn(page);
  await page.getByLabel("Minimum").fill("9999999");
  await page.getByRole("button", { name: "Run trace" }).click();
  // The minimum filters subsequent movement, never the original reported seed.
  const rows = page.locator("article tbody tr");
  await expect(rows.filter({ hasText: "-1100" })).toHaveCount(1);
  await expect(rows.filter({ hasText: "-1100" }).first()).toContainText(
    "₹12,000.00",
  );
  await expect(rows.filter({ hasText: /-110[1-7]/ })).toHaveCount(0);
  expect(errors).toEqual([]);
});
