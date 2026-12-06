#!/usr/bin/env node
/**
 * Captures 60 seamless looping frames of scripts/render_organism.html in both
 * GitHub dark (#0d1117) and light (#ffffff) modes using headless Chrome CDP +
 * native Node WebSocket, then encodes razor-sharp 24fps GIFs with ffmpeg.
 */

import { spawn, execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, "..");
const HTML_URL = `file://${path.join(__dirname, "render_organism.html")}`;
const ASSETS_DIR = path.join(ROOT, "assets");
const TOTAL_FRAMES = 60;
const FPS = 24;
const CDP_PORT = 9449;
const PROFILE_DIR = "/tmp/chrome-organism-cdp";

async function waitForWsUrl(timeoutMs = 15000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      const res = await fetch(`http://127.0.0.1:${CDP_PORT}/json/list`);
      if (res.ok) {
        const targets = await res.json();
        const page = targets.find((t) => t.type === "page" && t.webSocketDebuggerUrl);
        if (page) return page.webSocketDebuggerUrl;
      }
    } catch {
      // Chrome still starting
    }
    await new Promise((r) => setTimeout(r, 150));
  }
  throw new Error("Timed out waiting for Chrome CDP WebSocket endpoint");
}

function connectCdp(wsUrl) {
  return new Promise((resolve, reject) => {
    const ws = new WebSocket(wsUrl);
    let nextId = 1;
    const pending = new Map();

    ws.addEventListener("open", () => {
      const send = (method, params = {}) =>
        new Promise((res, rej) => {
          const id = nextId++;
          pending.set(id, { res, rej });
          ws.send(JSON.stringify({ id, method, params }));
        });
      resolve({ ws, send });
    });

    ws.addEventListener("message", (evt) => {
      const msg = JSON.parse(String(evt.data));
      if (msg.id && pending.has(msg.id)) {
        const { res, rej } = pending.get(msg.id);
        pending.delete(msg.id);
        if (msg.error) rej(new Error(msg.error.message || JSON.stringify(msg.error)));
        else res(msg.result);
      }
    });

    ws.addEventListener("error", (err) => reject(err));
  });
}

async function run() {
  fs.mkdirSync(ASSETS_DIR, { recursive: true });
  fs.rmSync(PROFILE_DIR, { recursive: true, force: true });

  const chrome = spawn(
    "/usr/bin/google-chrome",
    [
      "--headless=new",
      "--no-sandbox",
      "--disable-gpu",
      `--remote-debugging-port=${CDP_PORT}`,
      "--window-size=900,330",
      `--user-data-dir=${PROFILE_DIR}`,
      "about:blank",
    ],
    { stdio: "ignore" }
  );

  try {
    const wsUrl = await waitForWsUrl();
    const { ws, send } = await connectCdp(wsUrl);

    await send("Page.enable");
    await send("Runtime.enable");
    await send("Emulation.setDeviceMetricsOverride", {
      width: 900,
      height: 330,
      deviceScaleFactor: 1,
      mobile: false,
    });
    await send("Page.navigate", { url: HTML_URL });
    await new Promise((r) => setTimeout(r, 400));

    for (const mode of ["dark", "light"]) {
      const frameDir = `/tmp/org_${mode}`;
      fs.rmSync(frameDir, { recursive: true, force: true });
      fs.mkdirSync(frameDir, { recursive: true });

      for (let i = 0; i < TOTAL_FRAMES; i++) {
        await send("Runtime.evaluate", {
          expression: `window.renderFrame(${i}, ${TOTAL_FRAMES}, "${mode}")`,
        });
        const { data } = await send("Page.captureScreenshot", {
          format: "png",
          clip: { x: 0, y: 0, width: 900, height: 330, scale: 1 },
        });
        const outPng = path.join(frameDir, `frame_${String(i).padStart(3, "0")}.png`);
        fs.writeFileSync(outPng, Buffer.from(data, "base64"));
      }

      const outGif = path.join(ASSETS_DIR, `organism-${mode}.gif`);
      const filter =
        "split[s0][s1];[s0]palettegen=max_colors=128:reserve_transparent=0:stats_mode=full[p];[s1][p]paletteuse=dither=bayer:bayer_scale=3";
      execFileSync(
        "/usr/bin/ffmpeg",
        [
          "-y",
          "-loglevel",
          "error",
          "-framerate",
          String(FPS),
          "-i",
          path.join(frameDir, "frame_%03d.png"),
          "-vf",
          filter,
          "-loop",
          "0",
          outGif,
        ],
        { stdio: "inherit" }
      );

      const stat = fs.statSync(outGif);
      console.log(`Generated ${outGif} (${(stat.size / 1024).toFixed(1)} KB)`);
    }

    ws.close();
  } finally {
    chrome.kill("SIGTERM");
    await new Promise((r) => setTimeout(r, 300));
    try {
      fs.rmSync(PROFILE_DIR, { recursive: true, force: true });
    } catch {
      // Ignore transient Chrome profile lock on teardown
    }
  }
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
