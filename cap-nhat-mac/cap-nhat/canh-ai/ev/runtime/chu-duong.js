/* Chữ VẼ BẰNG ĐƯỜNG cho mẫu explainer có bảng chữ tự vẽ (Nhamoi AI Edit, 17/12/2026).
 * Khoảng 12 mẫu (wealth-compounding, rich-vs-broke-cashflow, pareto-80-20-lever, macro-cycle-clock, satire-punch-explainer…)
 * không dùng font: mỗi chữ cái là một đường SVG vẽ tay, chỉ có A–Z → chữ tiếng Việt có dấu bị thiếu / lỗi.
 * boSungViet(bang, {kieu}) lấy hình chữ từ font có dấu (opentype.js) rồi GHI THẲNG vào bảng của mẫu, cùng toạ độ
 * (đỉnh chữ hoa → đường chân chữ đo từ chữ "H" của bảng), cùng kiểu giá trị ([bề rộng, "d SVG"] hoặc [bề rộng, Path2D]).
 *   kieu: "cat" (Barlow Condensed 800 — chữ cắt đậm, mặc định) · "sach" (Be Vietnam Pro 700) · "tay" (Patrick Hand — viết tay)
 *   tatCa: true (mặc định) → thay luôn A–Z, a–z, 0–9 của bảng để cả dòng cùng một nét; false → chỉ thêm chữ còn thiếu.
 * Gọi NGAY SAU khi khai báo bảng, TRƯỚC vòng đổi sang Path2D (nếu mẫu có).
 */
import { parse } from "./opentype.min.js";

const FONT = { cat: "BarlowCondensed_800ExtraBold.ttf", sach: "BeVietnamPro_700Bold.ttf", tay: "PatrickHand_400Regular.ttf" };
const fonts = {};
await Promise.all(Object.entries(FONT).map(async ([k, f]) => {
  try {
    const buf = await (await fetch(new URL(`./font-duong/${f}`, import.meta.url))).arrayBuffer();
    fonts[k] = parse(buf);
  } catch (e) { console.error("[ev] không nạp được font đường", f, e); }
}));

const VI = "ÀÁẢÃẠĂẰẮẲẴẶÂẦẤẨẪẬĐÈÉẺẼẸÊỀẾỂỄỆÌÍỈĨỊÒÓỎÕỌÔỒỐỔỖỘƠỜỚỞỠỢÙÚỦŨỤƯỪỨỬỮỰỲÝỶỸỴ";
const LATIN = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz";
const SO = "0123456789";
const DAU = ".,:;!?%-–—'’\"“”()/+×=&#@$*";

function soY(d) {  // các toạ độ y tuyệt đối trong chuỗi d (đủ để đo chữ H / I)
  const ys = [];
  const re = /([MLHVQCSTZmlhvqcstz])([^MLHVQCSTZmlhvqcstz]*)/g;
  let m, y = 0, x = 0;
  while ((m = re.exec(d))) {
    const c = m[1], n = (m[2].match(/-?\d*\.?\d+(?:e-?\d+)?/gi) || []).map(Number);
    if (c === "V") { for (const v of n) { y = v; ys.push(y); } }
    else if (c === "v") { for (const v of n) { y += v; ys.push(y); } }
    else if (c === "H") { if (n.length) x = n[n.length - 1]; }
    else if (c === "h") { for (const v of n) x += v; }
    else if ("MLT".includes(c)) { for (let i = 0; i + 1 < n.length; i += 2) { x = n[i]; y = n[i + 1]; ys.push(y); } }
    else if ("mlt".includes(c)) { for (let i = 0; i + 1 < n.length; i += 2) { x += n[i]; y += n[i + 1]; ys.push(y); } }
    else if ("QS".includes(c)) { for (let i = 0; i + 3 < n.length; i += 4) { x = n[i + 2]; y = n[i + 3]; ys.push(n[i + 1], y); } }
    else if (c === "C") { for (let i = 0; i + 5 < n.length; i += 6) { x = n[i + 4]; y = n[i + 5]; ys.push(n[i + 1], n[i + 3], y); } }
  }
  return ys;
}

export function doCaoBang(bang) {  // {top, base}: đỉnh chữ hoa và đường chân chữ trong toạ độ của bảng
  for (const k of ["H", "I", "E", "T", "L", "N"]) {
    const v = bang[k];
    if (!v || typeof v[1] !== "string") continue;
    const ys = soY(v[1]);
    if (ys.length) return { top: Math.min(...ys), base: Math.max(...ys) };
  }
  return { top: 0, base: 44 };
}

/** Bổ sung / thay chữ của bảng chữ tự vẽ bằng hình chữ có dấu. Trả lại chính bảng đó. */
export function boSungViet(bang, opts = {}) {
  const f = fonts[opts.kieu || "cat"] || fonts.cat;
  if (!f) return bang;
  const mau = Object.values(bang).find((v) => Array.isArray(v) && v.length > 1);
  const laPath = mau && typeof mau[1] !== "string";
  const { top, base } = opts.top != null ? { top: opts.top, base: opts.base } : doCaoBang(bang);
  const cap = Math.abs(base - top) || 44;
  const capU = (f.tables.os2 && f.tables.os2.sCapHeight) || f.unitsPerEm * 0.7;
  const size = cap * f.unitsPerEm / capU * (opts.co || 1);
  const k = size / f.unitsPerEm;
  const tatCa = opts.tatCa !== false;
  const chu = VI + VI.toLowerCase() + (tatCa ? LATIN + SO : "") + DAU;
  for (const ch of chu) {
    if (!tatCa || !(LATIN + SO).includes(ch)) { if (bang[ch]) continue; }  // giữ dấu câu / chữ đã có
    const g = f.charToGlyph(ch);
    if (!g || g.index === 0) continue;
    const d = g.getPath(0, base, size).toPathData(2);
    const adv = g.advanceWidth * k * (opts.gian || 1);
    bang[ch] = [adv, laPath ? new Path2D(d) : d];
  }
  return bang;
}

/** Đổi chữ sang dạng bảng có (chữ hoa nếu bảng chỉ có chữ hoa), bỏ ký tự không vẽ được. */
export function chuanHoa(text, bang) {
  const hoa = !bang.a && !bang.e;
  const t = String(text).normalize("NFC");
  return [...(hoa ? t.toUpperCase() : t)].map((c) => (bang[c] || c === " " ? c : "")).join("");
}
