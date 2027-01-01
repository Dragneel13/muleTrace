import { test, expect } from "@playwright/test";
import { spawn, ChildProcess } from "node:child_process";
import { mkdirSync } from "node:fs";
import { resolve } from "node:path";
import { cloud, signIn, launch, shutdown, restart } from "./cloud";
export { cloud, signIn };
let backend: ChildProcess, vite: ChildProcess;
const port = 18123;
const root = resolve(".."),
  db = "data/ui-" + Date.now() + ".sqlite";
async function start() {
  if (cloud) return restart();
  backend = spawn(
    resolve(root, ".venv/Scripts/python.exe"),
    [
      "-m",
      "uvicorn",
      "backend.app.main:app",
      "--host",
      "127.0.0.1",
      "--port",
      String(port),
      "--no-access-log",
      "--no-proxy-headers",
    ],
    {
      cwd: root,
      env: {
        ...process.env,
        MULE_DB: db,
        COPILOT_PROVIDER: "local",
        GEMINI_API_KEY: "",
        MULE_ORIGIN: "http://localhost:15173",
      },
      windowsHide: true,
      stdio: "inherit",
    },
  );
  await expect
    .poll(
      async () => {
        if (backend.exitCode !== null) throw Error("backend exited");
        try {
          return (await fetch("http://127.0.0.1:" + port + "/api/v1/health"))
            .ok;
        } catch {
          return false;
        }
      },
      { timeout: 60000 },
    )
    .toBe(true);
}
async function stop(p: ChildProcess) {
  if (cloud) return; // start() performs the Docker restart
  if (p && p.exitCode === null)
    await new Promise<void>((done) => {
      p.once("exit", () => done());
      p.kill();
    });
}
export function setup() {
  test.beforeAll(async () => {
    if (cloud) return launch();
    await start();
    vite = spawn(
      process.execPath,
      ["node_modules/vite/bin/vite.js", "--port", "15173"],
      {
        env: { ...process.env, UI_TEST: "1" },
        windowsHide: true,
        stdio: "inherit",
      },
    );
    await expect
      .poll(async () => {
        try {
          return (await fetch("http://127.0.0.1:15173")).ok;
        } catch {
          return false;
        }
      })
      .toBe(true);
  });
  test.afterAll(async () => {
    if (cloud) return shutdown();
    await stop(vite);
    await stop(backend);
  });
}
export { test, expect, start, stop, backend };
