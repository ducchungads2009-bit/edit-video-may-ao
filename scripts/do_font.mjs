// DÒ FONT — vẽ 1 dòng chữ bằng mọi font + độ đậm có trong tool (canh-ai/lib/fonts), chụp từng mẫu (đen trên trắng).
//   node scripts/do_font.mjs <thư mục ra> "<chữ>" --chrome <trình duyệt> [--italic] [--w 400,600,800,900]
// do_font.py gọi file này rồi so từng mẫu với chữ cắt từ video mẫu.
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';

const require = createRequire(import.meta.url);
const puppeteer = require('puppeteer-core');
const a = process.argv.slice(2);
const out = path.resolve(a[0]);
const text = a[1];
const opt = (k, d) => {
  const i = a.indexOf('--' + k);
  return i >= 0 && i + 1 < a.length ? a[i + 1] : d;
};
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const LIB = path.join(ROOT, 'canh-ai', 'lib', 'fonts');
const fams = JSON.parse(fs.readFileSync(path.join(LIB, 'fonts.json'), 'utf8'));
const want = opt('w', '400,600,800,900').split(',').map(Number);
const italic = a.includes('--italic');
fs.mkdirSync(out, {recursive: true});

const items = [];
for (const f of fams) {
  const ws = italic ? f.italic || [] : f.weights || [];
  const pick = new Set();
  for (const w of want) {
    if (!ws.length) continue;
    pick.add(ws.reduce((b, x) => (Math.abs(x - w) < Math.abs(b - w) ? x : b), ws[0])); // độ đậm gần nhất có sẵn
  }
  for (const w of pick) items.push({family: f.family, weight: w, kind: f.kind});
}
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
const html = `<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="/fonts.css"><style>
body{margin:0;background:#fff} .s{display:inline-block;padding:16px 24px;font-size:120px;line-height:1.35;white-space:nowrap;color:#000;background:#fff}
</style></head><body>${items.map((it, i) => `<div><span class="s" id="f${i}" style="font-family:'${it.family}';font-weight:${it.weight};font-style:${italic ? 'italic' : 'normal'}">${esc(text)}</span></div>`).join('')}</body></html>`;
const MIME = {'.css': 'text/css', '.woff2': 'font/woff2', '.html': 'text/html'};
const srv = http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split('?')[0]);
  if (u === '/' || u === '/index.html') {
    r.writeHead(200, {'Content-Type': 'text/html; charset=utf-8'});
    return r.end(html);
  }
  const p = path.join(LIB, u);
  if (!p.startsWith(LIB) || !fs.existsSync(p)) {
    r.writeHead(404);
    return r.end();
  }
  r.writeHead(200, {'Content-Type': MIME[path.extname(p)] || 'application/octet-stream'});
  fs.createReadStream(p).pipe(r);
});
await new Promise((res) => srv.listen(0, '127.0.0.1', res));
const chrome = opt('chrome', process.env.CHROME_PATH || process.env.REMOTION_BROWSER);
const browser = await puppeteer.launch({executablePath: chrome, headless: /headless[_-]shell/i.test(chrome) ? 'shell' : true,
  args: ['--no-sandbox', '--disable-gpu-sandbox', '--force-device-scale-factor=1']});
try {
  const page = await browser.newPage();
  await page.setViewport({width: 4000, height: 1200, deviceScaleFactor: 1});
  await page.goto(`http://127.0.0.1:${srv.address().port}/`, {waitUntil: 'load'});
  await page.evaluate(() => document.fonts.ready);
  const list = [];
  for (let i = 0; i < items.length; i++) {
    const el = await page.$('#f' + i);
    const file = `f${String(i).padStart(3, '0')}.png`;
    await el.screenshot({path: path.join(out, file)});
    list.push({...items[i], file, italic});
  }
  fs.writeFileSync(path.join(out, 'mau.json'), JSON.stringify(list, null, 1));
  console.log(`XONG: ${list.length} mẫu font`);
} finally {
  await browser.close();
  srv.close();
}
