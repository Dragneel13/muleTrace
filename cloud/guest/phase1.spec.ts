import { setup, test, expect, signIn } from "./servers";
setup();
const locationQuery = (url: string) => url.split("?")[1];
test("guided trace, filtered records and delayed dataset switch", async ({
  page,
}) => {
  await page.goto("/");
  await signIn(page);
  const click = (name: string) =>
    page.getByRole("button", { name, exact: true }).first().click();
  await page.getByLabel("Activity interval").selectOption("month");
  await expect(page.getByText(/observed dates/).first()).toBeVisible();
  await page.getByLabel("Activity interval").selectOption("week");
  for (const label of ["Transactions","Unique accounts","Pending reviews","Cases opened in period","Flagged"]) {
    const card=page.locator(".stats div").filter({has:page.getByRole("button",{name:label,exact:true})}).locator("strong");
    await expect(card).toHaveText(/^[0-9,]+$/);
    const total=await card.innerText();
    await click(label);
    await expect(page.locator(".pager").last()).toContainText(total+" records");
    if(label!=="Flagged") await page.goBack();
  }
  await click("Group alerts");
  await expect(
    page.getByText(/groups · .*alerts · .*transactions/),
  ).toBeVisible();
  await page.locator("section details summary").first().click();
  await page.screenshot({ path: "../guest-shots/grouped.png", fullPage: true });
  await click("Demo Replay");
  await page.locator(".library").filter({ hasText: "Split" }).click();
  await click("Advance to final event");
  await expect(page.locator(".finding")).toContainText("7 accounts · 8 events");
  await page.getByLabel("Directed path").selectOption({ index: 1 });
  await expect(page.getByText(/Directed edges/)).toBeVisible();
  await page.getByLabel("Node priority").selectOption("35");
  await expect.poll(async()=>page.locator(".canvas").evaluate(el=>{
    const graph=(el as any)._cyreg.cy;
    const edges=graph.edges().filter(e=>e.id().startsWith("t")&&e.visible()).map(e=>e.id().slice(1)).sort();
    const ids=Array.from(document.querySelectorAll(".graphcol tbody tr td:first-child")).map(td=>td.textContent).filter(id=>/^-?\d+$/.test(id||"")).sort();
    return JSON.stringify(edges)===JSON.stringify(ids);
  })).toBe(true);
  expect(await page.locator(".graphcol tbody tr").count()).toBeLessThanOrEqual(
    8,
  );
  await page.getByRole("button", { name: /Prepare/ }).click();
  await expect(page.getByLabel("Seed ID")).toHaveValue("-1100");
  await expect(page.getByLabel("Principal")).toHaveValue("13000");
  await click("Run trace");
  await expect(
    page.getByText("Allocation by hop", { exact: false }),
  ).toBeVisible();
  for (const value of ["48,000.00", "12,000.00", "1,000.00", "13,000.00"])
    await expect(page.locator("article")).toContainText(value);
  await page.screenshot({ path: "../guest-shots/guided.png", fullPage: true });
  await click("Risk Alerts");
  await click("All transactions");
  await click("Random matching record");
  await expect(page.getByRole("button", { name: /Inspect #/ })).toBeVisible();
  await page.goto("/#/alerts?dataset=benchmark&match=transaction&q=2146");
  await signIn(page);
  await expect(page.locator(".queue tbody")).toContainText("2146");
  await page.locator(".queue tbody tr").first().click();
  await page.getByRole("button", { name: /Sender 1009483043/ }).click();
  await expect(page.locator("article")).toContainText("Adjacent windows");
  await click("Investigate account");
  await click("Explore");
  await expect(page.locator("article")).toContainText("Saved ·");
  expect(new URLSearchParams(locationQuery(page.url())).get("tx")).toBe("2146");
  await page.goBack();
  await page.goBack();
  await page.goBack();
  await expect(page.getByLabel("q", { exact: true })).toHaveValue("2146");
  let release!: () => void;
  const held = new Promise<void>((resolve) => (release = resolve));
  await page.route(
    "**/accounts/1009483043?dataset=benchmark",
    async (route) => {
      const result = await route.fetch();
      await held;
      await route.fulfill({ response: result }).catch(() => {});
    },
  );
  const req = page.waitForRequest("**/accounts/1009483043?dataset=benchmark",{timeout:30000});
  await page.goto("/?fresh=1#/accounts?dataset=benchmark&account=1009483043");
  await req;
  await page.getByLabel("Dataset", { exact: true }).selectOption("replay");
  expect(new URLSearchParams(locationQuery(page.url())).has("account")).toBe(
    false,
  );
  await page.getByLabel("Account ID", { exact: true }).fill("1009483043");
  await page
    .locator("tbody tr")
    .filter({ hasText: "1009483043" })
    .first()
    .click();
  await expect(page.locator("article")).toContainText("Adjacent windows");
  release();
  await expect(page.locator(".origin")).toContainText("simulated INR");
  await expect(page.locator("article")).toContainText("₹");
});

test("isolated chart fixture preserves first-day spike, gap and measured zero",async({page})=>{
  await page.route("**/dashboard?dataset=replay",async route=>{
    const response=await route.fetch();
    const body=await response.json();
    body.trends=[{day_number:19723,transactions:90000,alerts:2},{day_number:19725,transactions:0,alerts:0},{day_number:19726,transactions:4,alerts:1}];
    await route.fulfill({response,json:body});
  });
  await page.goto("/");
  await signIn(page);
  const peak=page.getByText(/Peak 90,000/);
  await expect(peak).toContainText("3 observed dates · 1 gaps");
  await page.getByLabel("Square-root scale").check();
  await expect(peak).toBeVisible();
  for(const interval of ["week","month"]){
    await page.getByLabel("Activity interval").selectOption(interval);
    await expect(page.getByText(/Peak 90,004/)).toBeVisible();
  }
});
