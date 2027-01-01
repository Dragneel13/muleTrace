import { execFileSync } from "node:child_process";
import { randomBytes, pbkdf2Sync } from "node:crypto";
import { readFileSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { expect, type Page } from "@playwright/test";
import { preview, type PreviewServer } from "vite";

export const cloud = process.env.MULE_E2E_CLOUD === "1";
const code = randomBytes(24).toString("hex");
const origin = "https://localhost:15173";
let server: PreviewServer | undefined;
let id = "";
function docker(...args: string[]) {
  const salt = randomBytes(16);
  const hash = pbkdf2Sync(code, salt, 260000, 32, "sha256");
  return execFileSync("docker", args, {encoding:"utf8",env:{
    ...process.env,
    MULE_SESSION_SECRET:randomBytes(36).toString("hex"),
    MULE_ACCESS_CODE_HASH:["pbkdf2_sha256",260000,salt.toString("hex"),hash.toString("hex")].join("$"),
  }}).trim();
}
async function ready(t:number) {
  await expect.poll(async () => {
    try {return (await fetch("http://127.0.0.1:18123/api/v1/readiness")).ok;}
    catch {return false;}
  },{timeout:30000}).toBe(true);
  console.log("launch to readiness ms",Date.now()-t);
}
function measure() {
  console.log(docker("exec",id,"sh","-c","grep -E 'VmHWM|VmRSS|Uid:' /proc/1/status && cat /sys/fs/cgroup/memory.peak /sys/fs/cgroup/memory.events && du -sb /usr/local/lib/python3.11/site-packages /app/data /srv/muletrace/state"));
}
export async function restart(){
  measure();
  const t=Date.now();
  docker("restart",id);
  await ready(t);
}
export async function launch() {
  const t=Date.now();
  id=docker("run","-d","--memory=512m","--memory-swap=512m","--cpus=0.5","-p","127.0.0.1:18123:8000",
    "-e","MULE_SESSION_SECRET","-e","MULE_ACCESS_CODE_HASH","-e","MULE_ALLOWED_ORIGINS="+origin,
    "-e","MULE_ALLOWED_HOSTS=127.0.0.1","muletrace:9a");
  await ready(t);
  const dir=mkdtempSync(join(tmpdir(),"mule-tls-"));
  try {
    const key=join(dir,"key.pem"),cert=join(dir,"cert.pem");
    execFileSync(process.env.OPENSSL || "C:/Program Files/Git/usr/bin/openssl.exe",
      ["req","-x509","-newkey","rsa:2048","-nodes","-days","1","-subj","/CN=localhost","-keyout",key,"-out",cert],{stdio:"ignore"});
    server=await preview({configFile:false,preview:{host:"127.0.0.1",port:15173,strictPort:true,
      https:{cert:readFileSync(cert),key:readFileSync(key)},
      proxy:{"/api":{target:"http://127.0.0.1:18123",changeOrigin:true,headers:{"X-Forwarded-Proto":"https"}}}}});
  } finally {rmSync(dir,{recursive:true});}
}
export async function shutdown(){
  server?.httpServer.close();
  if(!id) return;
  try {measure();} catch {console.log(docker("logs",id).slice(-800));}
  finally {docker("rm","-fv",id);id="";}
}
export async function signIn(page: Page) {
  if(!cloud) return;
  const input=page.getByLabel("Demo access code");
  const button=page.getByText("Start isolated session");
  await input.fill("invalid");
  await button.click();
  await expect(page.locator(".auth-err")).toBeVisible();
  await input.fill(code);
  await button.click();
  await expect(input).toBeHidden();
  const cookie = (await page.context().cookies()).find(c=>c.name==="mule_session");
  expect(cookie).toMatchObject({secure:true,httpOnly:true,sameSite:"Lax"});
  await page.reload();
}
