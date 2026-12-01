/* Khối LƯỚI MỰC LOANG (`luoiLoang`) — chuyển cảnh kiểu video Tết: khung chia 2–4 ô, từng ô hiện ra bằng vệt MỰC LOANG viền lượn sóng
   (hoặc mờ dần / trượt), câu trích chữ vàng trong ngoặc kép ở giữa khung đổi theo lời.
   element: {type: 'luoiLoang', start, end,
     cells: [{src: 'assets/a.mp4', from?: 0, at?: <giây trong khối>, reveal?: 'muc'|'mo'|'truot'}]   2–4 ô (ảnh hoặc video)
     layout?: 'auto' | '2x2' | 'doc' (các ô xếp chồng, mỗi ô 1 hàng) | 'ngang' (các ô cạnh nhau)
     reveal?: 'muc' (mặc định) | 'mo' | 'truot',  dur?: 1.1 (giây mỗi ô loang)
     lines?: [{text: 'TẾT VỀ RỒI ĐI', sub?: 'dòng nhỏ', at: 0}]   câu trích (tự thêm ngoặc kép “ ”), đổi ở mốc at
     color?: '#F6C344' (màu chữ), textY?: (px, mặc định giữa khung), bg?: '#000', full?: true (cuối khối ô cuối phóng kín khung)} */
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {FR} from './frame';
import {MediaFill} from './Media';

type Cell = {src?: string; from?: number; at?: number; reveal?: string};
export type LuoiLoangEl = {cells?: Cell[]; layout?: string; reveal?: string; dur?: number; lines?: {text: string; sub?: string; at?: number}[]; color?: string; textY?: number; bg?: string; full?: boolean};

const HEAD = '"Montserrat", "Be Vietnam Pro", sans-serif';
const pr = (t: number, a: number, d: number) => Math.max(0, Math.min(1, (t - a) / d));
const outCubic = (x: number) => 1 - Math.pow(1 - x, 3);
const io = (x: number) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);

/** số ngẫu nhiên cố định theo hạt giống (không dùng Math.random: dựng nhiều luồng phải ra giống nhau) */
const rng = (seed: number) => () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};

/** vệt mực loang: đa giác 120 đỉnh, bán kính có nhiều sóng hài (viền lượn như mực thấm giấy) */
const inkPath = (w: number, h: number, k: number, seed: number, t: number) => {
  const r = rng(seed * 7919 + 13);
  const ox = w * (0.25 + 0.5 * r()), oy = h * (0.25 + 0.5 * r());
  const far = Math.max(Math.hypot(ox, oy), Math.hypot(w - ox, oy), Math.hypot(ox, h - oy), Math.hypot(w - ox, h - oy));
  const R = far * 1.18 * k;
  const harm = [3, 5, 7, 11, 17, 23].map((n, i) => ({n, a: (0.16 / (i + 1)) * (0.6 + 0.8 * r()), p: r() * Math.PI * 2, s: (r() - 0.5) * 1.5}));
  const pts: string[] = [];
  for (let i = 0; i < 120; i++) {
    const th = (i / 120) * Math.PI * 2;
    let m = 1;
    for (const hh of harm) m += hh.a * Math.sin(hh.n * th + hh.p + hh.s * t);
    const rr = Math.max(0, R * m);
    pts.push(`${(ox + Math.cos(th) * rr).toFixed(1)}px ${(oy + Math.sin(th) * rr).toFixed(1)}px`);
  }
  return `polygon(${pts.join(',')})`;
};

export const LuoiLoang: React.FC<{e: LuoiLoangEl; dur: number}> = ({e, dur}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = f / fps, T = dur / fps;
  const W = FR.w, H = FR.h;
  const cells = (e.cells || []).filter((c) => c && c.src).slice(0, 4);
  const n = cells.length;
  const lay = e.layout && e.layout !== 'auto' ? e.layout : n <= 2 ? (H > W ? 'doc' : 'ngang') : '2x2';
  const box = (i: number) => {
    if (lay === 'doc') return {x: 0, y: (i * H) / n, w: W, h: H / n};
    if (lay === 'ngang') return {x: (i * W) / n, y: 0, w: W / n, h: H};
    const c = i % 2, r = Math.floor(i / 2), rows = Math.ceil(n / 2);
    const lastAlone = n === 3 && i === 2; // 3 ô: ô cuối nằm kín hàng dưới
    return {x: lastAlone ? 0 : (c * W) / 2, y: (r * H) / rows, w: lastAlone ? W : W / 2, h: H / rows};
  };
  const RD = e.dur ?? 1.5;
  const atOf = (i: number) => cells[i].at ?? (i * Math.max(RD * 0.8, (T * 0.72 - RD) / Math.max(1, n - 1)));
  const lines = (e.lines || []).map((l, i) => ({...l, at: l.at ?? (i * T) / Math.max(1, (e.lines || []).length)}));
  const curLine = [...lines].reverse().find((l) => t >= (l.at as number));
  const fullK = e.full ? io(pr(t, T - Math.min(1.4, T * 0.2), Math.min(1.0, T * 0.15))) : 0;
  const col = e.color || '#F6C344';
  const textY = e.textY ?? (lay === 'ngang' ? H * 0.72 : H / 2);
  return (
    <AbsoluteFill style={{background: e.bg || '#000', overflow: 'hidden'}}>
      {cells.map((c, i) => {
        let b = box(i);
        if (fullK > 0 && i === n - 1) b = {x: b.x * (1 - fullK), y: b.y * (1 - fullK), w: b.w + (W - b.w) * fullK, h: b.h + (H - b.h) * fullK};
        const a = atOf(i);
        const k = pr(t, a, RD);
        if (k <= 0) return null;
        const mode = c.reveal || e.reveal || 'muc';
        const st: React.CSSProperties = {position: 'absolute', left: b.x, top: b.y, width: b.w, height: b.h, overflow: 'hidden', zIndex: i === n - 1 && fullK > 0 ? 5 : 1};
        if (mode === 'muc' && k < 1) st.clipPath = inkPath(b.w, b.h, 0.04 + 0.96 * (1 - Math.pow(1 - k, 2.2)), i + 1, t);
        if (mode === 'mo') st.opacity = io(k);
        let tr = '';
        if (mode === 'truot') tr = `translateY(${(1 - outCubic(k)) * (i % 2 ? -1 : 1) * b.h}px)`;
        const zoom = 1.12 - 0.08 * pr(t, a, T - a + 0.5);
        return (
          <div key={i} style={{...st, transform: tr || undefined}}>
            <div style={{position: 'absolute', inset: 0, transform: `scale(${zoom})`}}>
              <MediaFill src={c.src!} from={c.from || 0} zoom={1} panX={0} />
            </div>
          </div>
        );
      })}
      {curLine && (() => {
        const kk = outCubic(pr(t, curLine.at as number, 0.45));
        const raw = curLine.text.trim();
        const q = /^[“"]/.test(raw) ? raw : `“${raw}”`;
        return (
          <div style={{position: 'absolute', left: 40, right: 40, top: textY, transform: `translateY(-50%) scale(${0.92 + 0.08 * kk})`, opacity: kk, textAlign: 'center', zIndex: 10}}>
            <div style={{fontFamily: HEAD, fontWeight: 900, fontSize: 62, lineHeight: 1.15, color: col, textTransform: 'uppercase', letterSpacing: 1,
              textShadow: '0 3px 0 rgba(0,0,0,.55), 0 0 22px rgba(0,0,0,.65)'}}>{q}</div>
            {curLine.sub ? <div style={{marginTop: 10, fontFamily: '"Be Vietnam Pro", sans-serif', fontWeight: 600, fontSize: 36, color: '#fff', textShadow: '0 2px 10px rgba(0,0,0,.85)'}}>{curLine.sub}</div> : null}
          </div>
        );
      })()}
    </AbsoluteFill>
  );
};
