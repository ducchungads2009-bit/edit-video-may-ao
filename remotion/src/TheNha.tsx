/* Khối THẺ THÔNG TIN CĂN NHÀ (`theNha`) — kiểu cảnh cuối video "nhà phố trên bản đồ": ảnh căn nhà trong khung kính phát sáng bên
   trái, các thẻ thông tin (icon + dòng nhỏ + giá trị to) lần lượt trượt vào bên phải.
   element: {type: 'theNha', img: 'assets/nha.jpg',
     items: [{label: 'Mặt tiền', value: 'Ngang gần 5m', icon?: 'Ruler' | emoji}]  2–6 thẻ; icon tự chọn theo chữ khi bỏ trống
     title?: 'NHÀ PHỐ TÂN ĐỊNH' (dòng tiêu đề phía trên), price?: '18,5 tỷ' (thẻ giá vàng ở dưới),
     y?: 300 (đỉnh cụm), bg?: true (nền xanh đêm kín khung) | false (trong suốt — đè lên video), accent?: '#3B82F6'} */
import React from 'react';
import {AbsoluteFill, Img, useCurrentFrame, useVideoConfig} from 'remotion';
import * as Icons from 'lucide-react';
import {FR} from './frame';
import {mediaSrc} from './Media';

type Item = {label?: string; value: string; icon?: string};
export type TheNhaEl = {img?: string; items?: Item[]; title?: string; price?: string; y?: number; bg?: boolean; accent?: string};

const HEAD = '"Montserrat", "Be Vietnam Pro", sans-serif';
const BODY = '"Be Vietnam Pro", sans-serif';
const pr = (t: number, a: number, d: number) => Math.max(0, Math.min(1, (t - a) / d));
const outBack = (x: number) => (x <= 0 ? 0 : x >= 1 ? 1 : 1 + 2.2 * Math.pow(x - 1, 3) + 1.2 * Math.pow(x - 1, 2));
const outCubic = (x: number) => 1 - Math.pow(1 - x, 3);

const AUTO: [RegExp, string][] = [
  [/mặt tiền|ngang|chiều rộng/i, 'Ruler'], [/ô tô|xe hơi|vỉa hè|hẻm|đường/i, 'Car'], [/kết cấu|tầng|thang máy/i, 'Building2'],
  [/pháp lý|sổ|giấy tờ/i, 'FileCheck2'], [/giá|tỷ|triệu/i, 'BadgeDollarSign'], [/diện tích|m2|m²/i, 'Maximize2'], [/hướng/i, 'Compass'],
  [/phòng ngủ|ngủ/i, 'BedDouble'], [/wc|vệ sinh|tắm/i, 'Bath'], [/tiện ích|gần/i, 'MapPin'], [/view|hồ|sông/i, 'Waves'],
];
const iconOf = (it: Item) => it.icon || AUTO.find(([re]) => re.test(`${it.label || ''} ${it.value}`))?.[1] || 'Sparkles';

export const TheNha: React.FC<{e: TheNhaEl; dur: number}> = ({e, dur}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = f / fps, T = dur / fps;
  const items = (e.items || []).slice(0, 6);
  const ACC = e.accent || '#3B82F6';
  const W = FR.w;
  const y0 = e.y ?? 300;
  const cardH = items.length > 4 ? 150 : 172, gap = 26;
  const colH = Math.max(640, items.length * (cardH + gap) - gap);
  const imgK = outBack(pr(t, 0.1, 0.6));
  const step = Math.min(0.55, (T * 0.55) / Math.max(1, items.length));
  const out = 1 - pr(t, T - 0.3, 0.3);
  const glow = 0.6 + 0.4 * Math.sin(t * 2.4);
  return (
    <AbsoluteFill style={{opacity: out, ...(e.bg === false ? {} : {background: 'radial-gradient(ellipse 90% 60% at 30% 35%, #1B3A8C 0%, #0C1C4A 45%, #050B1F 100%)'})}}>
      {e.bg !== false && (
        <AbsoluteFill style={{backgroundImage: 'radial-gradient(rgba(255,255,255,.07) 1.5px, transparent 1.5px)', backgroundSize: '34px 34px', opacity: 0.6}} />
      )}
      {e.title ? (
        <div style={{position: 'absolute', left: 60, right: 60, top: y0 - 130, fontFamily: HEAD, fontWeight: 900, fontSize: 64, color: '#fff', lineHeight: 1.12, letterSpacing: 1,
          opacity: pr(t, 0, 0.4), transform: `translateY(${(1 - outCubic(pr(t, 0, 0.5))) * 30}px)`, textShadow: '0 6px 24px rgba(0,0,0,.5)'}}>{e.title}</div>
      ) : null}
      {/* ảnh căn nhà */}
      <div style={{position: 'absolute', left: 56, top: y0, width: 400, height: colH, transform: `translateY(${(1 - imgK) * 80}px) scale(${0.9 + 0.1 * imgK})`, opacity: Math.min(1, imgK * 1.3),
        borderRadius: 30, padding: 10, boxSizing: 'border-box', background: 'linear-gradient(170deg, rgba(120,170,255,.75), rgba(40,90,220,.35))',
        boxShadow: `0 0 ${40 * glow}px rgba(80,140,255,${0.65 * glow}), 0 30px 60px rgba(0,0,0,.5)`}}>
        {e.img ? <Img src={mediaSrc(e.img)} style={{width: '100%', height: '100%', objectFit: 'cover', borderRadius: 22, display: 'block'}} />
          : <div style={{width: '100%', height: '100%', borderRadius: 22, background: '#0F1E4D'}} />}
      </div>
      {/* thẻ thông tin */}
      {items.map((it, i) => {
        const k = outBack(pr(t, 0.45 + i * step, 0.5));
        if (k <= 0.005) return null;
        const Ic = (Icons as any)[iconOf(it)];
        const top = y0 + i * (cardH + gap) + (colH - (items.length * (cardH + gap) - gap)) / 2;
        return (
          <div key={i} style={{position: 'absolute', left: 486, width: W - 486 - 46, top, height: cardH, transform: `translateX(${(1 - k) * 260}px)`, opacity: Math.min(1, k * 1.4),
            borderRadius: 24, boxSizing: 'border-box', padding: '0 26px', display: 'flex', alignItems: 'center', gap: 22,
            background: `linear-gradient(135deg, ${ACC}EE, #1E3A8AEE)`, border: '2px solid rgba(160,200,255,.65)', boxShadow: '0 16px 40px rgba(0,0,0,.45), inset 0 1px 0 rgba(255,255,255,.35)'}}>
            <div style={{width: 84, height: 84, flex: 'none', borderRadius: 20, background: 'rgba(255,255,255,.16)', border: '2px solid rgba(255,255,255,.35)', display: 'grid', placeItems: 'center', fontSize: 46}}>
              {Ic ? <Ic size={46} color="#fff" strokeWidth={2.2} /> : it.icon}
            </div>
            <div style={{minWidth: 0}}>
              {it.label ? <div style={{fontFamily: BODY, fontWeight: 600, fontSize: 30, color: 'rgba(225,235,255,.85)', lineHeight: 1.25}}>{it.label}</div> : null}
              <div style={{fontFamily: HEAD, fontWeight: 800, fontSize: it.value.length > 16 ? 29 : it.value.length > 12 ? 34 : 42, color: '#fff', lineHeight: 1.18, textTransform: 'uppercase'}}>{it.value}</div>
            </div>
          </div>
        );
      })}
      {e.price ? (() => {
        const k = outBack(pr(t, 0.45 + items.length * step + 0.1, 0.5));
        return k > 0.005 ? (
          <div style={{position: 'absolute', left: 56, right: 46, top: y0 + colH + 50, height: 150, borderRadius: 28, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 24,
            transform: `scale(${k})`, background: 'linear-gradient(180deg,#FFE08A,#E8B53A)', boxShadow: '0 20px 50px rgba(0,0,0,.45)'}}>
            <span style={{fontFamily: BODY, fontWeight: 700, fontSize: 40, color: '#4A3200'}}>Giá</span>
            <span style={{fontFamily: HEAD, fontWeight: 900, fontSize: 84, color: '#2A1C00'}}>{e.price}</span>
          </div>
        ) : null;
      })() : null}
    </AbsoluteFill>
  );
};
