/* Font tiếng Việt cho mẫu explainer-video (Nhamoi AI Edit, 17/12/2026).
 * Mẫu gốc gọi font hệ thống (Georgia, Arial, Inter, Impact, Menlo, sans-serif…) → trên máy dựng thiếu dấu / font khác nhau.
 * File này (stage.js nạp trước mọi thứ, có top-level await nên cảnh chỉ chạy khi font đã tải xong):
 *   1. Tạo họ font "bí danh": Georgia → Literata, Arial/Helvetica → Inter, Impact → Anton, Menlo → JetBrains Mono…
 *      dùng chính file font có dấu trong ./lib/fonts (canh_ai.py lib) → chữ HTML / SVG / canvas đều có dấu.
 *   2. Canvas: đổi tên font chung chung (sans-serif, serif, monospace, system-ui…) sang font thật, thêm font dự phòng có dấu.
 *   3. Chờ mọi font bí danh tải xong (tối đa 8 giây) rồi mới cho cảnh chạy (chữ vẽ vào texture 3D lúc dựng cảnh cũng có dấu).
 * Muốn đổi font của cảnh: viết thẳng tên font trong thư viện (canh-ai/HUONG-DAN.md mục 4), không cần bí danh.
 */
export const BI_DANH = {
  "inter": "Inter", "arial": "Inter", "helvetica": "Inter", "helvetica neue": "Inter", "sf pro display": "Inter",
  "sf pro text": "Inter", "sf pro": "Inter", "segoe ui": "Inter", "-apple-system": "Inter", "blinkmacsystemfont": "Inter",
  "system-ui": "Inter", "ui-sans-serif": "Inter", "sans-serif": "Inter", "verdana": "Inter", "tahoma": "Inter",
  "trebuchet ms": "Inter", "avenir": "Inter", "avenir next": "Inter", "futura": "Inter", "gill sans": "Inter",
  "pingfang sc": "Inter", "noto sans sc": "Inter", "noto sans": "Inter", "arial black": "Inter",
  "georgia": "Literata", "serif": "Literata", "ui-serif": "Literata", "cambria": "Literata", "charter": "Literata",
  "times new roman": "Crimson Pro", "times": "Crimson Pro", "garamond": "EB Garamond", "baskerville": "EB Garamond",
  "palatino": "EB Garamond", "palatino linotype": "EB Garamond", "book antiqua": "EB Garamond",
  "didot": "Playfair Display", "bodoni": "Playfair Display", "bodoni 72": "Playfair Display",
  "impact": "Anton", "haettenschweiler": "Anton",
  "menlo": "JetBrains Mono", "monaco": "JetBrains Mono", "consolas": "JetBrains Mono", "sfmono-regular": "JetBrains Mono",
  "sf mono": "JetBrains Mono", "ui-monospace": "JetBrains Mono", "monospace": "JetBrains Mono", "courier new": "JetBrains Mono",
  "courier": "JetBrains Mono", "source code pro": "JetBrains Mono",
  "arial narrow": "Roboto Condensed", "din condensed": "Barlow Condensed", "din alternate": "Barlow Semi Condensed",
  "avenir next condensed": "Barlow Condensed", "helvetica neue condensed": "Roboto Condensed",
  "arial rounded mt bold": "Nunito", "century gothic": "Lexend", "optima": "Raleway", "dejavu sans": "Inter", "geeza pro": "Inter",
  "dejavu serif": "Source Serif 4", "liberation serif": "Source Serif 4", "stix two text": "Source Serif 4", "iowan old style": "Literata",
  "songti sc": "Noto Serif", "rockwell": "Bitter", "superclarendon": "Bitter", "american typewriter": "Bitter",
  "liberation mono": "JetBrains Mono", "dejavu sans mono": "JetBrains Mono",
  "comic sans ms": "Mali", "comic sans": "Mali", "chalkboard se": "Mali", "chalkboard": "Mali", "cursive": "Mali",
  "marker felt": "Patrick Hand", "chalkduster": "Patrick Hand", "bradley hand": "Patrick Hand", "noteworthy": "Patrick Hand",
  "brush script mt": "Dancing Script", "signpainter": "Dancing Script", "snell roundhand": "Dancing Script", "fantasy": "Bangers",
};
const CHUNG = new Set(["sans-serif", "serif", "monospace", "system-ui", "ui-sans-serif", "ui-serif", "ui-monospace", "cursive", "fantasy",
  "-apple-system", "blinkmacsystemfont"]);
const DU_PHONG = "Be Vietnam Pro";
const MAU_VI = "ẮẰẲẴẶ ẤẦẨẪẬ ĐƯƠ Ữ Ỷ Ệ Ọ đươ ệọ Aa 0123456789";

function tachHo(list) {
  const out = [];
  let cur = "", q = null;
  for (const ch of list) {
    if (q) { if (ch === q) q = null; else cur += ch; continue; }
    if (ch === '"' || ch === "'") { q = ch; continue; }
    if (ch === ",") { out.push(cur.trim()); cur = ""; continue; }
    cur += ch;
  }
  if (cur.trim()) out.push(cur.trim());
  return out.filter(Boolean);
}

/** "bold 46px Arial, sans-serif" → "bold 46px "Inter", "Be Vietnam Pro"" */
export function doiFont(v) {
  if (typeof v !== "string") return v;
  const m = v.match(/^(.*?\d*\.?\d+(?:px|pt|em|rem|%|vw|vh)(?:\s*\/\s*[^\s]+)?\s+)(.+)$/i);
  if (!m) return v;
  const seen = new Set(), fam = [];
  for (const f of tachHo(m[2])) {
    const k = f.toLowerCase();
    const real = CHUNG.has(k) ? BI_DANH[k] : f;  // tên chung chung → font thật; tên riêng giữ (bí danh @font-face lo phần còn lại)
    if (real && !seen.has(real.toLowerCase())) { seen.add(real.toLowerCase()); fam.push(real); }
  }
  if (!seen.has(DU_PHONG.toLowerCase())) fam.push(DU_PHONG);
  return m[1] + fam.map((f) => `"${f.replace(/"/g, "")}"`).join(", ");
}

function voCanvas(proto) {
  if (!proto) return;
  const d = Object.getOwnPropertyDescriptor(proto, "font");
  if (!d || !d.set || d.set.__vi) return;
  const set = function (v) { d.set.call(this, doiFont(v)); };
  set.__vi = true;
  Object.defineProperty(proto, "font", { configurable: true, enumerable: d.enumerable, get: d.get, set });
}

async function nap() {
  voCanvas(window.CanvasRenderingContext2D && CanvasRenderingContext2D.prototype);
  voCanvas(window.OffscreenCanvasRenderingContext2D && OffscreenCanvasRenderingContext2D.prototype);
  const cssUrl = new URL("../../fonts/fonts.css", import.meta.url);
  const base = new URL("./", cssUrl).href;
  let css = "";
  try { css = await (await fetch(cssUrl)).text(); } catch (e) { console.error("[ev] không đọc được fonts.css", e); return; }
  const blocks = css.match(/@font-face\s*\{[^}]*\}/g) || [];
  const theoHo = {};
  for (const b of blocks) {
    const f = (b.match(/font-family:\s*['"]?([^'";]+)['"]?\s*;/) || [])[1];
    if (f) (theoHo[f] = theoHo[f] || []).push(b.replace(/url\(\.\//g, `url(${base}`));
  }
  const out = [];
  const dung = new Set([DU_PHONG]);
  if (!document.querySelector('link[href*="lib/fonts/fonts.css"]')) {  // cảnh quên link → nạp font thật luôn
    for (const ho of Object.keys(theoHo)) for (const b of theoHo[ho]) out.push(b);
  }
  for (const [ten, that] of Object.entries(BI_DANH)) {
    if (CHUNG.has(ten) || !theoHo[that]) continue;
    const hoa = ten.replace(/\b\w/g, (c) => c.toUpperCase());
    for (const b of theoHo[that]) out.push(b.replace(/font-family:\s*[^;]+;/, `font-family: '${ten === "sfmono-regular" ? "SFMono-Regular" : hoa}';`));
    dung.add(that);
    dung.add(hoa);
  }
  const st = document.createElement("style");
  st.id = "ev-font-vi";
  st.textContent = out.join("\n");
  document.head.appendChild(st);
  const viec = [];
  for (const f of dung) for (const w of ["100", "200", "300", "400", "500", "600", "700", "800", "900", "italic 300", "italic 400", "italic 500", "italic 700", "italic 900"]) {
    viec.push(document.fonts.load(`${w} 40px "${f}"`, MAU_VI).catch(() => null));
  }
  await Promise.race([Promise.all(viec), new Promise((r) => setTimeout(r, 8000))]);
}

await nap();
