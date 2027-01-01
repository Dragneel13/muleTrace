import { test, expect, setup, signIn } from "./servers";
setup();
test("payroll to mixed evidence, scoped citation and independent capacity", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const click = (name: string) =>
    page.getByRole("button", { name, exact: true }).first().click();
  const shot = async (name: string) => {
    await page.setViewportSize({ width: 1440, height: 960 });
    await page.screenshot({
      path: "../guest-shots/" + name + ".png",
      fullPage: true,
    });
  };
  const ref = page.getByLabel("Activity reference");
  const panel = page
    .getByText("Evidence and uncertainty", { exact: true })
    .first();
  await page.goto("/");
  await signIn(page);
  await click("Demo Replay");
  await page.locator(".library").filter({ hasText: "Payroll" }).click();
  await click("Advance to final event");
  await expect(page.locator(".finding")).toContainText("0 candidate groups");
  await click("Compare sender activity");
  await ref.selectOption("device");
  const comparison = page.getByTestId("comparison");
  await expect(comparison).toContainText("Device links unavailable");
  await ref.selectOption("payroll");
  await expect(comparison).toContainText("120 outgoing transfers");
  await expect(comparison).toContainText("No comparable sets");
  await shot("comparison");
  await panel.click();
  await expect(
    page.getByText(/Mitigating context · [1-9]/).first(),
  ).toBeVisible();
  await click("Save to case");
  await page.getByLabel("New case title").fill("Timing review");
  await page
    .getByLabel("Evidence reason")
    .fill("Verify recurrence independently");
  await click("Confirm save");
  await expect(
    page.getByText("Attached evidence", { exact: true }),
  ).toBeVisible();
  await page.reload();
  await panel.click();
  await expect(
    page.getByText(/payroll · Timing · matched/).first(),
  ).toBeVisible();
  await expect(
    page.getByText(/payroll · Historical consistency · unknown/).first(),
  ).toBeVisible();
  await shot("evidence");
  await click("Copilot");
  await click("Summarize this investigation");
  const side = page.locator(".copilot");
  await expect(side).toContainText("local ·");
  await expect(side).toContainText("payroll · Frequency · matched");
  const cite = side
    .locator(".citation button")
    .filter({ hasText: "transaction ·" })
    .first();
  await expect(cite).toBeVisible();
  await shot("summary");
  await cite.click();
  await expect(page.locator(".inspector")).toContainText("Transaction #");
  await click("Close copilot");
  await panel.click();
  await expect(
    page
      .getByText("TreeSHAP explanation unavailable.", { exact: false })
      .first(),
  ).toBeVisible();
  const before = new URLSearchParams(page.url().split("?")[1]);
  expect(before.get("case")).toBeTruthy();
  await click("Model Evaluation");
  await page
    .getByText("Investigation impact simulator", { exact: true })
    .click();
  const impact = page.getByTestId("impact");
  await expect(impact).toContainText("1,633 / 2 / 8");
  const analysts = page.getByLabel("Analysts", { exact: true });
  await analysts.fill("0");
  await expect(impact).toContainText("exceed today's capacity");
  await expect(page.getByLabel("CTGI capacity")).toHaveAttribute("value", "0");
  await shot("impact");
  await page.getByLabel("Minutes per review").fill("0");
  await expect(page.getByText(/Invalid assumptions/)).toBeVisible();
  await expect(impact).toHaveCount(0);
  await click("Reset assumptions");
  await expect(impact).toContainText("Capacity · 240");
  const after = new URLSearchParams(page.url().split("?")[1]);
  for (const field of ["dataset", "case", "tx", "account", "revision"])
    expect(after.get(field)).toBe(before.get(field));
  await page.route("**/evaluation/impact?**", (r) =>
    r.fulfill({ status: 503, json: { error: "Artifact unavailable" } }),
  );
  await analysts.fill("7");
  await expect(page.getByText(/Calculation unavailable/)).toBeVisible();
  await expect(impact).toHaveCount(0);
  expect(errors).toEqual([]);
});

test("network and money trail share original observations and export limitations", async ({
  page,
}) => {
  const click = (name: string) =>
    page.getByRole("button", { name, exact: true }).first().click();
  await page.goto("/#/network?dataset=case1&tx=-1100&seed=transaction");
  await signIn(page);
  await page.getByLabel("Hops").selectOption("5");
  await click("Explore");
  const panel = page
    .getByText("Evidence and uncertainty", { exact: true })
    .first();
  await panel.click();
  await expect(page.getByText(/#-1100 · D11 → D12/).first()).toBeVisible();
  await page
    .getByText(/#-1100 · D11 → D12/)
    .first()
    .click();
  const origin = await page
    .getByText(/#-1100 · D11 → D12/)
    .first()
    .locator("..")
    .locator("small")
    .innerText();
  await click("Money Trails");
  await page.getByLabel("Principal").fill("13000");
  await click("Run trace");
  await expect(page.getByText(/Allocation by hop/)).toBeVisible();
  await panel.click();
  await expect(page.getByText(/Unresolved INR 1,000/).first()).toBeVisible();
  await expect(
    page.getByText(/Opening balances are unknown/).first(),
  ).toBeVisible();
  await page
    .getByText(/#-1100 · D11 → D12/)
    .first()
    .click();
  await expect(
    page
      .getByText(/#-1100 · D11 → D12/)
      .first()
      .locator("..")
      .locator("small"),
  ).toHaveText(origin);
  await page.screenshot({
    path: "../guest-shots/trace-evidence.png",
    fullPage: true,
  });
  await click("Save to case");
  await page.getByLabel("New case title").fill("Trace sources");
  await page.getByLabel("Evidence reason").fill("Verify complaint");
  await click("Confirm save");
  const link = page.getByText(/Export evidence package/);
  await expect(link).toBeVisible();
  const response = await page.request.get((await link.getAttribute("href"))!);
  const body = (await response.json()).evidence[0].body;
  expect(+body.snapshot.unresolved).toBe(1000);
  expect(
    body.assertions.items.some(
      (i) => i.id === origin.split(" ")[0] && i.limitations,
    ),
  ).toBe(true);
});
