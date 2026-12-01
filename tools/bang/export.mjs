// Render a bang-motion project (index.html exposing window.OPENER) to PNG frames, frame by frame.
// Based on bang-motion's scripts/export-frames.mjs (MIT), adapted: any size/fps, system Chrome (puppeteer-core),
// built-in static server.   usage: node tools/bang/export.mjs <projectDir> <outFramesDir> <width> <height> <fps>
import puppeteer from 'puppeteer-core';
import http from 'node:http';
import { readFile, mkdir, stat } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import path from 'node:path';

const [dir, out, W = '1920', H = '1080', FPS = '30'] = process.argv.slice(2);
const width = +W, height = +H, fps = +FPS;
const root = path.resolve(dir);
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.gif': 'image/gif',
  '.woff': 'font/woff', '.woff2': 'font/woff2', '.ttf': 'font/ttf', '.otf': 'font/otf', '.mp3': 'audio/mpeg', '.wav': 'audio/wav',
  '.m4a': 'audio/mp4', '.ogg': 'audio/ogg', '.mp4': 'video/mp4', '.webm': 'video/webm' };
const server = http.createServer(async (req, res) => {
  try {
    const p = path.join(root, decodeURIComponent(new URL(req.url, 'http://x').pathname));
    if (!p.startsWith(root)) { res.writeHead(403); return res.end(); }
    const f = (await stat(p)).isDirectory() ? path.join(p, 'index.html') : p;
    res.writeHead(200, { 'Content-Type': MIME[path.extname(f).toLowerCase()] || 'application/octet-stream', 'Cache-Control': 'no-store' });
    res.end(await readFile(f));
  } catch { res.writeHead(404); res.end(); }
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const url = `http://127.0.0.1:${server.address().port}/index.html?clean=1`;

const CANDIDATES = [process.env.OM_CHROME, '/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser',
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe', 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].filter(Boolean);
const executablePath = CANDIDATES.find((p) => existsSync(p));
if (!executablePath) throw new Error('no Chrome found (set OM_CHROME)');
const root0 = process.platform === 'linux' && process.getuid?.() === 0;
const browser = await puppeteer.launch({ executablePath, headless: 'new', protocolTimeout: 0,
  // GPU-less machines (GitHub runners, cloud sessions): WebGL falls back to SwiftShader, as huashu-motion does
  args: ['--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required', '--hide-scrollbars',
    '--force-device-scale-factor=1', '--force-color-profile=srgb',
    '--disable-background-timer-throttling', '--disable-renderer-backgrounding', ...(root0 ? ['--no-sandbox'] : [])] });
const page = await browser.newPage();
await page.setViewport({ width, height, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.error('page error:', e.message));
await page.goto(url, { waitUntil: 'load', timeout: 180000 });
await page.waitForFunction('window.OPENER && window.OPENER.ready && (!window.OPENER.clipsReady || window.OPENER.clipsReady())', { timeout: 120000 });
await page.evaluate(() => document.fonts.ready);
await page.evaluate(() => { window.OPENER.tl.pause(0); });
const DURATION = await page.evaluate(() => window.OPENER.DURATION || window.OPENER.tl.duration());
const total = Math.ceil(DURATION * fps);
await mkdir(out, { recursive: true });
console.log(`${total} frames @ ${fps} fps (${DURATION.toFixed(2)}s) ${width}x${height}`);
for (let i = 0; i < total; i++) {
  const t = i / fps;
  await page.evaluate(async (time) => {
    if (window.OPENER.seekFrame) await window.OPENER.seekFrame(time);
    else (window.OPENER.seek || window.OPENER.tl.time.bind(window.OPENER.tl))(time);
    await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  }, t);
  await page.screenshot({ path: `${out}/f${String(i).padStart(5, '0')}.png`, clip: { x: 0, y: 0, width, height }, optimizeForSpeed: true });
  if (i % (fps * 5) === 0) console.log(`${i}/${total}  ${t.toFixed(1)}s`);
}
console.log(`DURATION=${DURATION}`);
await browser.close();
server.close();
