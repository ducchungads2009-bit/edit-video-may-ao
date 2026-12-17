/* LỚP ÁNH SÁNG cho chữ / thẻ — để đồ hoạ thường không còn là "hình phẳng dán lên":
   sweep  = vệt sáng chéo lướt qua mặt chữ lúc vừa hiện (như kim loại bóng)
   glow   = quầng màu nhấn thở nhẹ quanh chữ
   sparkle= 3–5 ngôi sao lấp lánh quanh chữ (lệch nhịp)
   burst  = chùm hạt sáng bung ra lúc chữ bật lên
   auto   = sweep + sparkle + glow nhẹ  ·  max = tất cả  ·  ghép: "sweep+burst"
   Dùng: khối text {"light": "auto", "lightColor": "#ffd27a"} hoặc cả phong cách: style.text.light. */
import React from 'react';

export type LightSpec = string | boolean | undefined | null;

export const lightParts = (v: LightSpec): Set<string> => {
  if (!v) return new Set();
  const s = String(v === true ? 'auto' : v).toLowerCase();
  if (s === 'none' || s === 'false' || s === 'tat') return new Set();
  const out = new Set<string>();
  for (const k of s.split(/[+, ]+/)) {
    if (k === 'auto') ['sweep', 'sparkle', 'glow'].forEach((x) => out.add(x));
    else if (k === 'max') ['sweep', 'sparkle', 'glow', 'burst'].forEach((x) => out.add(x));
    else if (k) out.add(k);
  }
  return out;
};

const hash = (s: string) => {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return () => ((h = Math.imul(h ^ (h >>> 15), 2246822507), h = Math.imul(h ^ (h >>> 13), 3266489909), (h ^= h >>> 16) >>> 0) / 4294967296);
};

const Star: React.FC<{x: number; y: number; r: number; k: number; color: string}> = ({x, y, r, k, color}) => {
  if (k <= 0.01) return null;
  const s = r * (0.4 + 0.6 * k);
  return (
    <svg width={s * 2} height={s * 2} viewBox="-1 -1 2 2" style={{position: 'absolute', left: `calc(${x}% - ${s}px)`, top: `calc(${y}% - ${s}px)`, opacity: k,
      filter: `drop-shadow(0 0 ${s * 0.5}px ${color})`, pointerEvents: 'none', overflow: 'visible', transform: `rotate(${k * 45}deg)`}}>
      <path d="M0,-1 C0.08,-0.08 0.08,-0.08 1,0 C0.08,0.08 0.08,0.08 0,1 C-0.08,0.08 -0.08,0.08 -1,0 C-0.08,-0.08 -0.08,-0.08 0,-1 Z" fill="white" />
    </svg>
  );
};

/** bọc nội dung (chữ / thẻ). `overlay` = bản sao nội dung để phủ vệt sáng theo đúng nét chữ (bỏ trống với thẻ có nền: vệt sáng cắt theo khung). */
export const LopSang: React.FC<{
  parts: Set<string>; f: number; fps: number; dur: number; color: string; size: number; seed: string;
  overlay?: React.ReactNode; boxed?: boolean; radius?: number; children: React.ReactNode;
}> = ({parts, f, fps, dur, color, size, seed, overlay, boxed, radius = 0, children}) => {
  if (!parts.size) return <>{children}</>;
  const t = f / fps;
  const D = dur / fps;
  // vệt sáng: 0,25 s sau khi hiện, chạy 0,75 s; lặp lại nhẹ ở giữa nếu khối dài > 4 s
  const sw = (t0: number) => Math.max(0, Math.min(1, (t - t0) / 0.75));
  const p1 = sw(0.25), p2 = D > 4 ? sw(D / 2) : 0;
  const ph = p1 > 0 && p1 < 1 ? p1 : p2 > 0 && p2 < 1 ? p2 : -1;
  const band = `linear-gradient(110deg, rgba(255,255,255,0) 42%, rgba(255,255,255,0.95) 50%, rgba(255,255,255,0) 58%)`;
  const pos = 130 - ph * 160; // % background-position
  const glowK = parts.has('glow') ? Math.min(1, t / 0.4) * (0.75 + 0.25 * Math.sin(t * 2.6)) * Math.max(0, Math.min(1, (D - t) / 0.3)) : 0;
  const rnd = hash(seed);
  const stars: React.ReactNode[] = [];
  if (parts.has('sparkle')) {
    const n = 3 + Math.floor(rnd() * 3);
    for (let i = 0; i < n; i++) {
      const edge = rnd();
      const x = edge < 0.5 ? 4 + rnd() * 92 : rnd() < 0.5 ? 2 + rnd() * 6 : 92 + rnd() * 6;
      const y = edge < 0.5 ? (rnd() < 0.5 ? 6 + rnd() * 14 : 78 + rnd() * 16) : 15 + rnd() * 70;
      const start = 0.45 + i * 0.28 + rnd() * 0.2, per = 1.3 + rnd() * 0.8;
      const u = t >= start ? ((t - start) % per) / 0.55 : -1;
      const k = u >= 0 && u <= 1 ? Math.sin(Math.PI * u) : 0;
      stars.push(<Star key={i} x={x} y={y} r={size * (0.24 + rnd() * 0.14)} k={k * Math.max(0, Math.min(1, (D - t) / 0.3))} color={color} />);
    }
  }
  const dots: React.ReactNode[] = [];
  if (parts.has('burst') && t < 0.8) {
    for (let i = 0; i < 16; i++) {
      const a = (i / 16) * Math.PI * 2 + rnd() * 0.3, sp = 0.6 + rnd() * 0.6;
      const e = 1 - Math.pow(1 - Math.min(1, t / 0.7), 3);
      const dx = Math.cos(a) * sp * size * 2.4 * e, dy = Math.sin(a) * sp * size * 1.4 * e;
      const o = Math.max(0, 1 - t / 0.75);
      dots.push(<div key={i} style={{position: 'absolute', left: '50%', top: '50%', width: size * 0.09, height: size * 0.09, marginLeft: -size * 0.045, marginTop: -size * 0.045,
        borderRadius: '50%', background: 'white', boxShadow: `0 0 ${size * 0.2}px ${color}`, transform: `translate(${dx}px, ${dy}px)`, opacity: o}} />);
    }
  }
  const sweepOn = parts.has('sweep') && ph >= 0;
  return (
    <div style={{position: 'relative', display: 'grid', filter: glowK > 0 ? `drop-shadow(0 0 ${size * 0.22 * glowK}px ${color}) drop-shadow(0 0 ${size * 0.5 * glowK}px ${color}66)` : undefined}}>
      <div style={{gridArea: '1 / 1'}}>{children}</div>
      {sweepOn && overlay ? (
        // vệt sáng theo nét chữ + loé (chữ trắng / sáng thì phần loé quanh nét mới là thứ nhìn thấy)
        <div aria-hidden style={{gridArea: '1 / 1', pointerEvents: 'none', filter: `drop-shadow(0 0 ${size * 0.08}px #fff) drop-shadow(0 0 ${size * 0.22}px ${color}) drop-shadow(0 0 ${size * 0.45}px ${color})`}}>
          <div style={{backgroundImage: band, backgroundSize: '260% 100%', backgroundPosition: `${pos}% 0`,
            WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent', WebkitTextFillColor: 'transparent'} as any}>{overlay}</div>
        </div>
      ) : null}
      {sweepOn && !overlay && boxed ? (
        <div aria-hidden style={{gridArea: '1 / 1', pointerEvents: 'none', borderRadius: radius, overflow: 'hidden', mixBlendMode: 'screen' as any}}>
          <div style={{position: 'absolute', inset: 0, backgroundImage: band.replace('0.95', '0.55'), backgroundSize: '260% 100%', backgroundPosition: `${pos}% 0`}} />
        </div>
      ) : null}
      {dots.length ? <div style={{position: 'absolute', inset: 0, pointerEvents: 'none'}}>{dots}</div> : null}
      {stars.length ? <div style={{position: 'absolute', inset: 0, pointerEvents: 'none'}}>{stars}</div> : null}
    </div>
  );
};
