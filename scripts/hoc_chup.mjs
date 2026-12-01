// HỌC CHUYỂN ĐỘNG — chụp từng khung bằng trình duyệt (puppeteer-core có sẵn trong node_modules của tool; chạy được trên Windows / Mac / máy ảo).
//   node scripts/hoc_chup.mjs scene <thư mục cảnh có index.html> --out <thư mục khung> --fps 30 [--giay 6] [--data '{…}'] [--w 1080 --h 1920]
//        cảnh AI (canhAI) tua đúng từng khung bằng window.__scene.seek(t) -> khung giống hệt nhau mỗi lần chụp
//   node scripts/hoc_chup.mjs web <link> --out <thư mục> [--selector "#hero"] [--trigger load|scroll|hover|click|none] [--giay 3]
//        [--fps 30] [--rate 0.25] [--vw 1440 --vh 900]
//        trang web thật: làm CHẬM mọi hiệu ứng CSS / Web Animations (rate 0.25 = chậm 4 lần) để chụp đủ khung, ghi kèm
//        hoat-anh.json = thông số hiệu ứng đọc thẳng từ trang (thời lượng, trễ, easing, keyframes) — số chính xác, khỏi đoán.
//   Trình duyệt: --chrome <đường dẫn> hoặc biến CHROME_PATH / REMOTION_BROWSER (hoc_chuyen_dong.py tự điền).
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import {createRequire} from 'node:module';

const require = createRequire(import.meta.url);
const puppeteer = require('puppeteer-core');
const a = process.argv.slice(2);
const mode = a[0], target = a[1];
const opt = (k, d) => {
  const i = a.indexOf('--' + k);
  return i >= 0 && i + 1 < a.length ? a[i + 1] : d;
};
const out = path.resolve(opt('out', 'khung'));
const fps = Number(opt('fps', 30));
const chromePath = opt('chrome', process.env.CHROME_PATH || process.env.REMOTION_BROWSER);
if (!mode || !target || !chromePath) {
  console.error('Dùng: node scripts/hoc_chup.mjs scene|web <cảnh|link> --out <thư mục> --chrome <trình duyệt> [...]');
  process.exit(2);
}
fs.mkdirSync(out, {recursive: true});
for (const f of fs.readdirSync(out)) if (/^\d{4}\.png$/.test(f)) fs.unlinkSync(path.join(out, f));

const MIME = {'.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png',
  '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.woff': 'font/woff', '.ttf': 'font/ttf', '.glb': 'model/gltf-binary'};
const serve = (dir) =>
  new Promise((res) => {
    const srv = http.createServer((req, rsp) => {
      const p = path.join(dir, decodeURIComponent(req.url.split('?')[0].split('#')[0]));
      if (!p.startsWith(dir) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) {
        rsp.writeHead(404);
        return rsp.end();
      }
      rsp.writeHead(200, {'Content-Type': MIME[path.extname(p).toLowerCase()] || 'application/octet-stream'});
      fs.createReadStream(p).pipe(rsp);
    });
    srv.listen(0, '127.0.0.1', () => res(srv));
  });

const head = /headless[_-]shell/i.test(chromePath) ? 'shell' : true;
const browser = await puppeteer.launch({
  executablePath: chromePath, headless: head,
  args: ['--no-sandbox', '--disable-gpu-sandbox', '--hide-scrollbars', '--mute-audio', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--force-device-scale-factor=1'],
});
const name = (i) => path.join(out, String(i + 1).padStart(4, '0') + '.png');
try {
  if (mode === 'scene') {
    const dir = path.resolve(target);
    const srv = await serve(dir);
    const W = Number(opt('w', 1080)), H = Number(opt('h', 1920));
    const page = await browser.newPage();
    await page.setViewport({width: W, height: H, deviceScaleFactor: 1});
    const canh = {data: JSON.parse(opt('data', '{}')), w: W, h: H};
    await page.goto(`http://127.0.0.1:${srv.address().port}/index.html#canh=${encodeURIComponent(JSON.stringify(canh))}`, {waitUntil: 'load', timeout: 60000});
    await page.waitForFunction('window.__scene && window.__scene.seek', {timeout: 30000});
    await page.evaluate('window.__scene.ready || Promise.resolve()');
    const dur = Number(opt('giay', 0)) || (await page.evaluate('window.__scene.duration')) || 6;
    const n = Math.max(1, Math.round(dur * fps));
    for (let i = 0; i < n; i++) {
      await page.evaluate((t) => window.__scene.seek(t), i / fps);
      await page.screenshot({path: name(i), omitBackground: true});
      if (i % 30 === 0) console.log(`khung ${i + 1}/${n}`);
    }
    srv.close();
    console.log(`XONG: ${n} khung -> ${out}`);
  } else if (mode === 'web') {
    const page = await browser.newPage();
    const VW = Number(opt('vw', 1440)), VH = Number(opt('vh', 900));
    await page.setViewport({width: VW, height: VH, deviceScaleFactor: 1});
    const rate = Number(opt('rate', 0.25));
    const cdp = await page.createCDPSession();
    await cdp.send('Animation.enable');
    await cdp.send('Animation.setPlaybackRate', {playbackRate: rate});
    // requestAnimationFrame / thời gian JS cũng chậm theo (thư viện JS như GSAP, Framer Motion)
    await page.evaluateOnNewDocument((r) => {
      const n0 = performance.now.bind(performance), d0 = Date.now, t0 = n0(), D0 = d0();
      performance.now = () => t0 + (n0() - t0) * r;
      Date.now = () => D0 + (d0() - D0) * r;
      const raf = window.requestAnimationFrame.bind(window);
      window.requestAnimationFrame = (cb) => raf(() => cb(performance.now()));
    }, rate);
    const trig = opt('trigger', 'load');
    const sel = opt('selector', '');
    if (trig === 'load') page.goto(target, {waitUntil: 'domcontentloaded', timeout: 90000}).catch(() => {});
    else await page.goto(target, {waitUntil: 'networkidle2', timeout: 90000});
    let clip = null;
    if (sel) {
      await page.waitForSelector(sel, {timeout: 30000});
      if (trig !== 'load') await page.$eval(sel, (el) => el.scrollIntoView({block: 'center'}));
      const b = await (await page.$(sel)).boundingBox();
      if (b) clip = {x: Math.max(0, b.x), y: Math.max(0, b.y), width: Math.min(VW, b.width), height: Math.min(VH, b.height)};
    }
    if (trig === 'hover' && sel) await page.hover(sel);
    if (trig === 'click' && sel) await page.click(sel);
    if (trig === 'scroll') await page.evaluate(() => window.scrollBy(0, window.innerHeight * 0.8));
    const dur = Number(opt('giay', 3));
    const n = Math.round(dur * fps);
    const t0 = Date.now();
    for (let i = 0; i < n; i++) {
      const want = t0 + (i / fps / rate) * 1000; // thời gian thật tương ứng khung i (đã chậm theo rate)
      const w = want - Date.now();
      if (w > 0) await new Promise((r) => setTimeout(r, w));
      await page.screenshot({path: name(i), ...(clip ? {clip} : {})});
    }
    const anims = await page.evaluate(() => {
      const css = (el) => {
        if (!el || !el.tagName) return '';
        if (el.id) return '#' + el.id;
        const c = (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/).slice(0, 2).join('.') : '');
        return el.tagName.toLowerCase() + c;
      };
      return document.getAnimations().map((an) => {
        const ef = an.effect;
        const tm = ef && ef.getTiming ? ef.getTiming() : {};
        let kf = [];
        try { kf = ef.getKeyframes().map((k) => { const o = {}; for (const [kk, v] of Object.entries(k)) if (!['composite', 'computedOffset'].includes(kk)) o[kk] = v; return o; }); } catch (e) {}
        return {name: an.animationName || an.transitionProperty || an.id || '', type: an.constructor.name, target: css(ef && ef.target),
          duration: tm.duration, delay: tm.delay, easing: tm.easing, iterations: tm.iterations, direction: tm.direction, fill: tm.fill, keyframes: kf};
      });
    });
    fs.writeFileSync(path.join(out, '..', 'hoat-anh.json'), JSON.stringify({url: target, selector: sel, trigger: trig, rate, fps, viewport: [VW, VH], clip, animations: anims}, null, 1));
    console.log(`XONG: ${n} khung (chậm ×${1 / rate}) + ${anims.length} hiệu ứng đọc từ trang -> ${out}`);
  }
} finally {
  await browser.close();
}
