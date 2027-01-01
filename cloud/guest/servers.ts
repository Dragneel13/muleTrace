import {test,expect} from "@playwright/test";
import {launch,shutdown,restart} from "./cloud";
export {test,expect};
export const cloud=true,backend=null;
export function setup(){
 if (!process.env.LIVE_GUEST){
    test.beforeAll(async()=>launch());
    test.afterAll(async()=>shutdown());
 }
}
export async function stop(_p: unknown){}
export async function start(){if(!process.env.LIVE_GUEST) await restart();}
export async function signIn(page){
 await expect(page.getByText("Guest Demo",{exact:false}).first()).toBeVisible();
 await expect(page.locator('input[type=password]')).toHaveCount(0);
 const cookie=(await page.context().cookies()).find(c=>c.name==="__Host-mule_guest");
 expect(!!cookie && cookie.httpOnly && cookie.secure && cookie.sameSite==='Lax').toBeTruthy();
}

