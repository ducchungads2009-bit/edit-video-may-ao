/* KHẮC ẢNH — biến một ảnh chân dung bất kỳ thành tranh khắc / nét mực kiểu báo cũ (Nhamoi AI Edit, 17/12/2026).
 * Dùng cho mẫu lemmino-noir-dossier (khung hồ sơ chân dung) và mọi cảnh cần ảnh nét vẽ tay: chân dung nhân vật, đồ vật, căn nhà.
 *
 *   import { napAnh, khacAnh } from "./lib/ev/runtime/khac-anh.js";
 *   const img = await napAnh("chan-dung.jpg");              // file đặt cạnh index.html của cảnh
 *   const tranh = khacAnh(img, { cat: [0.40, 0.13, 0.40, 0.34], w: 544, h: 672 });   // trả về <canvas>
 *
 * cat: vùng cắt [x, y, rộng, cao] theo tỉ lệ ảnh (0–1); bỏ trống = cả ảnh.
 * buoc: khoảng cách nét (px, mặc định 4.2) · tuong: độ tương phản (1) · sang: độ sáng (0) · mo: nền nhạt dần ra mép (true)
 * giay / muc: màu giấy / màu mực.  Tất định: cùng ảnh + tham số → cùng hình (tua được).
 */
export async function napAnh(ten) {
  const img = new Image();
  img.src = new URL(ten, document.baseURI).href;
  await img.decode();
  return img;
}

const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));

export function khacAnh(img, o = {}) {
  const W = Math.round(o.w || 544), H = Math.round(o.h || 672);
  const [cx, cy, cw, ch] = o.cat || [0, 0, 1, 1];
  const iw = img.naturalWidth || img.width, ih = img.naturalHeight || img.height;
  const out = document.createElement("canvas");
  out.width = W; out.height = H;
  const g = out.getContext("2d", { willReadFrequently: true });
  g.drawImage(img, cx * iw, cy * ih, cw * iw, ch * ih, 0, 0, W, H);
  const px = g.getImageData(0, 0, W, H), d = px.data, N = W * H;

  // 1. độ sáng 0–1, giãn mức theo 2%–98%
  let L = new Float32Array(N);
  for (let i = 0; i < N; i++) L[i] = (0.299 * d[i * 4] + 0.587 * d[i * 4 + 1] + 0.114 * d[i * 4 + 2]) / 255;
  const s = Float32Array.from(L).sort();
  const lo = s[Math.floor(N * 0.02)], hi = s[Math.floor(N * 0.98)];
  const tuong = o.tuong ?? 1, sang = o.sang ?? 0;
  for (let i = 0; i < N; i++) L[i] = Math.min(1, Math.max(0, ((L[i] - lo) / Math.max(1e-3, hi - lo) - 0.5) * tuong + 0.5 + sang));

  // 2. làm mờ hộp (2 lượt) để lấy mảng sáng tối + nét viền
  const blur = (src, r) => {
    const a = new Float32Array(N), b = new Float32Array(N);
    for (let y = 0; y < H; y++) {
      let acc = 0;
      for (let x = -r; x <= r; x++) acc += src[y * W + Math.min(W - 1, Math.max(0, x))];
      for (let x = 0; x < W; x++) {
        a[y * W + x] = acc / (2 * r + 1);
        acc += src[y * W + Math.min(W - 1, x + r + 1)] - src[y * W + Math.max(0, x - r)];
      }
    }
    for (let x = 0; x < W; x++) {
      let acc = 0;
      for (let y = -r; y <= r; y++) acc += a[Math.min(H - 1, Math.max(0, y)) * W + x];
      for (let y = 0; y < H; y++) {
        b[y * W + x] = acc / (2 * r + 1);
        acc += a[Math.min(H - 1, y + r + 1) * W + x] - a[Math.max(0, y - r) * W + x];
      }
    }
    return b;
  };
  const k = W / 544;
  const B1 = blur(L, Math.max(1, Math.round(1.5 * k)));
  const B2 = blur(L, Math.max(2, Math.round(9 * k)));
  // tăng tương phản cục bộ cho chi tiết khuôn mặt
  const T = new Float32Array(N);
  for (let i = 0; i < N; i++) T[i] = Math.min(1, Math.max(0, B1[i] + 0.55 * (B1[i] - B2[i])));
  // nền nhạt dần ra mép (oval) như tranh khắc trên báo
  if (o.mo !== false) {
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const rx = (x / W - 0.5) / 0.5, ry = (y / H - 0.46) / 0.56;
      const r = Math.sqrt(rx * rx + ry * ry);
      const m = 1 - Math.min(1, Math.max(0, (r - 0.72) / 0.3));
      const i = y * W + x;
      T[i] = 1 - (1 - T[i]) * m;
    }
  }
  // nét viền (Sobel)
  const E = new Float32Array(N);
  for (let y = 1; y < H - 1; y++) for (let x = 1; x < W - 1; x++) {
    const i = y * W + x;
    const gx = B1[i - W + 1] + 2 * B1[i + 1] + B1[i + W + 1] - B1[i - W - 1] - 2 * B1[i - 1] - B1[i + W - 1];
    const gy = B1[i + W - 1] + 2 * B1[i + W] + B1[i + W + 1] - B1[i - W - 1] - 2 * B1[i - W] - B1[i - W + 1];
    E[i] = Math.sqrt(gx * gx + gy * gy) * (1 - (1 - T[i]) * 0) * (T[i] < 0.985 ? 1 : 0);
  }

  // 3. nét khắc: 3 lớp đường song song lượn nhẹ, dày theo độ tối
  const st = (o.buoc || 4.2) * k;
  const [pr, pg, pb] = hex(o.giay || "#EAE7DF"), [ir, ig, ib] = hex(o.muc || "#141414");
  const band = (u, t) => { const f = u / st; const dd = Math.abs(f - Math.floor(f) - 0.5) * st; return Math.min(1, Math.max(0, t / 2 - dd + 0.5)); };
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const i = y * W + x, v = T[i], dark = 1 - v;
    const wav = 1.6 * k * Math.sin(x * 0.045 / k + y * 0.012 / k) + 1.1 * k * Math.sin(y * 0.03 / k);
    let a = band(y * 0.94 + x * 0.34 + wav, dark * st * 0.78);                          // lớp 1: xiên nhẹ
    if (v < 0.62) a = Math.max(a, band(x * 0.8 - y * 0.6 - wav, (0.62 - v) / 0.62 * st * 0.62));   // lớp 2: đan chéo
    if (v < 0.3) a = Math.max(a, band(x * 0.2 + y * 0.98 + wav * 0.5, (0.3 - v) / 0.3 * st * 0.55)); // lớp 3: chỗ tối nhất
    a = Math.max(a, Math.min(1, Math.max(0, (E[i] - 0.16) * 3.2)));                       // viền
    if (v > 0.97) a *= (1 - v) / 0.03;                                                    // vùng sáng: giấy trắng
    d[i * 4] = pr + (ir - pr) * a; d[i * 4 + 1] = pg + (ig - pg) * a; d[i * 4 + 2] = pb + (ib - pb) * a; d[i * 4 + 3] = 255;
  }
  g.putImageData(px, 0, 0);
  return out;
}
