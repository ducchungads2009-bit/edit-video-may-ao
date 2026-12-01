/* Khối HIỆU ỨNG QUANH NGƯỜI (`hieuUng`) — bộ hiệu ứng kiểu "video effect" cho video người nói (khung 9:16, render tự tách người):
   kind:
   - 'frameBreak'  BƯỚC RA KHỎI KHUNG: khung hình thu lại thành 1 tấm khung (thẻ / polaroid / điện thoại) giữa nền màu, ĐẦU người nói
                   nhô ra khỏi mép trên khung, thân vẫn nằm trong khung. {frame: 'card'|'polaroid'|'phone', bg: '#hex' | ['#a','#b'],
                   tilt: -4, text?: 'dòng chữ dưới khung'}
   - 'digitalZoom' ZOOM KỸ THUẬT SỐ: video phóng vào mặt (render.py tự thêm khối zoom) + khung ngắm 4 góc thu vào mặt, số ×2.0 chạy,
                   chấm REC, vạch quét, chớp nhiễu lúc vào. {scale: 1.9, label?: 'ZOOM'}
   - 'uiWorld'     THẾ GIỚI GIAO DIỆN: các thẻ giao diện (thông báo, bình luận, lượt thích, ảnh chụp màn hình) lơ lửng quanh người,
                   thẻ phía sau nằm SAU người, thẻ phía trước đè lên. {items: [{text, sub?, icon?: 'Heart'|emoji} | {src: 'assets/x.png'}]}
   - 'textBehind'  CHỮ SAU NGƯỜI: chữ khổng lồ nằm sau người nói (người che một phần chữ). {text: 'BÁN GẤP', sub?, color?, font?: 'Anton'}
   Chung: start, end; vị trí tự theo mặt người nói (_face do render.py điền từ _work/mat.json); _half: 'back'|'front' (EditPlan tự tách). */
import React from 'react';
import {AbsoluteFill, Img, useCurrentFrame, useVideoConfig} from 'remotion';
import * as Icons from 'lucide-react';
import {FR} from './frame';
import {mediaSrc} from './Media';

type Face = {x: number; y: number; w: number; h: number};
type UiItem = {text?: string; sub?: string; icon?: string; src?: string};
export type HieuUngEl = {
  kind?: string; _half?: 'back' | 'front'; _face?: Face;
  frame?: string; bg?: string | string[]; tilt?: number; text?: string; sub?: string; color?: string; font?: string;
  scale?: number; label?: string; items?: UiItem[];
};

const HEAD = '"Montserrat", "Be Vietnam Pro", sans-serif';
const BODY = '"Be Vietnam Pro", sans-serif';
const pr = (t: number, a: number, d: number) => Math.max(0, Math.min(1, d > 0 ? (t - a) / d : 1));
const io = (x: number) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const outBack = (x: number) => (x <= 0 ? 0 : x >= 1 ? 1 : 1 + 2.4 * Math.pow(x - 1, 3) + 1.4 * Math.pow(x - 1, 2));
const outCubic = (x: number) => 1 - Math.pow(1 - x, 3);

export const HU_PERSON = ['frameBreak', 'uiWorld', 'textBehind'];

export const HieuUng: React.FC<{e: HieuUngEl; dur: number}> = ({e, dur}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = f / fps, T = dur / fps;
  const W = FR.w, H = FR.h;
  const face: Face = e._face || {x: W / 2, y: H * 0.36, w: W * 0.38, h: W * 0.42};
  const half = e._half;
  const kind = e.kind || 'frameBreak';
  const inK = io(pr(t, 0, 0.55)), outK = io(pr(t, T - 0.45, 0.45));
  const k = inK * (1 - outK);

  /* ---------------- BƯỚC RA KHỎI KHUNG ---------------- */
  if (kind === 'frameBreak') {
    const fw = Math.min(W - 150, Math.max(560, face.w * 1.9));
    const ft = Math.max(160, face.y + face.h * 0.12); // mép trên khung ngang mũi -> đầu nhô ra
    const fh = Math.min(H - ft - 260, fw * (e.frame === 'phone' ? 1.75 : 1.28));
    const fx = Math.max(60, Math.min(W - 60 - fw, face.x - fw / 2));
    // nội suy từ cả khung hình -> tấm khung
    const x = fx * k, y = ft * k, w = W + (fw - W) * k, h = H + (fh - H) * k;
    const tilt = (e.tilt ?? -3) * k;
    const R = (e.frame === 'phone' ? 70 : 34) * k;
    const bw = (e.frame === 'polaroid' ? 22 : e.frame === 'phone' ? 18 : 10) * k;
    const bb = (e.frame === 'polaroid' ? 120 : e.frame === 'phone' ? 18 : 10) * k; // viền dưới (polaroid dày)
    const cols = Array.isArray(e.bg) ? e.bg : e.bg ? [e.bg, e.bg] : ['#1D4ED8', '#0B1437'];
    const frameCol = e.frame === 'polaroid' ? '#FAFAF5' : e.frame === 'phone' ? '#111' : '#FFFFFF';
    const cx = x + w / 2, cy = y + h / 2;
    const rot = `rotate(${tilt}deg)`;
    const rr = (X: number, Y: number, Wd: number, Hd: number, r: number) =>
      `M${X + r},${Y} H${X + Wd - r} A${r},${r} 0 0 1 ${X + Wd},${Y + r} V${Y + Hd - r} A${r},${r} 0 0 1 ${X + Wd - r},${Y + Hd} H${X + r} A${r},${r} 0 0 1 ${X},${Y + Hd - r} V${Y + r} A${r},${r} 0 0 1 ${X + r},${Y} Z`;
    // lỗ (vùng thấy video) + viền khung quanh lỗ, xoay quanh tâm khung
    const hole = rr(x, y, w, h, R);
    const outer = rr(x - bw, y - bw, w + 2 * bw, h + bw + bb, R + bw);
    if (k <= 0.001) return null;
    if (half === 'front') {
      // phủ lại phần thân người nằm NGOÀI khung (2 bên + dưới), chừa phía trên cho đầu nhô ra
      const yc = y + h * 0.18;
      return (
        <AbsoluteFill style={{transform: rot, transformOrigin: `${cx}px ${cy}px`}}>
          <svg width={W} height={H} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
            <defs>
              <radialGradient id="huBg" cx="50%" cy="30%" r="80%"><stop offset="0%" stopColor={cols[0]} /><stop offset="100%" stopColor={cols[1] || cols[0]} /></radialGradient>
              <clipPath id="huLow"><rect x={-260} y={yc} width={W + 520} height={H + 300} /></clipPath>
            </defs>
            <g clipPath="url(#huLow)">
              <path d={`M-260,-260 H${W + 260} V${H + 260} H-260 Z ${outer}`} fill="url(#huBg)" fillRule="evenodd" />
              <path d={`${outer} ${hole}`} fill={frameCol} fillRule="evenodd" />
            </g>
          </svg>
          {e.text && e.frame === 'polaroid' ? (
            <div style={{position: 'absolute', left: x, width: w, top: y + h + bb * 0.18, height: bb * 0.7, display: 'flex', alignItems: 'center', justifyContent: 'center',
              fontFamily: '"Patrick Hand", "Be Vietnam Pro", sans-serif', fontSize: 58, color: '#222', opacity: pr(t, 0.5, 0.4)}}>{e.text}</div>
          ) : null}
          {e.text && e.frame !== 'polaroid' ? (
            <div style={{position: 'absolute', left: 40, right: 40, top: y + h + bb + 44, textAlign: 'center', fontFamily: HEAD, fontWeight: 900, fontSize: 64, color: '#fff',
              textShadow: '0 6px 20px rgba(0,0,0,.5)', opacity: pr(t, 0.5, 0.4), transform: `rotate(${-tilt}deg)`}}>{e.text}</div>
          ) : null}
        </AbsoluteFill>
      );
    }
    // lớp sau người (hoặc cả khối khi chưa tách người): nền có lỗ + viền khung đầy đủ + bóng đổ
    return (
      <AbsoluteFill style={{transform: rot, transformOrigin: `${cx}px ${cy}px`}}>
        <svg width={W} height={H} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
          <defs><radialGradient id="huBgB" cx="50%" cy="30%" r="80%"><stop offset="0%" stopColor={cols[0]} /><stop offset="100%" stopColor={cols[1] || cols[0]} /></radialGradient></defs>
          <path d={`M-260,-260 H${W + 260} V${H + 260} H-260 Z ${outer}`} fill="url(#huBgB)" fillRule="evenodd" />
          <path d={outer} fill="none" stroke="rgba(0,0,0,.35)" strokeWidth={30 * k} style={{filter: 'blur(14px)'}} />
          <path d={`${outer} ${hole}`} fill={frameCol} fillRule="evenodd" />
        </svg>
        {half !== 'back' && e.text ? (
          <div style={{position: 'absolute', left: 40, right: 40, top: y + h + bb + 44, textAlign: 'center', fontFamily: HEAD, fontWeight: 900, fontSize: 64, color: '#fff', opacity: pr(t, 0.5, 0.4)}}>{e.text}</div>
        ) : null}
      </AbsoluteFill>
    );
  }

  /* ---------------- ZOOM KỸ THUẬT SỐ (chỉ lớp trước) ---------------- */
  if (kind === 'digitalZoom') {
    if (half === 'back') return null;
    const S = e.scale ?? 1.9;
    const zk = io(pr(t, 0.05, Math.min(1.0, T * 0.4))) * (1 - outK);
    const sc = 2.6 + (S * 1.08 - 2.6) * zk;
    const bw0 = Math.min(W - 80, face.w * sc), bh0 = Math.min(H * 0.7, face.h * sc * 1.1);
    const bx = face.x - bw0 / 2, by = face.y - bh0 / 2;
    const L = 70, th = 7;
    const col = 'rgba(255,255,255,.95)';
    const corner = (x: number, y: number, sx: number, sy: number, i: number) => (
      <div key={i} style={{position: 'absolute', left: x, top: y, width: L, height: L, borderTop: sy > 0 ? `${th}px solid ${col}` : undefined, borderBottom: sy < 0 ? `${th}px solid ${col}` : undefined,
        borderLeft: sx > 0 ? `${th}px solid ${col}` : undefined, borderRight: sx < 0 ? `${th}px solid ${col}` : undefined, transform: `translate(${sx > 0 ? 0 : -L}px, ${sy > 0 ? 0 : -L}px)`,
        filter: 'drop-shadow(0 0 6px rgba(0,0,0,.6))'}} />
    );
    const flash = 1 - pr(t, 0.05, 0.22);
    const zNow = 1 + (S - 1) * zk;
    const blink = Math.floor(t * 2) % 2 === 0;
    return (
      <AbsoluteFill style={{opacity: 1 - outK}}>
        <AbsoluteFill style={{backgroundImage: 'repeating-linear-gradient(0deg, rgba(255,255,255,.05) 0 2px, transparent 2px 6px)', opacity: 0.8}} />
        {flash > 0 && <AbsoluteFill style={{background: `rgba(255,255,255,${0.55 * flash})`, mixBlendMode: 'screen'}} />}
        {flash > 0 && <AbsoluteFill style={{backgroundImage: 'repeating-linear-gradient(90deg, rgba(255,0,60,.25) 0 3px, rgba(0,255,220,.2) 3px 6px, transparent 6px 14px)', opacity: flash, transform: `translateX(${Math.sin(t * 90) * 18}px)`}} />}
        {corner(bx, by, 1, 1, 0)}{corner(bx + bw0, by, -1, 1, 1)}{corner(bx, by + bh0, 1, -1, 2)}{corner(bx + bw0, by + bh0, -1, -1, 3)}
        <div style={{position: 'absolute', left: face.x - 2, top: face.y - 26, width: 4, height: 52, background: 'rgba(255,255,255,.7)'}} />
        <div style={{position: 'absolute', left: face.x - 26, top: face.y - 2, width: 52, height: 4, background: 'rgba(255,255,255,.7)'}} />
        <div style={{position: 'absolute', left: 64, top: 200, display: 'flex', alignItems: 'center', gap: 14, fontFamily: '"JetBrains Mono", "Roboto", monospace', fontWeight: 700, fontSize: 40, color: '#fff', textShadow: '0 2px 8px rgba(0,0,0,.7)'}}>
          <div style={{width: 26, height: 26, borderRadius: '50%', background: '#FF2D2D', opacity: blink ? 1 : 0.25}} />REC
        </div>
        <div style={{position: 'absolute', right: 64, top: 200, fontFamily: '"JetBrains Mono", "Roboto", monospace', fontWeight: 700, fontSize: 40, color: '#fff', textShadow: '0 2px 8px rgba(0,0,0,.7)'}}>4K · 60</div>
        <div style={{position: 'absolute', left: 0, right: 0, bottom: 360, textAlign: 'center', fontFamily: '"JetBrains Mono", "Roboto", monospace', fontWeight: 800, fontSize: 64, color: '#fff', letterSpacing: 4, textShadow: '0 3px 12px rgba(0,0,0,.75)'}}>
          {(e.label ?? 'ZOOM') + ' ×' + zNow.toFixed(1).replace('.', ',')}
        </div>
      </AbsoluteFill>
    );
  }

  /* ---------------- THẾ GIỚI GIAO DIỆN ---------------- */
  if (kind === 'uiWorld') {
    const items = (e.items || []).slice(0, 6);
    // ô quanh đầu (theo bề ngang khung): [dx, dy, phía trước?]
    const SLOTS: [number, number, boolean][] = [[-0.3, -0.14, true], [0.34, -0.38, false], [-0.36, -0.42, false], [0.32, 0.08, true], [0.0, -0.56, false], [-0.06, 0.38, true]];
    return (
      <AbsoluteFill style={{opacity: 1 - outK}}>
        {items.map((it, i) => {
          const [dx, dy, front] = SLOTS[i % SLOTS.length];
          if ((half === 'back' && front) || (half === 'front' && !front)) return null;
          const kk = outBack(pr(t, 0.15 + i * 0.22, 0.55));
          if (kk <= 0.01) return null;
          const s = front ? 1 : 0.8;
          // ước bề ngang thẻ để giữ trọn trong khung
          const cw = (it.src ? 300 : Math.min(560, 140 + Math.max((it.text || '').length * 21, (it.sub || '').length * 15))) * s;
          const ch = (it.src ? 420 : 120) * s;
          const x = Math.max(50 + cw / 2, Math.min(W - 50 - cw / 2, face.x + dx * W * 1.1)) + Math.sin(t * 0.7 + i * 1.7) * 14;
          const y = Math.max(260 + ch / 2, Math.min(H - 420 - ch / 2, face.y + dy * W * 1.2)) + Math.cos(t * 0.9 + i) * 12;
          const Ic = it.icon ? (Icons as any)[it.icon] : null;
          const rotY = (dx < 0 ? 18 : -18) + Math.sin(t * 0.6 + i) * 4;
          const card = it.src ? (
            <div style={{width: 300, height: 420, borderRadius: 30, overflow: 'hidden', border: '4px solid rgba(255,255,255,.9)', background: '#111'}}>
              <Img src={mediaSrc(it.src)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
            </div>
          ) : (
            <div style={{display: 'flex', alignItems: 'center', gap: 18, padding: '18px 26px 18px 18px', borderRadius: 30, width: 'max-content', maxWidth: 560,
              background: 'linear-gradient(135deg, rgba(255,255,255,.92), rgba(235,242,255,.82))', border: '2px solid rgba(255,255,255,.95)'}}>
              <div style={{width: 74, height: 74, flex: 'none', borderRadius: 22, display: 'grid', placeItems: 'center', fontSize: 42,
                background: ['#FF3B5C', '#2F6BFF', '#18B26B', '#FF9F0A', '#8B5CF6', '#06B6D4'][i % 6]}}>
                {Ic ? <Ic size={42} color="#fff" strokeWidth={2.4} /> : it.icon || '★'}
              </div>
              <div style={{minWidth: 0}}>
                <div style={{fontFamily: HEAD, fontWeight: 800, fontSize: 38, color: '#0F172A', lineHeight: 1.18}}>{it.text}</div>
                {it.sub ? <div style={{fontFamily: BODY, fontWeight: 500, fontSize: 28, color: '#475569', lineHeight: 1.25}}>{it.sub}</div> : null}
              </div>
            </div>
          );
          return (
            <div key={i} style={{position: 'absolute', left: x, top: y, transform: `translate(-50%,-50%) perspective(1000px) rotateY(${rotY}deg) scale(${s * kk})`, opacity: Math.min(1, kk * 1.5),
              filter: `drop-shadow(0 18px 30px rgba(0,0,0,.45))${front ? '' : ' brightness(.88)'}`}}>{card}</div>
          );
        })}
      </AbsoluteFill>
    );
  }

  /* ---------------- CHỮ SAU NGƯỜI ---------------- */
  if (kind === 'textBehind') {
    if (half === 'front') return null;
    const txt = (e.text || 'TIÊU ĐỀ').toUpperCase();
    const lines = txt.split('\n');
    const longest = Math.max(...lines.map((l) => l.length));
    const font = e.font || 'Anton';
    const narrow = /Anton|Oswald|Barlow|Bebas/i.test(font);
    const fs = Math.min(380, ((W - 70) / Math.max(1, longest)) * (narrow ? 1.85 : 1.35));
    const y0 = Math.max(250 + fs * 0.5, face.y - face.h * 0.55);
    return (
      <AbsoluteFill style={{opacity: 1 - outK}}>
        <div style={{position: 'absolute', left: 0, right: 0, top: y0, transform: 'translateY(-50%)', textAlign: 'center'}}>
          {lines.map((ln, li) => (
            <div key={li} style={{whiteSpace: 'nowrap', lineHeight: 1.02}}>
              {[...ln].map((ch, ci) => {
                const kk = outBack(pr(t, 0.05 + (li * ln.length + ci) * 0.045, 0.5));
                return (
                  <span key={ci} style={{display: 'inline-block', fontFamily: `"${font}", "Montserrat", sans-serif`, fontWeight: narrow ? 400 : 900, fontSize: fs, color: e.color || '#FFFFFF',
                    transform: `translateY(${(1 - kk) * 120}px) scale(${0.6 + 0.4 * kk})`, opacity: Math.min(1, kk * 1.6), textShadow: '0 10px 40px rgba(0,0,0,.35)', whiteSpace: 'pre'}}>{ch}</span>
                );
              })}
            </div>
          ))}
          {e.sub ? <div style={{marginTop: 10, fontFamily: HEAD, fontWeight: 800, fontSize: 48, color: '#fff', letterSpacing: 6, opacity: pr(t, 0.6, 0.4)}}>{e.sub}</div> : null}
        </div>
      </AbsoluteFill>
    );
  }
  return null;
};
