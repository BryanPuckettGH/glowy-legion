// Makes movies/*.webm. Needs playwright, ffmpeg, and python3 with numpy. Usage: node make.mjs [NAME ...]
import { spawn, execFileSync } from "node:child_process";
import { mkdirSync } from "node:fs";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
const { chromium } = createRequire(import.meta.url)("playwright");
const here = import.meta.dirname, out = `${here}/../../movies`, FPS = 30;
mkdirSync(out, { recursive: true });
const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(`file://${here}/movies.html`);
const lengths = await page.evaluate(() => window.LENGTH);
for (const name of process.argv.length > 2 ? process.argv.slice(2) : Object.keys(lengths)) {
  const wav = `${tmpdir()}/${name}.wav`;
  execFileSync("python3", [`${here}/sound.py`, name, wav]);
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", `${FPS}`, "-i", "-", "-i", wav,
    "-c:v", "libvpx-vp9", "-crf", "30", "-b:v", "0", "-row-mt", "1", "-cpu-used", "3", "-pix_fmt", "yuv420p", "-c:a", "libopus", "-b:a", "96k",
    "-map_metadata", "-1", `${out}/${name}.webm`], { stdio: ["pipe", "inherit", "inherit"] });
  for (let i = 0; i < lengths[name] * FPS; i++) {
    const data = Buffer.from((await page.evaluate(([n, t]) => window.draw(n, t), [name, i / FPS])).split(",")[1], "base64");
    if (!ff.stdin.write(data)) await new Promise((r) => ff.stdin.once("drain", r));
  }
  ff.stdin.end();
  await new Promise((r) => ff.on("close", r));
  console.log(name);
}
await browser.close();
