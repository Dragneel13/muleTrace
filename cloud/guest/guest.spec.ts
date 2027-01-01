import {test,expect,setup,signIn} from "./servers";
setup();
test("Fresh incognito visits, ownership, CSRF, expiry settings and reset",async({page,browser,baseURL})=>{
 const other=await browser.newContext({baseURL,ignoreHTTPSErrors:!process.env.LIVE_GUEST});
 const b=await other.newPage();
 const api="/api/v1/";
 const anon=await page.request.get(api+"cases");
 expect(anon.status()).toBe(401);
 expect((await page.request.post(api+"auth/guest",{data:{}})).status()).toBe(403);
 expect((await page.request.post(api+"auth/guest",{data:{role:"admin"},headers:{Origin:baseURL!}})).status()).toBe(422);
 await Promise.all([page.goto('/'),b.goto('/')]);
 for(const p of [page,b]){
   await signIn(p);
   await expect(p.getByLabel("Dataset",{exact:true})).toHaveValue("replay");
   await expect(p.locator('tbody tr').first()).toBeVisible();
 }
 await page.screenshot({path:'../guest-shots/visitor.png'});
 const status=async p=>(await p.request.get(api+"auth/session")).json();
 const a1=await status(page), b1=await status(b);
 expect(a1.role).toBe("guest");
 expect(a1.analyst_id).not.toBe(b1.analyst_id);
 const cookie=(await page.context().cookies()).find(c=>c.name==='__Host-mule_guest')!;
 expect(cookie.expires-Date.now()/1000).toBeLessThanOrEqual(7210);
 expect(cookie.expires-Date.now()/1000).toBeGreaterThan(6800);
 const headers={Origin:baseURL!,"X-CSRF-Token":a1.csrf_token};
 const data={dataset:"case4",title:"Guest QA",kind:"account",ref:"SIM-0",reason:"Session isolation"};
 expect((await page.request.post(api+'cases',{data})).status()).toBe(403);
 expect((await page.request.post(api+'cases',{data,headers:{...headers,Origin:"https://invalid.example"}})).status()).toBe(403);
 const create=await page.request.post(api+'cases',{data,headers});
 expect(create.status()).toBe(200);
 const key=(await create.json()).id;
 const path=api+"cases/"+key;
 expect((await page.request.post(path+"/notes",{headers,data:{reason:"A private note"}})).ok()).toBeTruthy();
 b.on("dialog",d=>d.accept());
 await b.getByRole("button",{name:"Reset guest session"}).click();
 await expect.poll(async()=>{const s=await status(b);return s.authenticated&&s.analyst_id!==b1.analyst_id}).toBe(true);
 const afterReset=await status(b);
 expect((await (await page.request.get(path+"/export")).json()).notes[0].body.reason).toBe("A private note");
 expect((await b.request.get(path)).status()).toBe(404);
 expect((await b.request.get(api+"evidence?dataset=case4&kind=case&ref="+key)).status()).toBe(404);
 expect((await page.request.get(api+"evidence?dataset=case4&kind=case&ref="+key)).status()).toBe(200);
 expect((await b.request.get(path+"/export")).status()).toBe(404);
 expect((await b.request.patch(path,{data:{status:'Closed',reason:'Ownership check'},headers:{...headers,"X-CSRF-Token":afterReset.csrf_token}})).status()).toBe(404);
 for(const route of ['admin','system/info','settings','secrets']){
    expect((await page.request.get(api+route)).status()).toBe(403);
    expect((await page.request.post(api+route,{data:{},headers})).status()).toBe(403);
 }
 await page.reload(); await signIn(page);
 expect((await status(page)).analyst_id).toBe(a1.analyst_id);
 expect((await page.request.get(path)).status()).toBe(200);
 page.on("dialog",d=>d.accept());
 await page.getByRole("button",{name:"Reset guest session"}).click();
 await expect.poll(async()=>{const s=await status(page);return s.authenticated&&s.analyst_id!==a1.analyst_id}).toBe(true);
 await signIn(page);
 expect((await page.request.get(path)).status()).toBe(404);
 expect((await status(b)).analyst_id).toBe(afterReset.analyst_id);
 await other.close();
});
