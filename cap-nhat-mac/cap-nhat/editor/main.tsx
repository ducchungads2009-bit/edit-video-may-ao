/* Trình chỉnh sửa timeline cho Video Tool — xem trước bằng chính EditPlan (giống hệt bản xuất). */
import React, {useCallback, useEffect, useMemo, useRef, useState} from 'react';
import {createRoot} from 'react-dom/client';
import {Player as RPlayer, PlayerRef, Thumbnail} from '@remotion/player';
import * as Icons from 'lucide-react';
import {EditPlan, ElPreview, joinType, nativeAnim, sfxEvents, joinSounds, colorFilter} from '../remotion/src/EditPlan';
import * as PR from './presets';
import {CanvasEdit, ArrangeBar, groupEls, ungroupEls, shiftEls, patchEls, resetXf, setNow, upsertKf, hasKf, CV} from './canvas';
import {fmtOf, FORMATS, FR} from '../remotion/src/frame';
import {kfAt} from '../remotion/src/EditPlan';
import {PREVIEW_AUDIO} from '../remotion/src/EditPlan';
/* cửa sổ app Mac = WebKit: âm lượng thẻ <audio> không đổi khi kéo thanh -> chỉnh bằng Web Audio (GainNode).
   Chromium / Edge giữ cách cũ. Thử ép bật / tắt: localStorage.nhmWebAudio = '1' / '0' */
try {
  const ua = navigator.userAgent, ep = localStorage.getItem('nhmWebAudio');
  PREVIEW_AUDIO.webAudio = ep === '1' || (ep !== '0' && /AppleWebKit/.test(ua) && !/Chrome|Chromium|Edg\//.test(ua));
} catch (e) {}
import * as L from './logic';
import {FONTS, fontCss} from '../remotion/src/fonts';
import './editor.css';

const Player = RPlayer as any;
const FPS = L.FPS;
const NAME = decodeURIComponent(location.pathname.split('/').filter(Boolean).pop() || '');
const ENC = encodeURIComponent(NAME);
let VER = Date.now(); // đổi mỗi lần nạp lại dự án -> trình duyệt không dùng video/ảnh cũ trong bộ nhớ
const fileUrl = (rel: string) => `/file/${ENC}/${rel.split('/').map(encodeURIComponent).join('/')}?v=${VER}`;
// quay lại trang bằng nút Back/Forward: nạp lại cho chắc là bản mới nhất
window.addEventListener('pageshow', (e) => {
  if ((e as PageTransitionEvent).persisted) location.reload();
});
async function api(url: string, body?: any) {
  const r = await fetch(url, body === undefined ? {} : {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}
function upload(path: string, file: File, onp?: (x: number) => void) {
  return new Promise<void>((ok, err) => {
    const x = new XMLHttpRequest();
    x.open('POST', `/api/video/${ENC}/upload?path=${encodeURIComponent(path)}`);
    x.upload.onprogress = (e) => onp && onp(e.loaded / e.total);
    x.onload = () => (x.status < 300 ? ok() : err(new Error(x.responseText)));
    x.onerror = () => err(new Error('Lỗi tải lên'));
    x.send(file);
  });
}

const TYPE_NAME: Record<string, string> = {
  text: 'Chữ', chip: 'Nhãn icon', priceHook: 'Thẻ giá', rangeCard: 'Thẻ số', bigQuestion: 'Chữ lớn', checklist: 'Checklist',
  cta: 'Nút kêu gọi', broll: 'Cảnh trám', pip: 'Khung nổi', audio: 'Âm thanh', dayBadge: 'Nhãn ngày', zoom: 'Zoom', sticker: 'Nhãn dán', sfx: 'Hiệu ứng âm', fx: 'Hiệu ứng hình', map: 'Bản đồ',
  presenter: 'Người nói', phrase: 'Cụm chữ 3 tầng', counter: 'Số đếm lên', stamp: 'Dấu ✕ / ✓', tabs: 'Tab so sánh', tiles: 'Ô số 1·2·3', note: 'Giấy vở', bubble: 'Bong bóng hỏi', spark: 'Sao lấp lánh', chart: 'Biểu đồ',
  beatFrames: 'Khung nhịp', beatStrips: 'Dải chéo nhịp', solid: 'Màn màu', bars: 'Viền phim',
  overlay: 'Lớp hiệu ứng', shape: 'Hình vẽ ra', text3d: 'Chữ 3D', text3dPro: 'Chữ 3D thật', photo3d: 'Ảnh bay 3D', object3d: 'Vật thể 3D', screen3d: 'Màn hình 3D', card3d: 'Ảnh 3D', scene: 'Cảnh dựng sẵn', orbit: 'Vòng quay quanh người', mapTour: 'Bản đồ vệ tinh',
  canhAI: 'Cảnh AI', blenderFx: 'Hiệu ứng Blender', hieuUng: 'Hiệu ứng quanh người', luoiLoang: 'Lưới mực loang', mapBds: 'Bản đồ BĐS', theNha: 'Thẻ căn nhà',
};
const TYPE_ICON: Record<string, string> = {
  text: 'Type', chip: 'Tag', priceHook: 'BadgeDollarSign', rangeCard: 'Hash', bigQuestion: 'CircleHelp', checklist: 'ListChecks',
  cta: 'MousePointerClick', broll: 'Film', pip: 'PictureInPicture2', audio: 'Music', dayBadge: 'CalendarDays', zoom: 'ZoomIn', sticker: 'Smile', sfx: 'AudioWaveform', fx: 'Wand', map: 'Map',
  presenter: 'PictureInPicture', phrase: 'Heading', counter: 'Hash', stamp: 'CircleX', tabs: 'ToggleRight', tiles: 'LayoutGrid', note: 'NotebookPen', bubble: 'MessageCircleQuestion', spark: 'Sparkles', chart: 'ChartColumn',
  beatFrames: 'Columns3', beatStrips: 'Slash', solid: 'Square', bars: 'RectangleHorizontal',
  overlay: 'SunMedium', shape: 'MoveUpRight', text3d: 'Box', text3dPro: 'Boxes', photo3d: 'GalleryHorizontalEnd', object3d: 'MapPinned', screen3d: 'MonitorPlay', card3d: 'Rotate3d', scene: 'LayoutTemplate', orbit: 'Orbit', mapTour: 'Satellite',
  canhAI: 'WandSparkles', blenderFx: 'Sparkles', hieuUng: 'ScanFace', luoiLoang: 'LayoutGrid', mapBds: 'MapPinned', theNha: 'House',
};
const TYPE_COLOR: Record<string, string> = {
  text: '#b8732e', chip: '#a8672b', priceHook: '#b5852a', rangeCard: '#a5642a', bigQuestion: '#b5522f', checklist: '#8c7a2c',
  cta: '#b0422e', broll: '#2b6d88', pip: '#2a7878', audio: '#2a7a5c', dayBadge: '#5f5f68', zoom: '#7449b8', sticker: '#b08f2a', sfx: '#8a3ca6', fx: '#5b3fb5', map: '#2f7a4f',
  presenter: '#3d5a99', phrase: '#1f6fb5', counter: '#2366a8', stamp: '#b8323a', tabs: '#2f6aa0', tiles: '#2a74a8', note: '#7a6a3a', bubble: '#3f86b8', spark: '#9a8a2a', chart: '#1d7a8c',
  beatFrames: '#2a6a8f', beatStrips: '#2f5f8a', solid: '#3a3a44', bars: '#3a3a44',
  overlay: '#c0702a', shape: '#c9a227', text3d: '#a0662a', text3dPro: '#b8860b', photo3d: '#2a7f8a', object3d: '#c0392b', screen3d: '#1f8fb5', card3d: '#2a6f9a', scene: '#1f5fa0', orbit: '#2a6f9a', mapTour: '#2f7a4f',
  canhAI: '#6d4fc4', blenderFx: '#c0751f', hieuUng: '#b5487a', luoiLoang: '#a8862a', mapBds: '#2f7a4f', theNha: '#2f6aa0',
};
const FONT_OPTS: [string, string][] = [['', 'Theo phong cách'], ...FONTS.map((f): [string, string] => [f.family, `${f.family} · ${f.note}`])];
const EMOJIS = ['🔥', '👉', '👇', '⭐', '✅', '❌', '💰', '🏠', '❤️', '😱', '😂', '👍', '🎉', '⚡', '💯', '📍', '📈', '🤔', '👀', '🚀'];
const ICON_LIST = ['Sparkles', 'FileCheck', 'Trees', 'Ruler', 'Tag', 'Building2', 'MapPin', 'Images', 'House', 'BedDouble', 'Bath', 'Car', 'Sofa', 'Sun',
  'Wifi', 'ShieldCheck', 'Phone', 'MessageCircle', 'UserPlus', 'Key', 'Wallet', 'TrendingUp', 'TrendingDown', 'School', 'Hospital', 'ShoppingCart',
  'Globe', 'Star', 'Heart', 'Clock', 'Calendar', 'CircleCheck', 'Gift', 'Flame', 'Zap', 'Eye', 'ThumbsUp', 'Users', 'DollarSign', 'Percent', 'Award',
  'Camera', 'Video', 'Play', 'Bell', 'Megaphone', 'Rocket', 'Target', 'Trophy', 'Smartphone', 'Store', 'Landmark', 'Waves', 'Dumbbell', 'Baby',
  'Plane', 'Train', 'Bus', 'Coffee', 'Utensils', 'Lightbulb', 'Info', 'CircleAlert', 'BadgeCheck', 'Crown', 'Handshake', 'PiggyBank', 'ChartLine', 'Check'];
const PRESETS: [string, any][] = [
  ['Gốc', {}],
  ['Sáng rõ', {brightness: 110, contrast: 108, saturation: 110}],
  ['Ấm áp', {brightness: 104, contrast: 105, saturation: 112, warmth: 35}],
  ['Mát lạnh', {brightness: 103, contrast: 108, saturation: 95, warmth: -30}],
  ['Rực rỡ', {brightness: 105, contrast: 112, saturation: 140}],
  ['Điện ảnh', {brightness: 96, contrast: 118, saturation: 88, warmth: 12, vignette: 45}],
  ['Đen trắng', {saturation: 0, contrast: 115}],
  ['Trong trẻo (Hàn)', {brightness: 108, contrast: 96, saturation: 92, warmth: -8, fade: 18}],
  ['Nắng vàng', {brightness: 106, contrast: 106, saturation: 115, warmth: 45, tint: '#FFB347', tintAmount: 12}],
  ['Cổ điển', {brightness: 98, contrast: 104, saturation: 80, sepia: 28, fade: 25, vignette: 35}],
  ['Phim (matte)', {brightness: 100, contrast: 110, saturation: 90, fade: 35, warmth: 8}],
  ['Tối sang', {brightness: 90, contrast: 122, saturation: 85, vignette: 55}],
  ['Pastel', {brightness: 110, contrast: 90, saturation: 85, fade: 30, tint: '#FFC0CB', tintAmount: 10}],
  ['Nhà sáng sủa', {brightness: 112, contrast: 104, saturation: 108, warmth: 10}],
  ['Xanh mát (teal)', {brightness: 100, contrast: 112, saturation: 105, hue: -8, tint: '#1FA2A6', tintAmount: 10}],
];
/* ĐỘ DÀI FILE video/âm thanh (đọc metadata 1 lần, nhớ lại) — dùng để cắt đoạn khối video trám / khung nổi / âm thanh */
const MDUR = new Map<string, number>();
const MDUR_SUB = new Set<() => void>();
const isAV = (p?: string) => !!p && /\.(mp4|mov|m4v|webm|mkv|avi|mp3|wav|m4a|aac|ogg|flac|opus)$/i.test(p.split('?')[0]);
const loadDur = (src?: string) => {
  if (!src || !isAV(src) || MDUR.has(src)) return;
  MDUR.set(src, 0);
  const m = document.createElement(/\.(mp3|wav|m4a|aac|ogg|flac|opus)$/i.test(src) ? 'audio' : 'video');
  m.preload = 'metadata';
  m.onloadedmetadata = () => { const d = m.duration; if (isFinite(d) && d > 0) { MDUR.set(src, d); MDUR_SUB.forEach((f) => f()); } m.removeAttribute('src'); m.load(); };
  m.src = fileUrl(src);
};
function useDur(src?: string) {
  const [, tick] = useState(0);
  useEffect(() => { const f = () => tick((x) => x + 1); MDUR_SUB.add(f); loadDur(src); return () => { MDUR_SUB.delete(f); }; }, [src]);
  return (src && MDUR.get(src)) || 0;
}
/* khối có file video/âm thanh -> cắt được đoạn (from = giây bắt đầu trong file) */
const TRIM_TYPES = new Set(['broll', 'pip', 'card3d', 'audio']);
const trimable = (e: any) => e && TRIM_TYPES.has(e.type) && isAV(e.src);
/* thanh chọn ĐOẠN LẤY trong file: kéo 2 mép = điểm vào / ra, kéo giữa = trượt đoạn (giữ độ dài), có hình xem trước */
function TrimBar({el, i, ctx}: any) {
  const D = useDur(el.src), barRef = useRef<HTMLDivElement>(null), vref = useRef<HTMLVideoElement>(null);
  const [peek, setPeek] = useState<number | null>(null);
  const rate = el.rate && el.rate > 0 ? el.rate : 1, len = (el.end - el.start) * rate, f0 = el.from || 0;
  const isVid = !/\.(mp3|wav|m4a|aac|ogg|flac|opus)$/i.test(el.src);
  useEffect(() => { if (vref.current && peek != null) try { vref.current.currentTime = peek; } catch { /* */ } }, [peek]);
  if (!D) return <div className="muted" style={{fontSize: 12}}>Đang đọc độ dài file…</div>;
  const a = Math.min(f0, D), b = Math.min(D, f0 + len);
  const drag = (ev: React.PointerEvent, mode: 'l' | 'r' | 'm') => {
    ev.preventDefault(); ev.stopPropagation();
    const box = barRef.current!.getBoundingClientRect(), x0 = ev.clientX, pps = box.width / D, A = a, B = b;
    let last: any = null;
    const mv = (e: PointerEvent) => {
      const d = (e.clientX - x0) / pps;
      let na = A, nb = B;
      if (mode === 'm') { const w = B - A; na = Math.max(0, Math.min(D - w, A + d)); nb = na + w; }
      else if (mode === 'l') na = Math.max(0, Math.min(B - 0.2, A + d));
      else nb = Math.min(D, Math.max(A + 0.2, B + d));
      setPeek(mode === 'r' ? nb : na);
      // điểm vào đổi -> giữ nguyên mốc bắt đầu khối trên timeline, độ dài khối = độ dài đoạn lấy
      last = {from: na > 0.005 ? L.r2(na) : undefined, end: L.r2(el.start + (nb - na) / rate)};
      ctx.setEl(i, last, 'trim' + i);
    };
    const up = () => { window.removeEventListener('pointermove', mv); window.removeEventListener('pointerup', up); setPeek(null); };
    window.addEventListener('pointermove', mv); window.addEventListener('pointerup', up);
  };
  const pct = (x: number) => (x / D) * 100 + '%';
  return (
    <div className="trimbar">
      <div className="tb-bar" ref={barRef}>
        <div className="tb-sel" style={{left: pct(a), width: `calc(${pct(b)} - ${pct(a)})`}} onPointerDown={(e) => drag(e, 'm')} title="Kéo để trượt đoạn lấy (giữ độ dài)">
          <span className="tb-h l" onPointerDown={(e) => drag(e, 'l')} title="Điểm bắt đầu lấy" />
          <span className="tb-h r" onPointerDown={(e) => drag(e, 'r')} title="Điểm kết thúc lấy" />
        </div>
      </div>
      <div className="tb-info">Lấy <b>{fmt(a)}</b> → <b>{fmt(b)}</b> ({(b - a).toFixed(1)}s) trong file dài {fmt(D)}{el.loop ? ' · lặp lại khi hết' : ''}</div>
      <div className="row" style={{gap: 8, alignItems: 'center', fontSize: 12}}>
        <span className="muted">Từ giây</span><Num value={L.r2(a)} onChange={(x: number) => ctx.setEl(i, {from: Math.max(0, Math.min(D - 0.2, x)) || undefined})} />
        <span className="muted">đến</span><Num value={L.r2(b)} onChange={(x: number) => { const nb = Math.max(a + 0.2, Math.min(D, x)); ctx.setEl(i, {end: L.r2(el.start + (nb - a) / rate)}); }} />
        <button className="sm ghost" title="Lấy cả file" onClick={() => ctx.setEl(i, {from: undefined, end: L.r2(el.start + D / rate)})}>Cả file</button>
      </div>
      {isVid && peek != null && <video ref={vref} className="tb-peek" src={fileUrl(el.src)} muted preload="auto" />}
    </div>
  );
}
const fmt = (t: number) => {
  const m = Math.floor(t / 60), s = t - m * 60;
  return `${String(m).padStart(2, '0')}:${s.toFixed(1).padStart(4, '0')}`;
};
const elLabel = (e: any) =>
  (e.type === 'sticker' ? e.icon : '') ||
  (e.type === 'zoom' ? `${(L.ZOOM_STYLES.find((z) => z[0] === (e.style || 'punch')) || ['', ''])[1]} ${Math.round((e.scale || 1.2) * 100)}%` : '') ||
  (e.type === 'presenter' ? '👤 ' + ((L.PRES_MODES.find((m) => m[0] === (e.mode || 'card')) || ['', ''])[1]) : '') ||
  (e.type === 'counter' ? (e.prefix || '') + (e.to ?? '') + (e.suffix ? ' ' + e.suffix : '') : '') ||
  (e.type === 'phrase' ? String(e.big || '').replace(/\*\*|__/g, '') : '') ||
  (e.type === 'chart' ? '📊 ' + (e.title || '') : '') ||
  (e.type === 'overlay' ? '✺ ' + ((L.OVERLAY_KINDS.find((k) => k[0] === (e.kind || 'lightleak')) || ['', e.kind])[1]) : '') ||
  (e.type === 'shape' ? '✎ ' + ((L.SHAPE_KINDS.find((k) => k[0] === (e.kind || 'arrow')) || ['', e.kind])[1]) + (e.text ? ': ' + e.text : '') + (e.trackPts ? ' 📍' : '') : '') ||
  (e.type === 'canhAI' ? '✦ ' + (e.data?.kieu || String(e.canh || '').split('/').filter(Boolean).pop() || 'Cảnh AI') : '') ||
  (e.type === 'blenderFx' ? '❖ ' + (String(e.fx || '').split('/').filter(Boolean).pop() || 'Blender') : '') ||
  (e.type === 'hieuUng' ? '◎ ' + ({frameBreak: 'Bước ra khỏi khung', digitalZoom: 'Zoom kỹ thuật số', uiWorld: 'Thế giới giao diện', textBehind: 'Chữ sau người'} as any)[e.kind || ''] + (e.text ? ': ' + e.text : '') : '') ||
  (e.type === 'mapBds' ? '🗺 ' + (e.places?.[0]?.name || 'Bản đồ BĐS') : '') ||
  (e.type === 'luoiLoang' ? '▦ ' + (e.lines?.[0]?.text || `${(e.cells || []).length} ô`) : '') ||
  (e.type === 'scene' ? '▦ ' + ((L.SCENE_KINDS.find((k) => k[0] === (e.kind || 'intro')) || ['', e.kind])[1]) + (e.title ? ': ' + e.title : '') : '') ||
  e.text || e.price || e.title || e.value || e.label || (Array.isArray(e.items) && e.items.length ? e.items.map((x: any) => (typeof x === 'string' ? x : x.text)).join(' · ') : '') || (e.src ? e.src.split('/').pop() : '') || (e.type === 'dayBadge' ? `NGÀY ${e.day}/${e.total}` : '');
/* hộp nhập chữ thay cho prompt() (cửa sổ app không hỗ trợ prompt) */
const askText = (msg: string, def = ''): Promise<string | null> =>
  new Promise((res) => {
    const w = document.createElement('div');
    w.className = 'modal';
    w.style.zIndex = '9999';
    w.innerHTML = '<div class="box" style="max-width:520px"><p style="margin:0 0 10px;font-weight:600"></p><input style="width:100%"><div style="display:flex;justify-content:flex-end;gap:8px;margin-top:14px"><button class="no">Hủy</button><button class="pri ok">OK</button></div></div>';
    (w.querySelector('p') as HTMLElement).textContent = msg;
    const i = w.querySelector('input') as HTMLInputElement;
    i.value = def;
    document.body.appendChild(w);
    setTimeout(() => (i.focus(), i.select()), 30);
    const done = (v: string | null) => (w.remove(), res(v));
    (w.querySelector('.ok') as HTMLElement).onclick = () => done(i.value);
    (w.querySelector('.no') as HTMLElement).onclick = () => done(null);
    i.onkeydown = (e) => (e.key === 'Enter' ? done(i.value) : e.key === 'Escape' ? done(null) : 0);
  });
const Ic: React.FC<{n: string; s?: number}> = ({n, s = 16}) => {
  const C = (Icons as any)[n] || Icons.Square;
  return <C size={s} />;
};

type Sel = {kind: 'el' | 'seg' | 'cap' | 'sfx'; i: number} | {kind: 'jsfx'; q: number} | {kind: 'music'} | null;

/* ================= ô nhập ================= */
const Fld: React.FC<{label: string; children: any; row?: boolean}> = ({label, children, row}) => (
  <label className={'fld' + (row ? ' row' : '')}>
    <span>{label}</span>
    {children}
  </label>
);
function Num({value, onChange, step = 0.1, min, max}: any) {
  const [v, setV] = useState(value == null ? '' : String(value));
  useEffect(() => setV(value == null ? '' : String(value)), [value]);
  const done = () => {
    const n = parseFloat(String(v).replace(',', '.'));
    if (!isNaN(n) && n !== value) onChange(n);
    else setV(value == null ? '' : String(value));
  };
  return <input type="number" step={step} min={min} max={max} value={v} onChange={(e) => setV(e.target.value)} onBlur={done} onKeyDown={(e) => e.key === 'Enter' && (e.target as any).blur()} />;
}
const Txt = ({value, onChange, area, placeholder}: any) =>
  area ? (
    <textarea rows={3} value={value ?? ''} placeholder={placeholder} onChange={(e) => onChange(e.target.value)} />
  ) : (
    <input value={value ?? ''} placeholder={placeholder} onChange={(e) => onChange(e.target.value)} />
  );
/* ô sửa dữ liệu JSON (khối phức tạp: dữ liệu cảnh AI, các ô, địa điểm…): sửa xong bấm ra ngoài mới nhận; sai cú pháp thì viền đỏ, không ghi */
function JsonTxt({value, onChange}: any) {
  const show = (x: any) => (x === undefined ? '' : JSON.stringify(x, null, 1));
  const [s, setS] = useState(show(value));
  const [bad, setBad] = useState(false);
  const last = useRef(show(value));
  useEffect(() => { const n = show(value); if (n !== last.current) { last.current = n; setS(n); setBad(false); } }, [value]);
  const done = () => {
    if (s.trim() === '') { setBad(false); last.current = ''; onChange(undefined); return; }
    try { const x = JSON.parse(s); setBad(false); last.current = show(x); onChange(x); } catch { setBad(true); }
  };
  return <textarea rows={6} spellCheck={false} value={s} onChange={(e) => setS(e.target.value)} onBlur={done}
    style={{fontFamily: 'ui-monospace, Menlo, monospace', fontSize: 11, ...(bad ? {borderColor: '#e5484d'} : {})}} title={bad ? 'Sai cú pháp JSON — chưa ghi' : ''} />;
}
/* thanh trượt + ô số: bấm vào số để gõ giá trị, Enter (hoặc bấm ra ngoài) là nhận; ↑ ↓ để tăng / giảm 1 bước (Shift: ×10) */
const Slide = ({value, min, max, step = 1, onChange, show}: any) => {
  const [txt, setTxt] = useState<string | null>(null);
  const commit = () => {
    if (txt === null) return;
    const m = txt.replace(',', '.').match(/-?\d+(\.\d+)?/);
    setTxt(null);
    if (!m) return;
    const v = Math.max(min, Math.min(max, parseFloat(m[0])));
    if (Number.isFinite(v) && v !== value) onChange(v);
  };
  return (
    <div className="slide">
      <input type="range" min={min} max={max} step={step} value={value} onChange={(e) => onChange(parseFloat(e.target.value))} />
      <input className="sval" value={txt ?? (show ? show(value) : String(value))} title="Gõ số rồi Enter — ↑ ↓ để chỉnh từng bước (Shift: ×10)"
        onFocus={(e) => { setTxt(String(value)); setTimeout(() => e.target.select(), 0); }}
        onChange={(e) => setTxt(e.target.value)}
        onBlur={commit}
        onKeyDown={(e) => {
          e.stopPropagation();
          if (e.key === 'Enter') { commit(); (e.target as HTMLInputElement).blur(); }
          else if (e.key === 'Escape') { setTxt(null); (e.target as HTMLInputElement).blur(); }
          else if (e.key === 'ArrowUp' || e.key === 'ArrowDown') {
            e.preventDefault();
            const d = (e.key === 'ArrowUp' ? 1 : -1) * step * (e.shiftKey ? 10 : 1);
            const base = parseFloat((txt ?? String(value)).replace(',', '.')) || value;
            const v = Math.max(min, Math.min(max, Math.round((base + d) / step) * step));
            setTxt(String(v));
            onChange(v);
          }
        }} />
    </div>
  );
};
const Sel = ({value, onChange, opts}: any) => (
  <select value={value ?? ''} onChange={(e) => onChange(e.target.value)}>
    {opts.map(([v, l]: any) => (
      <option key={v} value={v}>
        {l}
      </option>
    ))}
  </select>
);

/* ================= ứng dụng ================= */
function App() {
  const [data, setData] = useState<any>(null);
  const [err, setErr] = useState('');
  const [plan, setPlanRaw] = useState<any>(null);
  const planRef = useRef<any>(null);
  planRef.current = plan;
  const undo = useRef<any[]>([]), redo = useRef<any[]>([]), lastKey = useRef<any>(null);
  const [saved, setSaved] = useState(true);
  const [cutting, setCutting] = useState<any>(null); // tách người khỏi nền đang chạy
  const [sel, setSelRaw] = useState<Sel>(null);
  const [picks, setPicks] = useState<number[]>([]); // chọn nhiều khối (Shift + bấm trên khung hình / timeline)
  // chọn nhiều KHÁC hàng ngoài khối đồ hoạ: đoạn video (seg), câu phụ đề sửa tay (cap), tiếng hiệu ứng gắn với khối (sfx = chỉ số khối)
  const [xsel, setXsel] = useState<{seg: number[]; cap: number[]; sfx: number[]}>({seg: [], cap: [], sfx: []});
  const setSel = (s: Sel) => {
    setSelRaw(s);
    setPicks([]);
    setXsel({seg: [], cap: [], sfx: []});
  };
  const canvasApi = useRef<any>({});
  const stopAt = useRef<number | null>(null); // xem thử hiệu ứng: tự dừng ở giây này
  const [rate, setRate] = useState(1);
  const [xfScope, setXfScope] = useState<'all' | 'seg'>('all'); // khung hình video chính: sửa cho cả video / riêng đoạn
  const [frame, setFrame] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [muted, setMuted] = useState(false);
  const [cleanSrc, setCleanSrc] = useState<string | null>(null);
  const [cleaning, setCleaning] = useState(false);
  const [tab, setTab] = useState(new URLSearchParams(location.search).get('tab') || 'media');
  const [thoTabSet, setThoTabSet] = useState(false);
  const [toast, setToastS] = useState('');
  const [exp, setExp] = useState<any>(null);
  const [cover, setCover] = useState<any>(null);
  const [, force] = useState(0);
  const player = useRef<PlayerRef>(null);
  const toastT = useRef<any>(null);
  const say = (m: string) => {
    setToastS(m);
    clearTimeout(toastT.current);
    toastT.current = setTimeout(() => setToastS(''), 2600);
  };

  const stampRef = useRef<any>(null); // mốc file lúc nạp — so với đĩa để biết Claude vừa sửa / dựng lại
  const [ext, setExt] = useState<any>(null); // plan.json đổi bên ngoài trong lúc mình đang có chỗ chưa lưu
  const ignoreRef = useRef<any>(null); // mốc bản Claude mà người dùng chọn "giữ bản của mình" -> không hỏi lại cho bản đó
  const cleanAudio = (pl: any) => {
    const a = pl?.audio;
    if (a && (a.denoise || a.normalize || a.voice || a.vocals)) api(`/api/video/${ENC}/audio-clean`, a).then((r) => setCleanSrc(r.src)).catch(() => {});
    else setCleanSrc(null);
  };
  useEffect(() => {
    api(`/api/video/${ENC}/editor`)
      .then((d) => {
        stampRef.current = d.stamp;
        setData(d);
        setPlanRaw(d.plan);
        cleanAudio(d.plan);
        if (d.info?.tho && !thoTabSet) {
          setTab('rough');
          setThoTabSet(true);
        }
      })
      .catch((e) => setErr(e.message));
  }, []);
  /** nạp lại toàn bộ dự án từ đĩa (bản Claude vừa sửa); bản đang xem đưa vào hoàn tác để quay lại được */
  const reloadAll = async (msg = 'Đã nạp bản mới nhất (Ctrl+Z để quay lại bản trước)') => {
    const d = await api(`/api/video/${ENC}/editor`);
    VER = Date.now();
    if (planRef.current) {
      undo.current.push(planRef.current);
      redo.current = [];
    }
    stampRef.current = d.stamp;
    planRef.current = d.plan;
    setData(d);
    setPlanRaw(d.plan);
    setSaved(true);
    setExt(null);
    ignoreRef.current = null;
    cleanAudio(d.plan);
    say(msg);
  };
  /* ---- tự nhận ra khi Claude sửa plan / dựng lại (lần 2, 3...) trong lúc trình chỉnh sửa đang mở ---- */
  const savedRef = useRef(true);
  savedRef.current = saved;
  useEffect(() => {
    let busy = false;
    const tick = async () => {
      if (busy || document.hidden || !stampRef.current) return;
      busy = true;
      try {
        const s = await api(`/api/video/${ENC}/stamp`);
        const o = stampRef.current;
        const ig = ignoreRef.current;
        const changed = (s.plan !== o.plan && !(ig && ig.plan === s.plan)) || (s.src !== o.src && !(ig && ig.src === s.src));
        if (changed) {
          if (savedRef.current) await reloadAll('Claude vừa sửa xong — đã nạp bản mới (Ctrl+Z để quay lại bản trước)');
          else setExt(s);
        } else if (s.final !== o.final || s.assets !== o.assets) {
          stampRef.current = {...o, final: s.final, assets: s.assets};
          VER = Date.now();
          await reloadAssets();
        }
      } catch {
        /* giao diện tắt tạm — bỏ qua */
      }
      busy = false;
    };
    const id = setInterval(tick, 3000);
    const vis = () => !document.hidden && tick();
    document.addEventListener('visibilitychange', vis);
    window.addEventListener('focus', vis);
    return () => {
      clearInterval(id);
      document.removeEventListener('visibilitychange', vis);
      window.removeEventListener('focus', vis);
    };
  }, []);
  const reloadAssets = async () => {
    const d = await api(`/api/video/${ENC}/editor`);
    setData((o: any) => ({...o, assets: d.assets, picks: d.picks, final: d.final, finalTime: d.finalTime, personFiles: d.personFiles, faces: d.faces}));
  };

  /* ---- lịch sử thao tác ---- */
  const commit = useCallback((next: any, key?: string) => {
    const prev = planRef.current;
    const val = typeof next === 'function' ? next(prev) : next;
    const now = Date.now();
    const merge = key && lastKey.current && lastKey.current.k === key && now - lastKey.current.t < 1500;
    if (!merge) {
      undo.current.push(prev);
      if (undo.current.length > 300) undo.current.shift();
      redo.current = [];
    }
    lastKey.current = key ? {k: key, t: now} : null;
    planRef.current = val;
    setPlanRaw(val);
    setSaved(false);
  }, []);
  const live = (v: any) => {
    planRef.current = v;
    setPlanRaw(v);
    setSaved(false);
    // hoàn tác / làm lại / xoá làm mất khối đang chọn -> bỏ chọn những gì không còn (tránh trình chỉnh sửa lỗi màn hình đen)
    const nE = (v?.elements || []).length, nC = Array.isArray(v?.captions) ? v.captions.length : 0;
    const nS = v ? L.segsOf(v, data?.info?.durationSec || 1).length : 0;
    const ok = (s: any) => !s || ((s.kind === 'el' || s.kind === 'sfx') ? s.i < nE && !!v.elements[s.i] : s.kind === 'cap' ? s.i < nC : s.kind === 'seg' ? s.i < nS : true);
    setSelRaw((s: any) => (ok(s) ? s : null));
    setPicks((pk) => (pk.some((i) => i >= nE) ? pk.filter((i) => i < nE) : pk));
    setXsel((x) => (x.seg.some((i) => i >= nS) || x.cap.some((i) => i >= nC) || x.sfx.some((i) => i >= nE)
      ? {seg: x.seg.filter((i) => i < nS), cap: x.cap.filter((i) => i < nC), sfx: x.sfx.filter((i) => i < nE)} : x));
  };
  const commitFrom = (before: any, after: any) => {
    undo.current.push(before);
    redo.current = [];
    lastKey.current = null;
    live(after);
  };
  const doUndo = () => {
    if (!undo.current.length) return say('Không còn gì để hoàn tác');
    redo.current.push(planRef.current);
    live(undo.current.pop());
    lastKey.current = null;
  };
  const doRedo = () => {
    if (!redo.current.length) return;
    undo.current.push(planRef.current);
    live(redo.current.pop());
    lastKey.current = null;
  };

  const dur0 = data?.info?.durationSec || 1;
  const props = useMemo(() => (plan && data ? L.planToProps(plan, data, cleanSrc, fileUrl) : null), [plan, data, cleanSrc]);
  // khung hình dự án (9:16 / 4:5 / 1:1 / 16:9): lớp đồ hoạ rộng 1080, cao FH
  const FW = fmtOf(data?.format).w, FH = fmtOf(data?.format).h;
  CV.w = FW;
  CV.h = FH;
  FR.w = FW;
  FR.h = FH;
  const total = props ? props.durationSec : 1;
  const df = Math.max(1, Math.round(total * FPS));
  const t = frame / FPS;
  setNow(t);

  /* ---- tự tách người (chạy nền) cho khúc còn thiếu khi thêm / dời khối "sau người" ---- */
  const autoCut = useRef('');
  useEffect(() => {
    if (!plan || !data || cutting) return;
    const have = new Set(data.personFiles || []);
    const need = [...new Set(L.personPieces(plan, data.info.durationSec).map((x) => x.file))].filter((f) => !have.has(f));
    if (!need.length) return;
    const key = need.join('|');
    if (autoCut.current === key) return; // đã thử bộ này (lỗi) -> chờ người dùng bấm tay
    const id = setTimeout(async () => {
      autoCut.current = key;
      setCutting({pct: 0, auto: true});
      try {
        const o = {...planRef.current};
        Object.keys(o).forEach((k) => k.startsWith('_') && delete o[k]);
        await api(`/api/video/${ENC}/cutout`, {plan: o});
      } catch {
        setCutting(null);
        return;
      }
      const poll = async () => {
        const j = await api('/api/job');
        const mine = j.folder === NAME && j.action === 'tachnguoi';
        if (j.running || (!mine && j.queue)) {
          setCutting({pct: mine && j.prog ? Math.round(j.prog.pct * 100) : 0, eta: mine && j.prog ? j.prog.eta : null, auto: true});
          setTimeout(poll, 1000);
        } else {
          setCutting(null);
          await reloadAssets();
        }
      };
      setTimeout(poll, 800);
    }, 1200);
    return () => clearTimeout(id);
  }, [plan, data, cutting]);

  /* ---- trình phát ---- */
  useEffect(() => {
    const p: any = player.current;
    if (!p) return;
    let raf = 0;
    const fu = (e: any) => {
      cancelAnimationFrame(raf);
      const f = e.detail.frame;
      if (stopAt.current != null && f / FPS >= stopAt.current) {
        stopAt.current = null;
        p.pause();
      }
      const r = L.speedAt(planRef.current, planRef.current && data ? data.info.durationSec : 1, f / FPS);
      raf = requestAnimationFrame(() => {
        setFrame(f);
        const r10 = Math.max(0.1, Math.min(10, r)); // khung xem trước phát tối đa 10× (bản xuất đúng tốc độ)
        setRate((o) => (o === r10 ? o : r10));
      });
    };
    const pl = () => setPlaying(true), pa = () => setPlaying(false);
    p.addEventListener('frameupdate', fu);
    p.addEventListener('seeked', fu);
    p.addEventListener('play', pl);
    p.addEventListener('pause', pa);
    p.addEventListener('ended', pa);
    return () => {
      p.removeEventListener('frameupdate', fu);
      p.removeEventListener('seeked', fu);
      p.removeEventListener('play', pl);
      p.removeEventListener('pause', pa);
      p.removeEventListener('ended', pa);
    };
  }, [!!props]);
  const seek = (sec: number) => {
    const f = Math.max(0, Math.min(df - 1, Math.round(sec * FPS)));
    player.current?.seekTo(f);
    setFrame(f);
  };
  const toggle = () => (player.current?.isPlaying() ? player.current.pause() : player.current?.play());
  /** phát thử đoạn [a, b] rồi tự dừng (xem hiệu ứng vào/ra) */
  const previewRange = (a: number, b: number) => {
    seek(Math.max(0, a));
    stopAt.current = b;
    setTimeout(() => player.current?.play(), 60);
  };
  const selected: number[] = sel?.kind === 'el' ? (picks.includes(sel.i) ? picks : [sel.i]) : [];

  /* ---- sửa nhanh ---- */
  const setEl = (i: number, patch: any, key?: string) =>
    commit(
      (p: any) => ({
        ...p,
        elements: p.elements.map((e: any, k: number) => {
          if (k !== i) return e;
          const n = {...e, ...patch};
          Object.keys(patch).forEach((x) => (patch[x] === undefined || patch[x] === '') && x !== 'text' && x !== 'src' && delete n[x]);
          return n;
        }),
      }),
      key,
    );
  const setP = (patch: any, key?: string) =>
    commit((p: any) => {
      const n = {...p, ...patch};
      Object.keys(patch).forEach((x) => patch[x] === undefined && delete n[x]);
      return n;
    }, key);
  const addEl = (type: string, extra: any = {}, at?: number) => {
    const e = {...L.newElement(type, Math.min(at ?? t, Math.max(0, total - 1)), total), ...extra};
    const i = planRef.current.elements.length;
    commit((p: any) => ({...p, elements: [...p.elements, e]}));
    if (type === 'audio' && e.src && extra.end === undefined) {
      // âm thanh: dài đúng bằng file (dài hơn video thì video tự kéo dài, đứng hình khung cuối)
      const au = new Audio(fileUrl(e.src));
      au.preload = 'metadata';
      au.onloadedmetadata = () => {
        const d = au.duration;
        if (!isFinite(d) || d <= 0) return;
        const cur = planRef.current.elements[i];
        if (cur && cur.src === e.src && Math.abs(cur.start - e.start) < 0.01 && Math.abs(cur.end - e.end) < 0.01) setEl(i, {end: L.r2(e.start + d)});
      };
    }
    setSel({kind: 'el', i});
    if (type !== 'dayBadge' && type !== 'audio' && type !== 'sfx') seek(e.start + Math.min(0.7, (e.end - e.start) / 2)); // nhảy vào giữa để thấy ngay
    return i;
  };
  /* kéo thả file / file thư viện lên timeline hoặc khung xem trước */
  const isAud = (p: string) => /\.(mp3|wav|m4a|aac|ogg|flac|opus)$/i.test(p);
  /* chèn MẪU (1 hoặc nhiều khối, nhiều khối thì gộp nhóm) tại mốc at */
  const insertPreset = (pr: any, at: number) => {
    const base = planRef.current;
    const g = pr.els.length > 1 ? 'p' + Date.now().toString(36) : undefined;
    const at0 = Math.max(0, Math.min(at, total - 0.5));
    const add = pr.els.map((e: any) => {
      const {at: a = 0, dur = pr.dur || 3, ...r} = JSON.parse(JSON.stringify(e));
      const st = L.r2(Math.min(total - 0.3, at0 + a));
      const ne: any = {...r, start: st, end: L.r2(Math.min(total, st + dur)), ...(g ? {group: g} : {})};
      if (Array.isArray(ne.items)) ne.items = ne.items.map((it: any) => (it && typeof it.at === 'number' ? {...it, at: L.r2(it.at + st)} : it));
      return ne;
    }).filter((e: any) => e.end > e.start);
    const n0 = base.elements.length;
    commit((p: any) => ({...p, elements: [...p.elements, ...add]}));
    const idx = add.map((_: any, q: number) => n0 + q);
    setPicks(idx.filter((q: number) => L.isLayerEl({...add[q - n0]})));
    setSelRaw({kind: 'el', i: idx[0]});
    seek(at0 + Math.min(1.2, (add[0]?.end - add[0]?.start) / 2 || 0.5));
    say(`Đã thêm mẫu "${pr.name}" — sửa chữ ở cột phải hoặc bấm đúp vào chữ trên khung hình`);
  };
  const placeAsset = (path: string, at: number, key = 'fill') => {
    if (isAud(path)) return addEl('audio', {src: path}, at);
    return addEl(key === 'gfx' ? 'pip' : 'broll', {src: path}, at);
  };
  const dropFiles = async (ev: React.DragEvent, at: number, key = 'fill') => {
    ev.preventDefault();
    const pre = ev.dataTransfer.getData('text/x-preset');
    if (pre) {
      try { return insertPreset(JSON.parse(pre), at); } catch { return; }
    }
    const asset = ev.dataTransfer.getData('text/x-asset');
    // thả ảnh / video đè lên khung nổi / cảnh trám / ảnh 3D trên khung hình = THAY file, giữ nguyên vùng chọn, xoay, hiệu ứng
    const hitI = key === 'fill' && asset && /\.(jpe?g|png|webp|mp4|mov|m4v|webm)$/i.test(asset) ? canvasApi.current.hitAt?.(ev.clientX, ev.clientY) : null;
    if (hitI != null && ['pip', 'broll', 'card3d'].includes(planRef.current.elements[hitI]?.type)) {
      setEl(hitI, {src: asset, srcOrig: undefined, reverse: undefined, parallax: undefined});
      setSel({kind: 'el', i: hitI});
      return say('Đã thay file cho khối — giữ nguyên vị trí, vùng hiện và hiệu ứng');
    }
    if (asset) return placeAsset(asset, at, key);
    const files = Array.from(ev.dataTransfer.files || []).filter((f) => /^(image|video|audio)\//.test(f.type) || /\.(mp4|mov|m4v|webm|jpg|jpeg|png|webp|mp3|wav|m4a|aac)$/i.test(f.name));
    if (!files.length) return;
    say(`Đang tải ${files.length} file lên…`);
    const paths: string[] = [];
    for (const f of files) {
      const path = 'assets/' + f.name.replace(/[\\/:*?"<>|#]/g, '_');
      await upload(path, f);
      paths.push(path);
    }
    await reloadAssets();
    let x = at;
    for (const pth of paths) {
      placeAsset(pth, x, key);
      x += 3;
    }
    say(`Đã chèn ${paths.length} file`);
  };
  const snapCuts = async () => {
    if (!planRef.current.segments?.length) return say('Chưa có điểm cắt nào (video chưa chia đoạn).');
    try {
      const r = await api(`/api/video/${ENC}/snap`, {plan: planRef.current});
      if (!r.changes.length) return say('Các điểm cắt đã nằm ở chỗ lặng — không cần dời.');
      commit(r.plan);
      say(`Đã dời ${r.changes.length} đoạn tới chỗ lặng gần nhất (hoàn tác được)`);
    } catch (e: any) {
      say(e.message);
    }
  };
  const nMulti = selected.length + xsel.seg.length + xsel.cap.length + xsel.sfx.length;
  const delSel = () => {
    if (!sel && !nMulti) return;
    if (nMulti > 1) {
      // xoá cả nhóm chọn ở nhiều hàng: khối, câu phụ đề, tiếng hiệu ứng, rồi các đoạn video (từ sau ra trước)
      const ids = selected, caps = xsel.cap, sfx = xsel.sfx.filter((q) => !ids.includes(q));
      let pl: any = planRef.current;
      pl = {...pl, elements: pl.elements.map((x: any, q: number) => (sfx.includes(q) ? (({sfx: _a, sfxOff: _b, sfxVolume: _c, ...r}) => r)(x) : x)).filter((_: any, q: number) => !ids.includes(q))};
      if (caps.length && Array.isArray(pl.captions)) pl = {...pl, captions: pl.captions.filter((_: any, q: number) => !caps.includes(q))};
      const sg = [...xsel.seg].sort((a, b) => b - a);
      if (sg.length && !confirm(`Nhóm chọn có ${sg.length} đoạn video ở hàng Video — xoá cả các đoạn đó? (Ctrl+Z để hoàn tác)\nBấm Huỷ = chỉ xoá khối / phụ đề / tiếng.`)) sg.length = 0;
      let nSeg = 0;
      for (const q of sg) {
        if (L.segsOf(pl, dur0).length <= 1) break;
        pl = L.deleteSeg(pl, dur0, q);
        nSeg++;
      }
      commit(pl);
      setSel(null);
      const parts = [ids.length && `${ids.length} khối`, caps.length && `${caps.length} câu phụ đề`, sfx.length && `${sfx.length} tiếng hiệu ứng`, nSeg && `${nSeg} đoạn video`].filter(Boolean);
      say('Đã xoá ' + parts.join(', ') + (nSeg < sg.length ? ' (phải còn ít nhất 1 đoạn video)' : ''));
      return;
    }
    if (!sel) return;
    if (sel.kind === 'el') {
      const ids = selected;
      commit((p: any) => ({...p, elements: p.elements.filter((_: any, k: number) => !ids.includes(k))}));
      setSel(null);
      if (ids.length > 1) say(`Đã xoá ${ids.length} khối`);
    } else if (sel.kind === 'seg') {
      const segs = L.segsOf(planRef.current, dur0);
      if (segs.length <= 1) return say('Phải còn ít nhất 1 đoạn video. Dùng "Tách tại đây" (S) để chia đoạn trước.');
      commit(L.deleteSeg(planRef.current, dur0, sel.i));
      setSel(null);
      say('Đã xoá đoạn video — các khối phía sau tự dời lên');
    } else if (sel.kind === 'cap' && Array.isArray(planRef.current.captions)) {
      commit((p: any) => ({...p, captions: p.captions.filter((_: any, k: number) => k !== sel.i)}));
      setSel(null);
    } else if (sel.kind === 'music') {
      setP({music: undefined});
      setSel(null);
    } else if (sel.kind === 'sfx') {
      const e = planRef.current.elements[sel.i];
      if (e?.type === 'sfx') commit((p: any) => ({...p, elements: p.elements.filter((_: any, k: number) => k !== sel.i)}));
      else setEl(sel.i, {sfx: undefined, sfxOff: undefined, sfxVolume: undefined});
      setSel(null);
      say('Đã gỡ tiếng hiệu ứng');
    } else if (sel.kind === 'jsfx') {
      const j = joinSounds(props as any)[sel.q];
      if (j) setP({joinSfxMap: {...(planRef.current.joinSfxMap || {}), [j.key]: ''}});
      setSel(null);
      say('Đã tắt tiếng ở điểm nối này');
    }
  };
  const dupSel = () => {
    if (sel?.kind !== 'el') return;
    const e = L.clone(planRef.current.elements[sel.i]);
    const d = e.end - e.start;
    e.start = L.r2(Math.min(total - 0.2, e.end));
    e.end = L.r2(Math.min(total, e.start + d));
    if (e.items) e.items = e.items.map((it: any) => ({...it, at: L.r2(it.at + d)}));
    const i = planRef.current.elements.length;
    commit((p: any) => ({...p, elements: [...p.elements, e]}));
    setSel({kind: 'el', i});
  };
  /* TÁCH (giống CapCut): đang chọn thanh nào thì tách đúng thanh đó tại vạch đỏ — chọn nhiều thanh (khối, đoạn video, câu phụ đề)
     thì tách tất cả thanh nằm dưới vạch đỏ. Không chọn gì -> tách thanh video chính. */
  const split = () => {
    const P0 = planRef.current;
    const elIds = selected.length ? selected : xsel.seg.length || xsel.cap.length ? picks : [];
    const segIds = xsel.seg.length ? xsel.seg : sel?.kind === 'seg' ? [(sel as any).i] : [];
    const capIds = xsel.cap.length ? xsel.cap : sel?.kind === 'cap' ? [(sel as any).i] : [];
    if (!elIds.length && !segIds.length && !capIds.length) {
      const n = L.splitAt(P0, dur0, t);
      if (n === P0) return say('Đặt vạch đỏ vào giữa một đoạn video để tách (hoặc chọn thanh cần tách)');
      commit(n);
      return say('Đã tách đoạn video — chọn đoạn thừa rồi bấm Delete để xoá');
    }
    let p: any = P0, nEl = 0, nCap = 0, nSeg = 0;
    const newEls: number[] = [], newCaps: number[] = [];
    // khối: tách từ chỉ số lớn xuống nhỏ để chỉ số các khối chưa xử lý không bị lệch
    for (const i of [...elIds].sort((a, b) => b - a)) {
      const r = L.splitEl(p, i, t);
      if (!r) continue;
      p = r.plan; nEl++;
      for (let k = 0; k < newEls.length; k++) newEls[k]++;   // các nửa sau đã tạo (chỉ số lớn hơn i) dời 1
      newEls.push(r.ni);
    }
    for (const ci of [...capIds].sort((a, b) => b - a)) {
      const r = L.splitCap(p, ci, t);
      if (!r) continue;
      p = r.plan; nCap++;
      for (let k = 0; k < newCaps.length; k++) newCaps[k]++;
      newCaps.push(r.ni);
    }
    if (segIds.length) {
      const st = L.segStarts(L.segsOf(p, dur0));
      const segs = L.segsOf(p, dur0);
      if (segIds.some((i: number) => segs[i] && t > st[i] + 0.05 && t < st[i] + (segs[i][1] - segs[i][0]) - 0.05)) {
        const n = L.splitAt(p, dur0, t);
        if (n !== p) { p = n; nSeg = 1; }
      }
    }
    if (!nEl && !nCap && !nSeg) return say('Vạch đỏ không nằm giữa thanh đang chọn — kéo vạch đỏ vào giữa thanh cần tách');
    commit(p);
    // chọn các nửa sau (tiện xoá / kéo tiếp)
    if (newEls.length) { setSelRaw({kind: 'el', i: newEls[newEls.length - 1]}); setPicks(newEls); }
    else if (newCaps.length) setSelRaw({kind: 'cap', i: newCaps[0]});
    setXsel({seg: [], cap: newCaps.length > 1 ? newCaps : [], sfx: []});
    say(`Đã tách ${[nEl && nEl + ' khối', nSeg && 'đoạn video', nCap && nCap + ' câu phụ đề'].filter(Boolean).join(', ')} tại vạch đỏ`);
  };

  /* ---- lưu / xuất ---- */
  const cleanPlan = (p: any) => {
    const o = L.clone(p);
    Object.keys(o).forEach((k) => k.startsWith('_') && delete o[k]);
    o.template = 'review';
    return o;
  };
  const save = async (quiet = false, force = false) => {
    const content = JSON.stringify(cleanPlan(planRef.current), null, 1);
    const r = await fetch(`/api/video/${ENC}/save`, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({file: 'plan.json', content, base: stampRef.current?.plan ?? null, force})});
    const j = await r.json().catch(() => ({}));
    if (r.status === 409 && j.conflict) {
      // Claude đã sửa plan.json sau khi mở trình chỉnh sửa: hỏi trước khi ghi đè
      if (!confirm('Claude vừa sửa bản dựng (lần sửa mới) sau khi bạn mở trình chỉnh sửa.\n\nOK = GHI ĐÈ bằng bản bạn đang sửa ở đây\nCancel = không lưu (bấm "Nạp bản mới" để xem bản của Claude)')) {
        setExt({plan: j.mtime});
        throw new Error('Chưa lưu — đang có bản mới hơn của Claude');
      }
      return save(quiet, true);
    }
    if (!r.ok) throw new Error(j.error || r.statusText);
    if (stampRef.current) stampRef.current = {...stampRef.current, plan: j.mtime ?? stampRef.current.plan};
    setExt(null);
    setSaved(true);
    if (!quiet) say('Đã lưu plan.json');
  };
  /* xuất video: chọn thư mục + tên file -> render (bản chính final.mp4 trong dự án) -> lưu thêm 1 bản ra chỗ đã chọn */
  const openExport = () => setExp({setup: true, dir: data.exportDir, name: (NAME.replace(/[\\/:*?"<>|]/g, '_') || 'video') + '.mp4'});
  const pickDir = async () => {
    try {
      const r = await api('/api/pick-folder', {start: exp?.dir});
      if (r.path) setExp((x: any) => ({...x, dir: r.path}));
    } catch (e: any) {
      say(e.message);
    }
  };
  const startExport = async (dir: string, name: string, draft = false) => {
    name = (name.trim() || 'video').replace(/[\\/:*?"<>|]/g, '_');
    if (!/\.mp4$/i.test(name)) name += '.mp4';
    const sep = dir.includes('\\') ? '\\' : '/';
    const dest = dir && !draft ? dir.replace(/[\\/]+$/, '') + sep + name : '';
    try {
      await save(true);
      if (dir && !draft) {
        await api('/api/export-dir', {dir});
        setData((d: any) => ({...d, exportDir: dir}));
      }
      setExp({running: true, pct: 0, log: 'Bắt đầu...', dest, draft});
      // chỉ xuất ĐÚNG video này: chen lên đầu hàng chờ (việc của dự án khác đang chạy thì chờ nó xong, các việc chờ khác để sau)
      await api(`/api/video/${ENC}/run`, {action: 'render', args: [...(dest ? ['--copy-to', dest] : []), ...(draft ? ['--nhap'] : [])], priority: true});
      let idle = 0;
      const poll = async () => {
        const j = await api('/api/job');
        const mine = j.running && j.folder === NAME && j.action === 'render';
        const pct = mine && j.prog ? Math.round(j.prog.pct * 100) : 0;
        const dur = (s: number) => (s < 45 ? 'sắp xong' : 'còn khoảng ' + (s < 3600 ? Math.round(s / 60) + ' phút' : Math.floor(s / 3600) + ' giờ ' + Math.round((s % 3600) / 60) + ' phút'));
        const other = j.running && j.folder !== NAME;
        const lbl = ({render: 'xuất video', prepare: 'chuẩn bị', check: 'kiểm tra', style: 'phân tích mẫu'} as any)[j.action] || j.action;
        const eta = mine && j.prog ? `${dur(j.prog.eta)} · đã chạy ${Math.round(j.prog.elapsed / 60)} phút` : other ? `Đang chờ “${j.folder}” (${lbl}) chạy xong — video này xuất ngay sau đó` : j.running ? 'đang chờ…' : '';
        if (!j.running && j.folder !== NAME && !j.queue && ++idle > 6) {
          setExp({running: false, ok: false, log: 'Không bắt đầu được việc xuất video. Thử bấm Xuất video lại.'});
          return;
        }
        if (j.running || j.folder !== NAME) {
          // nhật ký của dự án khác không hiện ở đây (tránh tưởng đang xuất video khác)
          setExp((x: any) => (x && !x.setup ? {...x, running: true, pct, eta, waitOther: other, othersQ: (j.queueList || []).filter((q: any) => q.folder !== NAME).length, log: mine ? String(j.log).split('\n').slice(-4).join('\n') : ''} : x));
          setTimeout(poll, 1000);
        } else {
          const saved = /ĐÃ LƯU: (.+)/.exec(String(j.log));
          setExp((x: any) => ({running: false, ok: j.ok, stopped: /Đã dừng/.test(String(j.log)), dest: saved ? saved[1].trim() : null, draft: x?.draft, log: String(j.log).split('\n').slice(-8).join('\n')}));
          reloadAssets();
        }
      };
      setTimeout(poll, 800);
    } catch (e: any) {
      setExp({running: false, ok: false, log: e.message});
    }
  };
  const stopExport = async () => {
    if (exp?.waitOther) { // đang chờ việc của dự án khác -> chỉ bỏ lượt xuất của video này, không dừng việc kia
      await api('/api/job/unqueue', {folder: NAME, action: 'render'});
      setExp({running: false, ok: false, stopped: true, log: 'Đã huỷ lượt xuất video này (việc của dự án khác vẫn chạy tiếp).'});
      return;
    }
    if (!confirm('Dừng xuất video? Phần đã dựng sẽ bị bỏ, final.mp4 cũ (nếu có) vẫn giữ nguyên.')) return;
    await api('/api/job/stop', {});
    say('Đang dừng…');
  };
  const dropOthers = async () => {
    const r = await api('/api/job/drop-others', {keep: NAME});
    say(r.dropped ? `Đã bỏ ${r.dropped} việc đang chờ của dự án khác — chỉ xuất video này` : 'Không có việc chờ nào khác');
  };
  useEffect(() => {
    const h = (e: BeforeUnloadEvent) => {
      if (!saved) {
        e.preventDefault();
        e.returnValue = '';
      }
    };
    window.addEventListener('beforeunload', h);
    return () => window.removeEventListener('beforeunload', h);
  }, [saved]);

  const pasteImg = useRef(false);
  /* ---- DÁN ảnh / video (Ctrl/⌘ + V) từ ngoài vào -> lưu vào Tư liệu của dự án ---- */
  useEffect(() => {
    const h = async (e: ClipboardEvent) => {
      const tg = e.target as HTMLElement;
      if (/^(INPUT|TEXTAREA)$/.test(tg?.tagName || '') || tg?.isContentEditable) return;
      const files: File[] = [];
      for (const it of Array.from(e.clipboardData?.items || [])) {
        if (it.kind === 'file' && /^(image|video)\//.test(it.type)) {
          const f = it.getAsFile();
          if (f) files.push(f);
        }
      }
      if (!files.length) return; // không có ảnh -> để phím Ctrl+V dán khối như cũ
      pasteImg.current = true;
      e.preventDefault();
      e.stopImmediatePropagation();
      const stamp = new Date().toISOString().replace(/[-:T]/g, '').slice(0, 14);
      const paths: string[] = [];
      for (let q = 0; q < files.length; q++) {
        const f = files[q];
        const ext = (f.name.match(/\.[a-z0-9]+$/i)?.[0] || (f.type.includes('png') ? '.png' : f.type.includes('jpeg') ? '.jpg' : f.type.startsWith('video') ? '.mp4' : '.png')).toLowerCase();
        const nm = f.name && !/^image\.(png|jpe?g)$/i.test(f.name) ? f.name.replace(/[\\/:*?"<>|#]/g, '_') : `dan-${stamp}${files.length > 1 ? '-' + (q + 1) : ''}${ext}`;
        const path = 'assets/' + nm;
        await upload(path, f);
        paths.push(path);
      }
      await reloadAssets();
      setTab('media');
      say(`Đã dán ${paths.length} file vào Tư liệu (${paths.map((x) => x.replace('assets/', '')).join(', ')}) — bấm "+ Trám" / "+ Khung nổi" để dùng`);
    };
    window.addEventListener('paste', h, true);
    return () => window.removeEventListener('paste', h, true);
  });

  /* ---- xem toàn màn hình: trình duyệt dùng fullscreen thật; cửa sổ app (không hỗ trợ) thì phủ cả cửa sổ + phóng to cửa sổ ---- */
  const [fsView, setFsView] = useState(false);
  const centerRef = useRef<HTMLDivElement>(null);
  const toggleFs = () => {
    const pw = (window as any).pywebview?.api;
    if (fsView) {
      setFsView(false);
      if (document.fullscreenElement) document.exitFullscreen?.().catch(() => null);
      pw?.fullscreen?.(false);
      return;
    }
    setFsView(true);
    const el: any = centerRef.current;
    if (pw?.fullscreen) pw.fullscreen(true);
    else if (el?.requestFullscreen) el.requestFullscreen().catch(() => null);
  };
  useEffect(() => {
    const h = () => { if (!document.fullscreenElement && fsView && !(window as any).pywebview?.api?.fullscreen) setFsView(false); };
    document.addEventListener('fullscreenchange', h);
    return () => document.removeEventListener('fullscreenchange', h);
  }, [fsView]);

  /* ---- phím tắt ---- */
  useEffect(() => {
    const h = (e: KeyboardEvent) => {
      const tg = e.target as HTMLElement;
      const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(tg.tagName);
      const mod = e.ctrlKey || e.metaKey;
      if (mod && e.key.toLowerCase() === 's') {
        e.preventDefault();
        save().catch((er) => say(er.message));
        return;
      }
      if (typing) return;
      if (mod && e.key.toLowerCase() === 'z') {
        e.preventDefault();
        e.shiftKey ? doRedo() : doUndo();
      } else if (mod && e.key.toLowerCase() === 'y') {
        e.preventDefault();
        doRedo();
      } else if (mod && e.key.toLowerCase() === 'd') {
        e.preventDefault();
        dupSel();
      } else if (mod && e.key.toLowerCase() === 'a') {
        // Ctrl/⌘ + A: chọn mọi khối hình
        e.preventDefault();
        const all = planRef.current.elements.map((x: any, q: number) => (L.isLayerEl(x) ? q : -1)).filter((q: number) => q >= 0);
        setPicks(all);
        setSelRaw(all.length ? {kind: 'el', i: all[0]} : null);
      } else if (mod && e.key.toLowerCase() === 'g' && selected.length) {
        e.preventDefault();
        if (e.shiftKey) {
          commit(ungroupEls(planRef.current, selected));
          say('Đã bỏ nhóm');
        } else if (selected.length > 1) {
          commit(groupEls(planRef.current, selected));
          say(`Đã gộp ${selected.length} khối thành 1 nhóm`);
        }
      } else if (mod && (e.key === ']' || e.key === '[' || e.code === 'BracketRight' || e.code === 'BracketLeft') && selected.length) {
        // Ctrl+] lên 1 lớp, Ctrl+[ xuống 1 lớp, thêm Shift = trên cùng / dưới cùng
        e.preventDefault();
        const upk = e.key === ']' || e.code === 'BracketRight';
        const n = L.moveLayer(planRef.current, selected, upk ? (e.shiftKey ? 'top' : 'up') : e.shiftKey ? 'bottom' : 'down');
        if (n !== planRef.current) commit(n);
      } else if (e.altKey && e.key.startsWith('Arrow') && selected.length) {
        // Alt + mũi tên: dời khối đang chọn 2px (Shift: 20px)
        e.preventDefault();
        const s = e.shiftKey ? 20 : 2;
        const dx = e.key === 'ArrowLeft' ? -s : e.key === 'ArrowRight' ? s : 0, dy = e.key === 'ArrowUp' ? -s : e.key === 'ArrowDown' ? s : 0;
        commit(shiftEls(planRef.current, selected, dx, dy), 'nudgexy');
      } else if (e.key === ' ') {
        e.preventDefault();
        toggle();
      } else if (e.key === 'Delete' || e.key === 'Backspace') {
        e.preventDefault();
        delSel();
      } else if (e.key.toLowerCase() === 's') {
        split();
      } else if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
        e.preventDefault();
        const d = (e.key === 'ArrowLeft' ? -1 : 1) * (e.shiftKey ? 1 : 1 / FPS);
        seek(t + d);
      } else if ((e.key === ',' || e.key === '.') && sel?.kind === 'el') {
        const d = e.key === ',' ? -0.1 : 0.1;
        const el = planRef.current.elements[sel.i];
        if (el.start + d < 0 || el.end + d > total) return;
        setEl(sel.i, {start: L.r2(el.start + d), end: L.r2(el.end + d), ...(el.items ? {items: el.items.map((it: any) => ({...it, at: L.r2(it.at + d)}))} : {})}, 'nudge' + sel.i);
      } else if (e.key === 'Escape') {
        if (fsView) toggleFs();
        else setSel(null);
      } else if (e.key.toLowerCase() === 'f' && !mod) {
        toggleFs();
      } else if (e.key.toLowerCase() === 'm' && !mod) {
        // M: đánh dấu mốc tại vạch đỏ (bấm lại đúng chỗ = bỏ)
        const ms: any[] = planRef.current.markers || [];
        const hit = ms.findIndex((x: any) => Math.abs(x.t - t) < 0.15);
        commit((p: any) => ({...p, markers: hit >= 0 ? ms.filter((_: any, q: number) => q !== hit) : [...ms, {t: L.r2(t)}].sort((a: any, b: any) => a.t - b.t)}));
        say(hit >= 0 ? 'Đã bỏ mốc' : 'Đã đánh dấu mốc (bấm đúp mốc trên thước để ghi chú)');
      } else if (e.key === 'ArrowUp' || e.key === 'ArrowDown') {
        // ↑ / ↓: nhảy tới điểm dựng trước / sau (mép khối, điểm nối, mốc)
        e.preventDefault();
        const pts = editPoints(planRef.current, dur0, total);
        const nx = e.key === 'ArrowDown' ? pts.find((x) => x > t + 0.02) : [...pts].reverse().find((x) => x < t - 0.02);
        if (nx !== undefined) seek(nx);
      } else if (mod && e.key.toLowerCase() === 'c' && (selected.length || xsel.cap.length || xsel.sfx.length || xsel.seg.length || sel?.kind === 'cap' || sel?.kind === 'sfx' || sel?.kind === 'seg')) {
        e.preventDefault();
        const capIds = xsel.cap.length ? xsel.cap : sel?.kind === 'cap' && !nMulti ? [(sel as any).i] : [];
        const sfxIds = xsel.sfx.length ? xsel.sfx : sel?.kind === 'sfx' && !nMulti ? [(sel as any).i] : [];
        const segIds = xsel.seg.length ? xsel.seg : sel?.kind === 'seg' && !nMulti ? [(sel as any).i] : [];
        const n = copyEls(planRef.current, selected, capIds, sfxIds, segIds, dur0);
        say(`Đã sao ${n} mục — Ctrl+V để dán tại vạch đỏ` + (segIds.length ? ' (đoạn video được chèn vào hàng Video tại vạch đỏ)' : ''));
      } else if (mod && e.key.toLowerCase() === 'v') {
        // không chặn phím: để sự kiện "dán" chạy trước — có ảnh trong bộ nhớ tạm thì dán ảnh vào Tư liệu, không thì dán khối
        pasteImg.current = false;
        const t0 = t;
        setTimeout(() => {
          if (pasteImg.current) return;
          const r = pasteEls(planRef.current, t0, total, dur0);
          if (r) {
            commit(r.plan);
            setPicks(r.idx);
            setXsel({seg: r.segs, cap: r.caps, sfx: []});
            setSelRaw(r.idx.length ? {kind: 'el', i: r.idx[0]} : r.caps.length ? {kind: 'cap', i: r.caps[0]} : r.segs.length ? {kind: 'seg', i: r.segs[0]} : null);
            say(`Đã dán ${r.idx.length + r.caps.length + r.segs.length} mục tại ${fmt(t0)}` + (r.segs.length ? ' — đoạn video chèn vào, phần phía sau tự dời ra sau' : ''));
          }
        }, 80);
        return;
        const r = pasteEls(planRef.current, t, total);
        if (r) {
          commit(r.plan);
          setPicks(r.idx);
          setSelRaw({kind: 'el', i: r.idx[0]});
          say(`Đã dán ${r.idx.length} khối tại ${fmt(t)}`);
        }
      }
    };
    window.addEventListener('keydown', h);
    return () => window.removeEventListener('keydown', h);
  });

  const [tlH, setTlH] = useState(() => {
    // mặc định ~1/3 chiều cao cửa sổ (màn nhỏ không bị timeline chiếm hết chỗ của video)
    const def = Math.round(Math.max(200, Math.min(380, window.innerHeight * 0.34)));
    try {
      const v = +(localStorage.getItem('tlH') || 0);
      return v ? Math.max(170, Math.min(window.innerHeight - 300, v)) : def;
    } catch {
      return def;
    }
  });
  // ẩn / hiện 2 cột bên để khung xem video to hơn (nhớ theo máy)
  const [hideL, setHideL] = useState(() => localStorage.getItem('hideL') === '1');
  const [hideR, setHideR] = useState(() => localStorage.getItem('hideR') === '1');
  const togL = () => setHideL((v) => (localStorage.setItem('hideL', v ? '0' : '1'), !v));
  const togR = () => setHideR((v) => (localStorage.setItem('hideR', v ? '0' : '1'), !v));
  const resizeTl = (e: React.PointerEvent) => {
    e.preventDefault();
    const y0 = e.clientY, h0 = tlH;
    const mv = (ev: PointerEvent) => setTlH(Math.max(180, Math.min(window.innerHeight - 260, h0 - (ev.clientY - y0))));
    const up = () => {
      window.removeEventListener('pointermove', mv);
      window.removeEventListener('pointerup', up);
      setTlH((h) => {
        try {
          localStorage.setItem('tlH', String(h));
        } catch {}
        return h;
      });
    };
    window.addEventListener('pointermove', mv);
    window.addEventListener('pointerup', up);
  };
  if (err) return <div className="fatal">⚠ {err} <a href="/">← Về giao diện chính</a></div>;
  if (!data || !plan || !props) return <div className="fatal">Đang tải…</div>;
  /* tách người khỏi nền cho các khối "sau người" */
  const runCutout = async () => {
    setCutting({pct: 0});
    await api(`/api/video/${ENC}/cutout`, {plan: cleanPlan(planRef.current)});
    const poll = async () => {
      const j = await api('/api/job');
      const mine = j.folder === NAME && j.action === 'tachnguoi';
      if (j.running || (!mine && j.queue)) {
        setCutting({pct: mine && j.prog ? Math.round(j.prog.pct * 100) : 0, eta: mine && j.prog ? j.prog.eta : null});
        setTimeout(poll, 1000);
      } else {
        setCutting(null);
        await reloadAssets();
        say(j.ok ? 'Đã tách người — khối "sau người" giờ nằm sau người' : 'Tách người lỗi — xem log ở giao diện chính');
      }
    };
    setTimeout(poll, 800);
  };
  const ctx = {insertPreset, save, xfScope, setXfScope, doUndo, doRedo, data, plan, props, total, dur0, t, sel, setSel, setSelRaw, picks, setPicks, selected, xsel, setXsel, nMulti, canvasApi, planRef, toggle, playing, previewRange, rate, commit, live, commitFrom, setEl, setP, addEl, seek, say, reloadAssets, split, delSel, dupSel, dropFiles, snapCuts, cutting, runCutout, setData,
    cleanSrc, setCleanSrc, cleaning, setCleaning};

  return (
    <div className="app" style={{gridTemplateRows: `48px minmax(0, 1fr) ${tlH}px`}}>
      <header className="top">
        <a className="back" href={'/?p=' + ENC} title="Về giao diện chính">
          <Ic n="ChevronLeft" /> <i className="bl" style={{backgroundImage: "url(/brand/emblem.png)"}} />
          <b>Nhamoi</b> AI edit
        </a>
        <b className="pname">{NAME}</b>
        {data.info.mode === 'voice' && <span className="pill">voice</span>}
        <span className={'state ' + (saved ? 'ok' : 'dirty')}>{saved ? 'Đã lưu' : '● Chưa lưu'}</span>
        <div className="grow" />
        <button className={'ib' + (hideL ? '' : ' on')} onClick={togL} title={(hideL ? 'Hiện' : 'Ẩn') + ' cột công cụ bên trái (khung xem to hơn)'}>
          <Ic n={hideL ? 'PanelLeftOpen' : 'PanelLeftClose'} />
        </button>
        <button className={'ib' + (hideR ? '' : ' on')} onClick={togR} title={(hideR ? 'Hiện' : 'Ẩn') + ' cột thuộc tính bên phải (khung xem to hơn)'}>
          <Ic n={hideR ? 'PanelRightOpen' : 'PanelRightClose'} />
        </button>
        <i className="tsep" />
        <button onClick={doUndo} title="Hoàn tác (Ctrl+Z)" disabled={!undo.current.length}>
          <Ic n="Undo2" />
        </button>
        <button onClick={doRedo} title="Làm lại (Ctrl+Shift+Z)" disabled={!redo.current.length}>
          <Ic n="Redo2" />
        </button>
        <button onClick={() => save().catch((er) => say(er.message))} title="Lưu (Ctrl+S)">
          <Ic n="Save" /> Lưu
        </button>
        {data.final && (
          <a className="btn" href={fileUrl('final.mp4') + '&t=' + data.finalTime} target="_blank" rel="noreferrer" title="Mở bản đã xuất gần nhất">
            <Ic n="Film" /> final.mp4
          </a>
        )}
        <button onClick={() => setCover({title: '', look: 'outline', y: 330, size: 120, upper: true, nocap: true})} title="Tạo ảnh bìa từ khung ở vạch đỏ">
          <Ic n="Image" /> Ảnh bìa
        </button>
        <button onClick={() => startExport('', '', true)} disabled={exp?.running} title="Xuất bản nháp 540p (nhanh gấp 2–3 lần) để xem thử — không thay final.mp4">
          <Ic n="Zap" /> Xem nháp
        </button>
        <button className="pri xuat" onClick={openExport} disabled={exp?.running}>
          <Ic n="Download" /> Xuất video
        </button>
      </header>
      <div className={'main' + (hideL ? ' noL' : '') + (hideR ? ' noR' : '')}>
        {hideL ? <div /> : <LeftPanel tab={tab} setTab={setTab} ctx={ctx} />}
        <div className={'center cc' + (fsView ? ' fsview' : '')} ref={centerRef}>
          <div className="phead">
            <span>Trình phát</span>
            <div id="phead-tools" className="phtools" />
          </div>
          <div className="stage" onDragOver={(e) => e.preventDefault()} onDrop={(e) => dropFiles(e, t, 'fill')}>
            <div className="pwrap" style={{aspectRatio: `${FW} / ${FH}`}}>
            <Player
              ref={player}
              component={EditPlan}
              inputProps={props}
              durationInFrames={df}
              fps={FPS}
              compositionWidth={FW}
              compositionHeight={FH}
              style={{width: '100%', height: '100%'}}
              playbackRate={rate}
              acknowledgeRemotionLicense
            />
            {!(sel?.kind === 'el' && plan.elements[sel.i]?.type === 'zoom') && <Safe name="khung hình" onReset={() => setSel(null)}><CanvasEdit ctx={ctx} player={player} /></Safe>}
            {sel?.kind === 'el' && plan.elements[sel.i]?.type === 'zoom' && (
              <div
                className="focus"
                title="Bấm để chọn điểm zoom"
                onPointerDown={(e) => {
                  const b = (e.currentTarget as HTMLElement).getBoundingClientRect();
                  const x = Math.max(0, Math.min(1, (e.clientX - b.left) / b.width)), y = Math.max(0, Math.min(1, (e.clientY - b.top) / b.height));
                  setEl(sel.i, {x: L.r2(x), y: L.r2(y)});
                }}
              >
                <div className="dot" style={{left: (plan.elements[sel.i].x ?? 0.5) * 100 + '%', top: (plan.elements[sel.i].y ?? 0.4) * 100 + '%'}} />
                <span>Bấm để chọn điểm zoom</span>
              </div>
            )}
            </div>
          </div>
          <div className="transport cc">
            <div className="tl3">
              <span className="time">
                <b>{fmt(t)}</b> <i>/ {fmt(total)}</i>
              </span>
              {L.hasSpeed(plan) && (
                <span className="pill spd" title="Video xuất ra sẽ dài chừng này sau khi đổi tốc độ (timeline vẫn tính theo tốc độ thường)">
                  <Ic n="Gauge" s={13} /> {rate !== 1 ? rate + '× · ' : ''}xuất {fmt(L.spedDur(plan, dur0))}
                </span>
              )}
            </div>
            <div className="tl3 mid">
              <button onClick={() => seek(0)} title="Về đầu"><Ic n="SkipBack" /></button>
              <button onClick={() => seek(t - 1 / FPS)} title="Lùi 1 khung (←)"><Ic n="StepBack" /></button>
              <button className="play" onClick={toggle} title="Phát / dừng (Space)"><Ic n={playing ? 'Pause' : 'Play'} s={20} /></button>
              <button onClick={() => seek(t + 1 / FPS)} title="Tới 1 khung (→)"><Ic n="StepForward" /></button>
              <button onClick={() => seek(total)} title="Về cuối"><Ic n="SkipForward" /></button>
            </div>
            <div className="tl3 end">
              <span className="ratio" title="Khung video TikTok">9:16</span>
              <button
                onClick={() => {
                  muted ? player.current?.unmute() : player.current?.mute();
                  setMuted(!muted);
                }}
                title="Tắt/bật tiếng xem trước"
              >
                <Ic n={muted ? 'VolumeX' : 'Volume2'} />
              </button>
              <button onClick={toggleFs} title={fsView ? 'Thoát toàn màn hình (Esc)' : 'Xem toàn màn hình (F)'}><Ic n={fsView ? 'Minimize' : 'Maximize'} /></button>
            </div>
          </div>
        </div>
        {hideR ? <div /> : <Safe name="bảng thuộc tính" onReset={() => setSel(null)}><Inspector ctx={ctx} /></Safe>}
      </div>
      <Safe name="timeline" onReset={() => setSel(null)}><Timeline ctx={ctx} onResize={resizeTl} /></Safe>
      <CropHost ctx={ctx} />
      {toast && <div className="toast">{toast}</div>}
      {ext && (
        <div className="toast extbar">
          <Ic n="RefreshCw" /> Claude vừa sửa bản dựng mới, nhưng bạn đang có chỗ chưa lưu.
          <button className="pri" onClick={() => reloadAll().catch((e) => say(e.message))}>Nạp bản mới của Claude</button>
          <button
            onClick={() => {
              ignoreRef.current = {plan: ext.plan, src: ext.src};
              setExt(null);
              say('Giữ bản đang sửa — bấm Lưu sẽ hỏi trước khi ghi đè bản của Claude');
            }}
          >
            Giữ bản của mình
          </button>
        </div>
      )}
      {cover && (
        <div className="modal">
          <div className="box cover">
            <h3><Ic n="Image" /> Ảnh bìa TikTok</h3>
            <p className="hint">Lấy khung ở vạch đỏ (<b>{fmt(t)}</b>) — dời vạch đỏ tới khung đẹp nhất rồi bấm Tạo. Ảnh 1080×1920 lưu thành <b>anh-bia.jpg</b> trong thư mục dự án.</p>
            <div className="covgrid">
              <div>
                <Fld label="Tiêu đề trên ảnh bìa"><textarea rows={2} value={cover.title} onChange={(e) => setCover({...cover, title: e.target.value})} placeholder="vd: CĂN HỘ 2 TỶ VIEW SÔNG" /></Fld>
                <Fld label="Kiểu chữ"><Sel value={cover.look} onChange={(v: string) => setCover({...cover, look: v})} opts={L.TEXT_LOOKS.filter(([k]) => k)} /></Fld>
                <div className="row2">
                  <Fld label="Cỡ chữ"><Slide value={cover.size} min={70} max={200} step={5} onChange={(v: number) => setCover({...cover, size: v})} /></Fld>
                  <Fld label="Vị trí dọc"><Slide value={cover.y} min={100} max={1500} step={20} onChange={(v: number) => setCover({...cover, y: v})} /></Fld>
                </div>
                <label className="chk"><input type="checkbox" checked={cover.upper} onChange={(e) => setCover({...cover, upper: e.target.checked})} /> VIẾT HOA</label>
                <label className="chk"><input type="checkbox" checked={cover.nocap} onChange={(e) => setCover({...cover, nocap: e.target.checked})} /> Ẩn phụ đề trên ảnh bìa</label>
                <label className="chk"><input type="checkbox" checked={!!cover.clean} onChange={(e) => setCover({...cover, clean: e.target.checked})} /> Ẩn các chữ / nhãn khác (chỉ giữ tiêu đề)</label>
              </div>
              <div className="covprev">{cover.img ? <img src={fileUrl(cover.img) + '&t=' + cover.ts} /> : <span>{cover.busy ? 'Đang dựng ảnh…' : 'Chưa có ảnh'}</span>}</div>
            </div>
            <div className="row end">
              <button onClick={() => setCover(null)}>Đóng</button>
              {cover.img && <a className="btn" href={fileUrl(cover.img) + '&t=' + cover.ts} download="anh-bia.jpg"><Ic n="Download" /> Tải ảnh</a>}
              <button className="pri" disabled={cover.busy} onClick={async () => {
                setCover({...cover, busy: true});
                try {
                  await save(true);
                  const r = await api(`/api/video/${ENC}/cover`, {t, title: cover.title, opt: {look: cover.look, y: cover.y, size: cover.size, upper: cover.upper, nocap: cover.nocap, clean: cover.clean}});
                  setCover((c: any) => ({...c, busy: false, img: r.path, ts: r.t}));
                } catch (e: any) {
                  say(e.message);
                  setCover((c: any) => ({...c, busy: false}));
                }
              }}><Ic n="Wand2" /> {cover.busy ? 'Đang tạo…' : cover.img ? 'Tạo lại' : 'Tạo ảnh bìa'}</button>
            </div>
          </div>
        </div>
      )}
      {exp && (
        <div className="modal">
          <div className="box">
            {exp.setup ? (
              <>
                <h3>
                  <Ic n="Download" /> Xuất video
                </h3>
                <Fld label="Lưu vào thư mục">
                  <div className="row">
                    <input value={exp.dir || ''} onChange={(e) => setExp({...exp, dir: e.target.value})} placeholder="vd D:\\Video xuất" />
                    <button onClick={pickDir}>
                      <Ic n="FolderOpen" /> Chọn…
                    </button>
                  </div>
                </Fld>
                <Fld label="Tên file">
                  <input value={exp.name} onChange={(e) => setExp({...exp, name: e.target.value})} />
                </Fld>
                <p className="hint">
                  1080×1920 · 30fps · MP4 (H.264). Bản chính vẫn lưu <b>final.mp4</b> trong thư mục dự án; bản này lưu thêm ra chỗ bạn chọn
                  (chọn đúng thư mục dự án thì file vào thư mục con <b>xuat</b> để không bị lẫn với clip quay). Thư mục được nhớ cho lần sau.
                </p>
                <div className="row end">
                  <button onClick={() => setExp(null)}>Huỷ</button>
                  <button className="pri" onClick={() => startExport(exp.dir || '', exp.name)}>
                    <Ic n="Play" /> Bắt đầu xuất
                  </button>
                </div>
              </>
            ) : (
              <>
                <h3>{exp.running ? (exp.draft ? 'Đang xuất bản nháp…' : 'Đang xuất video…') : exp.stopped ? '⏹ Đã dừng xuất' : exp.ok ? (exp.draft ? '✅ Bản nháp xong' : '✅ Xuất xong') : '⚠ Xuất video lỗi'}</h3>
                {exp.running && (
                  <>
                    <div className="prog">
                      <div style={{width: exp.pct + '%'}} />
                    </div>
                    <p className="hint">
                      {exp.waitOther ? <b>Đang chờ</b> : <b>{exp.pct}%</b>}
                      {exp.eta ? ` · ${exp.eta}` : ''}
                      {exp.dest ? ` · sẽ lưu vào ${exp.dest}` : ''}
                    </p>
                    {exp.othersQ > 0 && (
                      <p className="hint">
                        Hàng chờ còn {exp.othersQ} việc của dự án khác (sẽ chạy SAU video này).{' '}
                        <button className="sm ghost" onClick={dropOthers}>Bỏ các việc đó</button>
                      </p>
                    )}
                  </>
                )}
                {!exp.running && exp.ok && exp.dest && <p className="hint">Đã lưu: <b>{exp.dest}</b></p>}
                {!exp.running && exp.ok && exp.draft && <p className="hint">Bản nháp 540p (xem thử, không thay final.mp4): <a className="btn" href={fileUrl('_work/nhap.mp4') + '&t=' + Date.now()} target="_blank" rel="noreferrer">▶ Xem bản nháp</a></p>}
                <pre>{exp.log}</pre>
                <div className="row end">
                  {exp.running && (
                    <button className="danger" onClick={stopExport}>
                      <Ic n="Square" /> {exp.waitOther ? 'Huỷ xuất video này' : 'Dừng xuất'}
                    </button>
                  )}
                  {!exp.running && exp.ok && exp.dest && (
                    <button onClick={() => api('/api/open-path', {path: exp.dest}).catch((e) => say(e.message))}>
                      <Ic n="FolderOpen" /> Mở thư mục
                    </button>
                  )}
                  {!exp.running && exp.ok && (
                    <a className="btn pri" href={fileUrl('final.mp4') + '&t=' + Date.now()} target="_blank" rel="noreferrer">
                      Xem video
                    </a>
                  )}
                  <button onClick={() => setExp(null)}>{exp.running ? 'Ẩn (vẫn chạy nền)' : 'Đóng'}</button>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

/* ================= cột trái ================= */
/* Cột trái kiểu CapCut: hàng tab trên cùng, danh mục con bên trái, nội dung bên phải */
const CC_TABS: [string, string, string, [string, string][]][] = [
  ['media', 'Clapperboard', 'Tư liệu', [['lib', 'Dự án'], ['src', 'Lần quay'], ['stock', 'Kho stock']]],
  ['edit', 'Scissors', 'Cắt & dựng', [['rough', 'Cắt ghép'], ['trans', 'Chuyển cảnh']]],
  ['text', 'Type', 'Chữ', [['tpl', 'Mẫu chữ'], ['text', 'Thêm chữ'], ['cap', 'Phụ đề']]],
  ['gfx', 'Shapes', 'Đồ hoạ', [['gtpl', 'Mẫu đồ hoạ'], ['sticker', 'Nhãn dán'], ['gfx', 'Đồ hoạ & người nói']]],
  ['fx', 'Sparkles', 'Hiệu ứng', [['ftpl', 'Mẫu hiệu ứng'], ['fx', 'Hiệu ứng'], ['filter', 'Bộ lọc'], ['color', 'Màu sắc'], ['beauty', 'Làm đẹp']]],
  ['audio', 'Music', 'Âm thanh', [['audio', 'Nhạc & giọng'], ['sfx', 'Hiệu ứng âm']]],
  ['style', 'Brush', 'Phong cách', [['style', 'Phong cách'], ['brand', 'Thương hiệu']]],
];
// tên tab cũ (link ?tab=…, nút ở chỗ khác) -> [nhóm, mục con]
const TAB_ALIAS: Record<string, [string, string]> = {
  rough: ['edit', 'rough'], trans: ['edit', 'trans'], cut: ['edit', 'rough'], cap: ['text', 'cap'], sticker: ['gfx', 'sticker'],
  filter: ['fx', 'filter'], adjust: ['fx', 'color'], color: ['fx', 'color'], beauty: ['fx', 'beauty'], sfx: ['audio', 'sfx'], brand: ['style', 'brand'],
};
function LeftPanel({tab: tab0, setTab, ctx}: any) {
  const [subs, setSubs] = useState<Record<string, string>>({});
  const al = TAB_ALIAS[tab0];
  const tab = al ? al[0] : tab0;
  useEffect(() => {
    if (al) {
      setSubs((x) => ({...x, [al[0]]: al[1]}));
      setTab(al[0]);
    }
  }, [tab0]);
  const cur = CC_TABS.find((x) => x[0] === tab) || CC_TABS[0];
  const sub = subs[cur[0]] || cur[3][0]?.[0] || cur[0];
  return (
    <aside className="left cc">
      <nav className="cctabs">
        {CC_TABS.map(([k, ic, l]) => (
          <button key={k} className={cur[0] === k ? 'on' : ''} onClick={() => setTab(k)} title={l}>
            <Ic n={ic} s={18} />
            <span>{l}</span>
          </button>
        ))}
      </nav>
      <div className="ccbody">
        {cur[3].length > 0 && (
          <div className="ccsub">
            {cur[3].map(([k, l]) => (
              <button key={k} className={sub === k ? 'on' : ''} onClick={() => setSubs({...subs, [cur[0]]: k})}>
                {l}
              </button>
            ))}
          </div>
        )}
        <div className="panel">
          {sub === 'lib' && <LibTab ctx={ctx} />}
          {sub === 'src' && <SrcTab ctx={ctx} />}
          {sub === 'stock' && <StockTab ctx={ctx} />}
          {sub === 'audio' && <AudioTab ctx={ctx} />}
          {sub === 'sfx' && <SfxSection ctx={ctx} big />}
          {sub === 'tpl' && <PresetGrid ctx={ctx} kind="text" items={PR.TEXT_PRESETS} cats={PR.TEXT_CATS} />}
          {sub === 'gtpl' && <PresetGrid ctx={ctx} kind="gfx" items={PR.GFX_PRESETS} cats={PR.GFX_CATS} />}
          {sub === 'ftpl' && <PresetGrid ctx={ctx} kind="fx" items={PR.FX_PRESETS} cats={[]} />}
          {sub === 'text' && <TextTab ctx={ctx} />}
          {sub === 'gfx' && <GfxTab ctx={ctx} />}
          {sub === 'sticker' && <StickerTab ctx={ctx} />}
          {sub === 'fx' && <FxTab ctx={ctx} />}
          {sub === 'trans' && <TransTab ctx={ctx} />}
          {sub === 'cap' && <CapTab ctx={ctx} />}
          {sub === 'filter' && <FilterTab ctx={ctx} />}
          {sub === 'color' && <ColorTab ctx={ctx} />}
          {sub === 'beauty' && <BeautySection ctx={ctx} />}
          {sub === 'cut' && <AddTab ctx={ctx} />}
          {sub === 'rough' && <RoughTab ctx={ctx} />}
          {sub === 'style' && <StyleTab ctx={ctx} />}
          {sub === 'brand' && <BrandTab ctx={ctx} />}
        </div>
      </div>
    </aside>
  );
}

/* ---- Văn bản: chữ mặc định + kiểu chữ có sẵn (bấm = thêm ở vạch đỏ) ---- */
const LOOK_DEMO: Record<string, React.CSSProperties> = {
  plain: {color: '#fff', WebkitTextStroke: '3px #0A2F6B', paintOrder: 'stroke fill'} as any,
  outline: {color: '#fff', WebkitTextStroke: '4px #000', paintOrder: 'stroke fill'} as any,
  clean: {color: '#fff', textShadow: '0 3px 8px rgba(0,0,0,.7)'},
  shadow: {color: '#fff', textShadow: '4px 4px 0 #000'},
  solid: {color: '#fff', background: '#E11D48', padding: '2px 10px', borderRadius: 6},
  highlight: {color: '#111', background: 'linear-gradient(transparent 45%, #FDE047 45%)', padding: '0 4px'},
  neon: {color: '#fff', textShadow: '0 0 6px #22d3ee, 0 0 14px #22d3ee'},
  box: {color: '#fff', background: 'rgba(30,64,175,.55)', border: '1px solid rgba(255,255,255,.5)', padding: '2px 10px', borderRadius: 10},
  gold: {background: 'linear-gradient(180deg,#FFE9A0,#F2B526)', WebkitBackgroundClip: 'text', color: 'transparent', WebkitTextStroke: '1px #7a4b00'} as any,
  tag: {color: '#0A2F6B', background: 'linear-gradient(180deg,#FFE9A0,#F2B526)', padding: '2px 10px', borderRadius: 6},
  skew: {color: '#111', background: '#FFE600', padding: '2px 10px', transform: 'skewX(-10deg)', boxShadow: '3px 3px 0 #111', display: 'inline-block'},
  tape: {color: '#222', background: '#FFF3B0', padding: '2px 10px', transform: 'rotate(-3deg)', display: 'inline-block'},
  pill2: {color: '#fff', background: 'linear-gradient(90deg,#FF3B30 0 35%,#1F6FC0 35%)', padding: '2px 12px', borderRadius: 999},
  dashed: {color: '#fff', border: '2px dashed #fff', padding: '1px 8px', borderRadius: 8},
  chat: {color: '#fff', background: '#25D366', padding: '2px 10px', borderRadius: '12px 12px 12px 3px'},
};
/* ===== THƯ VIỆN MẪU: lưới ảnh xem trước (rê chuột = xem chạy thử), bấm = thêm tại vạch đỏ, kéo thả lên khung hình / timeline ===== */
let MINE: any[] | null = null;
const loadMine = async () => {
  try { MINE = (await api('/api/presets')).items || []; } catch { MINE = []; }
  window.dispatchEvent(new Event('mine-presets'));
  return MINE;
};
const presetEls = (pr: any) => pr.els.map((e: any, i: number) => {
  const {at = 0, dur = pr.dur || 3, ...r} = e;
  return {...r, start: at, end: at + dur, _i: i};
});
const presetFrame = (pr: any) => Math.round(Math.min(Math.max(...pr.els.map((e: any) => (e.at || 0) + Math.min(1.4, (e.dur || pr.dur || 3) * 0.55))), (pr.dur || 3) - 0.2) * 30);
function LazyThumb({pr, theme, style}: any) {
  const ref = useRef<HTMLDivElement>(null);
  const [on, setOn] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const io = new IntersectionObserver((es) => es.some((x) => x.isIntersecting) && (setOn(true), io.disconnect()), {rootMargin: '200px'});
    io.observe(el);
    return () => io.disconnect();
  }, []);
  const dur = Math.max(30, Math.round((pr.dur || 3) * 30) + 6);
  return (
    <div ref={ref} className="pthumb">
      {on && (
        <Thumbnail component={ElPreview as any} compositionWidth={1080} compositionHeight={1920} frameToDisplay={Math.min(dur - 1, presetFrame(pr))} durationInFrames={dur} fps={30}
          inputProps={{els: presetEls(pr), theme, style}} style={{width: '100%', height: '100%'}} />
      )}
    </div>
  );
}
function PresetGrid({ctx, kind, items, cats}: any) {
  const [cat, setCat] = useState('');
  const [q, setQ] = useState('');
  const [hov, setHov] = useState<any>(null);
  const [mine, setMine] = useState<any[]>(MINE || []);
  useEffect(() => {
    const h = () => setMine([...(MINE || [])]);
    window.addEventListener('mine-presets', h);
    if (!MINE) loadMine();
    return () => window.removeEventListener('mine-presets', h);
  }, []);
  const theme = ctx.props.theme, style = ctx.props.style;
  const selTxt: number[] = (ctx.selected || []).filter((q: number) => ctx.plan.elements[q]?.type === 'text');
  const [applyMode, setApplyMode] = useState(true);
  const applyStyle = (pr: any) => {
    const KEEP = new Set(['type', 'text', 'start', 'end', 'at', 'dur', 'hl', 'hlColors', 'kf', 'org', 'group', 'dx', 'dy', 'sc', 'rot', 'locked', 'hidden', 'wt', 'trackPts', 'z', 'behind']);
    const st = Object.fromEntries(Object.entries(pr.els[0]).filter(([k]) => !KEEP.has(k) && k !== 'y'));
    const clear = Object.fromEntries(STYLE_KEYS.map((k) => [k, undefined]));
    ctx.commit((p: any) => ({...p, elements: p.elements.map((x: any, q: number) => (selTxt.includes(q) ? JSON.parse(JSON.stringify({...x, ...clear, ...st})) : x))}));
    ctx.say(`Đã áp kiểu "${pr.name}" cho ${selTxt.length} khối chữ (giữ nội dung, vị trí) — Ctrl+Z để hoàn tác`);
  };
  const myKind = (m: any) => (m.els.every((e: any) => e.type === 'text') ? 'text' : m.els.every((e: any) => ['fx', 'overlay', 'zoom'].includes(e.type)) ? 'fx' : 'gfx');
  const mineK = mine.filter((m) => myKind(m) === kind).map((m) => ({...m, cat: 'mine'}));
  const projIds: string[] = kind === 'text' ? ctx.data.kieuChu || [] : [];
  const projK = projIds.map((id) => items.find((x: any) => x.id === id)).filter(Boolean).map((x: any) => ({...x, id: 'proj-' + x.id, cat: 'proj'}));
  const all = [...mineK, ...(cat === 'proj' ? projK : []), ...items];
  const qq = q.trim().toLowerCase();
  const list = all.filter((x: any) => (!cat || x.cat === cat) && (!qq || (x.name + ' ' + JSON.stringify(x.els.map((e: any) => e.text || e.title || ''))).toLowerCase().includes(qq)));
  const delMine = async (id: string) => {
    if (!confirm('Xoá mẫu này khỏi "Mẫu của tôi"?')) return;
    await api('/api/presets/delete', {id});
    loadMine();
  };
  return (
    <>
      <div className="row" style={{gap: 6, marginBottom: 6}}>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={kind === 'text' ? '🔍 Tìm mẫu chữ…' : kind === 'fx' ? '🔍 Tìm mẫu hiệu ứng…' : '🔍 Tìm mẫu đồ hoạ…'} />
      </div>
      {(cats.length > 0 || mineK.length > 0 || projK.length > 0) && (
        <div className="pcats">
          <button className={!cat ? 'on' : ''} onClick={() => setCat('')}>Tất cả</button>
          {projK.length > 0 && <button className={cat === 'proj' ? 'on' : ''} onClick={() => setCat('proj')} title="Kiểu chữ đã chọn cho dự án này (ở trang dự án, cạnh phong cách)">📌 Dự án chọn</button>}
          {mineK.length > 0 && <button className={cat === 'mine' ? 'on' : ''} onClick={() => setCat('mine')}>⭐ Của tôi</button>}
          {cats.map(([k, l]: any) => <button key={k} className={cat === k ? 'on' : ''} onClick={() => setCat(k)}>{l}</button>)}
        </div>
      )}
      {kind === 'text' && selTxt.length > 0 && (
        <label className="chk batchon"><input type="checkbox" checked={applyMode} onChange={(e) => setApplyMode(e.target.checked)} /> Đang chọn {selTxt.length} khối chữ — bấm mẫu để <b>ÁP KIỂU</b> cho chúng (giữ nguyên nội dung)</label>
      )}
      <p className="hint" style={{margin: '4px 0 8px'}}>Bấm = thêm tại vạch đỏ · kéo thả lên khung hình / timeline · rê chuột để xem chạy thử</p>
      <div className="pgrid2">
        {list.map((pr: any) => (
          <div key={pr.id} className="pcard2" draggable title={pr.tip || pr.name}
            onDragStart={(e) => { e.dataTransfer.setData('text/x-preset', JSON.stringify(pr)); e.dataTransfer.effectAllowed = 'copy'; setHov(null); }}
            onClick={() => (applyMode && selTxt.length && pr.els.length === 1 && pr.els[0].type === 'text' ? applyStyle(pr) : ctx.insertPreset(pr, ctx.t))}
            onMouseEnter={(e) => { const r = (e.currentTarget as HTMLElement).getBoundingClientRect(); const pr0 = (e.currentTarget.parentElement as HTMLElement).getBoundingClientRect(); setHov({pr, y: r.top, x: pr0.right + 12}); }}
            onMouseLeave={() => setHov(null)}>
            <LazyThumb pr={pr} theme={theme} style={style} />
            <small>{pr.name}</small>
            {pr.cat === 'mine' && <button className="pdel2" title="Xoá mẫu" onClick={(e) => { e.stopPropagation(); delMine(pr.id); }}>✕</button>}
          </div>
        ))}
        {!list.length && <p className="hint">Không có mẫu nào khớp.</p>}
      </div>
      {kind !== 'fx' && <p className="hint">💡 Chỉnh xong một khối (hoặc chọn nhiều khối) ưng ý → bấm <b>⭐</b> trên đầu cột thuộc tính để lưu thành <b>Mẫu của tôi</b>.</p>}
      {hov && (
        <div className="phov" style={{left: hov.x, top: Math.max(70, Math.min(window.innerHeight - 400, hov.y - 40))}}>
          <Player component={ElPreview} inputProps={{els: presetEls(hov.pr), theme, style}} durationInFrames={Math.max(30, Math.round((hov.pr.dur || 3) * 30) + 12)} fps={30}
            compositionWidth={1080} compositionHeight={1920} style={{width: 198, height: 352}} autoPlay loop controls={false} acknowledgeRemotionLicense />
          <small>{hov.pr.name}</small>
        </div>
      )}
    </>
  );
}
/* chữ khớp lời nói: câu quanh vạch đỏ -> khối chữ, từng từ hiện đúng lúc đọc (anim spoken + wt) */
function spokenText(ctx: any) {
  const words: any[] = L.autoPages({...ctx.plan, wordsPerPage: 1}, ctx.data).flat();
  if (!words.length) return ctx.say('Chưa có lời nhận giọng (chạy Chuẩn bị trước)');
  const t = ctx.t;
  let i = words.findIndex((w) => w.end >= t - 0.05);
  if (i < 0) i = words.length - 1;
  const endP = (w: any) => /[.!?…,;:]$/.test(String(w.w || ''));
  let a = i, b = i;
  while (a > 0 && words[a].start - words[a - 1].end < 0.45 && !endP(words[a - 1]) && b - a < 11) a--;
  while (b < words.length - 1 && words[b + 1].start - words[b].end < 0.45 && !endP(words[b]) && b - a < 11) b++;
  const ws = words.slice(a, b + 1);
  const st = L.r2(Math.max(0, ws[0].start - 0.08)), en = L.r2(ws[ws.length - 1].end + 0.35);
  const text = ws.map((w) => String(w.w)).join(' ');
  ctx.addEl('text', {text: text.charAt(0).toUpperCase() + text.slice(1).toLowerCase(), start: st, end: en, anim: 'spoken', wt: ws.map((w) => L.r2(w.start - st)), look: 'outline', size: 80, y: 700, sfx: undefined, width: 900, x: 0.5, autofit: true}, st);
  ctx.say(`Đã tạo chữ cho câu: "${text}" — từng từ hiện đúng lúc đọc`);
}
function TextTab({ctx}: any) {
  const {addEl} = ctx;
  return (
    <>
      <button className="ccbig" onClick={() => addEl('text', {text: 'Chữ mới'})}>
        <Ic n="Plus" s={18} /> Văn bản mặc định
      </button>
      <h4>Kiểu chữ</h4>
      <div className="ccgrid">
        {L.TEXT_LOOKS.filter(([k]) => k).map(([k, l]) => (
          <button key={k} className="cccard" onClick={() => addEl('text', {text: 'Chữ mới', look: k})} title={'Thêm chữ kiểu ' + l}>
            <div className="demo"><span style={{fontWeight: 900, fontSize: 20, ...(LOOK_DEMO[k] || {})}}>Abc</span></div>
            <small>{l}</small>
          </button>
        ))}
      </div>
      <button className="ccbig" onClick={() => spokenText(ctx)} title="Lấy câu đang nói ở vạch đỏ (theo lời nhận giọng) -> khối chữ đúng thời gian câu đó, từng từ bật lên đúng lúc được đọc">
        <Ic n="AudioLines" s={18} /> Chữ theo câu đang nói (tại vạch đỏ)
      </button>
      <h4>Chữ động kiểu AE (từng ký tự / từng từ)</h4>
      <div className="ccgrid">
        {L.TEXT_ANIMS.filter(([k]) => ['stagger', 'wave', 'flip3d', 'maskUp', 'rise', 'typeCursor', 'glitch', 'scramble'].includes(k)).map(([k, l]) => (
          <button key={k} className="cccard" onClick={() => addEl('text', {text: 'Chữ chuyển động', anim: k, mblur: true})} title={'Thêm chữ hiện kiểu ' + l}>
            <div className="demo"><Ic n="Type" s={20} /></div>
            <small>{l.replace('✦ ', '')}</small>
          </button>
        ))}
        <button className="cccard" onClick={() => addEl('text3d')} title="Chữ khối 3D xoay trong không gian">
          <div className="demo" style={{color: TYPE_COLOR.text3d}}><Ic n="Box" s={22} /></div>
          <small>Chữ 3D</small>
        </button>
      </div>
      <h4>Hoạt ảnh chữ thường dùng</h4>
      <div className="ccgrid">
        {([['pop', 'Bật ra'], ['type', 'Gõ từng chữ'], ['words', 'Bật từng từ'], ['up', 'Trượt lên'], ['wipe', 'Quét ngang'], ['drop', 'Rơi nảy']] as [string, string][]).map(([k, l]) => (
          <button key={k} className="cccard" onClick={() => addEl('text', {text: 'Chữ mới', anim: k})}>
            <div className="demo"><Ic n="Type" s={20} /></div>
            <small>{l}</small>
          </button>
        ))}
      </div>
    </>
  );
}
function GfxTab({ctx}: any) {
  const card = (ty: string, extra?: any, name?: string, icon?: string) => (
    <button key={ty + (name || '')} className="cccard" onClick={() => ctx.addEl(ty, extra)}>
      <div className="demo" style={{color: TYPE_COLOR[ty]}}><Ic n={icon || TYPE_ICON[ty]} s={26} /></div>
      <small>{name || TYPE_NAME[ty]}</small>
    </button>
  );
  return (
    <>
      <h4>Người nói (nhường chỗ cho đồ họa)</h4>
      <div className="ccgrid">
        {card('presenter', {mode: 'card'}, 'Thu thành thẻ', 'RectangleVertical')}
        {card('presenter', {mode: 'split', s: undefined}, 'Nửa màn dưới', 'PanelBottom')}
        {card('presenter', {mode: 'corner', s: 0.3}, 'Góc nhỏ', 'PictureInPicture2')}
        {card('presenter', {mode: 'window', s: 0.64}, 'Cửa sổ', 'AppWindow')}
      </div>
      <p className="hint">Nền phía sau: giấy be nét đứt (đổi được ở cột phải). Chữ đặt trong lúc này tự đổi sang màu mực đậm.</p>
      <h4>Dựng theo nhịp nhạc (khung, dải chéo, màn đen, viền phim)</h4>
      {(() => {
        const v = (ctx.data.assets || []).map((x: any) => x.path).find((p: string) => /\.(mp4|mov|m4v|webm)$/i.test(p) && !/\/(_xu-ly|nhac|giong-doc)\//.test(p)) || ctx.data.info.video;
        return (
          <div className="ccgrid">
            {card('beatFrames', {src: v, collapse: true, exit: 'expand'}, 'Khung nhịp')}
            {card('beatFrames', {src: v, soft: true, every: 2, collapse: false, exit: 'expand'}, 'Khung hiện dần (nhạc êm)', 'Rows3')}
            {card('beatStrips', {src: v, count: 3}, 'Dải chéo')}
            {card('beatStrips', {src: v, count: 3, soft: true, every: 2}, 'Dải chéo mềm', 'Slash')}
            {card('solid', {color: '#000000', fadeIn: 0.3, fadeOut: 0.3}, 'Màn đen')}
            {card('bars', {}, 'Viền phim')}
          </div>
        );
      })()}
      <p className="hint">Khung / dải bật theo vạch nhịp nhạc (Âm thanh → Nhịp nhạc → Dò nhịp). Chưa dò nhịp thì tự chia đều. Đổi cảnh, số khung, bố cục ở cột phải — bố cục tự theo khung dọc / vuông / ngang.</p>
      <h4>Đồ họa biên tập</h4>
      <div className="ccgrid">{['phrase', 'counter', 'stamp', 'tabs', 'tiles', 'note', 'bubble', 'spark'].map((ty) => card(ty))}</div>
      <h4>Biểu đồ (infographic)</h4>
      <div className="ccgrid">
        {card('chart', {kind: 'bar'}, 'Cột', 'ChartColumn')}
        {card('chart', {kind: 'hbar', title: 'So sánh giá', data: 'Căn A: 2,5, Căn B: 3,2, Căn C: 2,8', unit: 'tỷ'}, 'Thanh ngang', 'ChartBar')}
        {card('chart', {kind: 'donut', title: 'Cơ cấu căn hộ', data: '1PN: 30, 2PN: 50, 3PN: 20', unit: ''}, 'Tròn', 'ChartPie')}
        {card('chart', {kind: 'line', title: 'Giá qua các năm', data: '2022: 45, 2023: 52, 2024: 58, 2025: 66', unit: 'tr/m²'}, 'Đường', 'ChartLine')}
        {card('chart', {kind: 'progress', title: 'Tiến độ xây dựng', data: 'Hoàn thiện: 75', max: 100, unit: '%'}, 'Tiến độ', 'Loader')}
      </div>
      <h4>Hình vẽ ra (mũi tên, khoanh, chú thích)</h4>
      <div className="ccgrid">
        {L.SHAPE_KINDS.map(([k, l]) => card('shape', {kind: k, ...(k === 'callout' ? {text: 'Chú thích', x: 540, y: 900, x2: 760, y2: 760} : k === 'circle' || k === 'box' || k === 'bracket' ? {x: 540, y: 900, w: 380, h: 220} : k === 'underline' ? {x: 270, y: 900, w: 540} : k === 'check' || k === 'cross' ? {x: 540, y: 900, w: 220, ...(k === 'cross' ? {color: '#ff4d4d'} : {})} : {})}, l, ({arrow: 'MoveUpRight', line: 'Slash', circle: 'Circle', underline: 'Underline', box: 'Square', bracket: 'Brackets', callout: 'MessageSquareDot', check: 'Check', cross: 'X'} as any)[k]))}
      </div>
      <h4>Cảnh dựng sẵn (điền nội dung là xong)</h4>
      <div className="ccgrid">
        {card('scene', {kind: 'intro', title: 'Tiêu đề video', kicker: 'Review', sub: 'Dòng phụ', y: 640, sfx: 'riser'}, 'Mở đầu', 'Clapperboard')}
        {card('scene', {kind: 'pricetable'}, 'Bảng giá', 'Table')}
        {card('scene', {kind: 'compare', title: 'So sánh', a: {name: 'Căn A', items: ['Ưu điểm', '- Nhược điểm']}, b: {name: 'Căn B', items: ['Ưu điểm', '- Nhược điểm']}, rows: undefined, sfx: 'whoosh'}, 'So sánh A–B', 'Columns2')}
        {card('scene', {kind: 'amenities', title: 'Tiện ích', rows: [{icon: 'School', text: 'Trường học', dist: '500m'}, {icon: 'ShoppingCart', text: 'Siêu thị', dist: '1km'}], sfx: 'pop'}, 'Tiện ích', 'MapPinned')}
        {card('scene', {kind: 'stats', title: '', rows: 'Diện tích: 72 m² | Tầng: 18 | Giá/m²: 35 tr | Hướng: Đông Nam', sfx: 'riser'}, 'Ô số liệu', 'LayoutGrid')}
        {card('scene', {kind: 'outro', title: 'Follow để xem tập sau', sub: '', y: 640, sfx: 'bell'}, 'Kết (follow)', 'UserPlus')}
      </div>
      <h4>3D</h4>
      <div className="ccgrid">
        {card('text3dPro', {}, 'Chữ 3D thật · vàng', 'Boxes')}
        {card('text3dPro', {mat: 'chrome', anim: 'spin', text: 'SIÊU PHẨM', sub: ''}, 'Chữ 3D thật · chrome', 'Boxes')}
        {card('photo3d', {}, 'Ảnh bay 3D quanh người', 'GalleryHorizontalEnd')}
        {card('photo3d', {layout: 'fan', behind: false}, 'Ảnh 3D xoè quạt', 'GalleryHorizontalEnd')}
        {card('photo3d', {layout: 'stack', behind: false}, 'Xấp ảnh 3D lật', 'GalleryHorizontalEnd')}
        {card('photo3d', {layout: 'wall', behind: false}, 'Tường ảnh 3D', 'GalleryHorizontalEnd')}
        {card('screen3d', {}, 'Màn hình hologram', 'MonitorPlay')}
        {card('screen3d', {look: 'device', pages: [], enter: 'fly'}, 'Máy tính bảng 3D (video)', 'MonitorPlay')}
        {card('screen3d', {look: 'glass', pages: []}, 'Khung kính 3D (video)', 'MonitorPlay')}
        {card('screen3d', {look: 'phone', pages: [], x: 300, w: 380}, 'Điện thoại 3D', 'Smartphone')}
        {card('screen3d', {look: 'curved', pages: [], x: 540, y: 760, w: 900}, 'Màn hình cong 3D', 'MonitorPlay')}
        {card('screen3d', {look: 'neon'}, 'Bảng neon', 'Zap')}
        {card('screen3d', {look: 'tv', pages: []}, 'TV 3D', 'Tv')}
        {card('screen3d', {look: 'billboard', pages: [{title: 'MỞ BÁN', text: 'Chỉ từ 2,9 tỷ'}]}, 'Bảng LED', 'RectangleHorizontal')}
        {card('screen3d', {look: 'card'}, 'Thẻ trắng nổi 3D', 'StickyNote')}
        {card('object3d', {}, 'Ghim vị trí 3D', 'MapPinned')}
        {card('object3d', {items: [{kind: 'house', x: 540, y: 1150, size: 300}, {kind: 'pin', x: 540, y: 1150, size: 170, lift: 300, at: 0.9}]}, 'Nhà + ghim 3D', 'House')}
        {card('object3d', {items: [{kind: 'tag', x: 540, y: 900, size: 220, text: '3,2 TỶ', sub: '85m² · 2PN'}]}, 'Bảng giá 3D', 'Gem')}
        {card('text3d', {face: 'gold'}, 'Chữ 3D vàng', 'Box')}
        {card('text3d', {face: 'chrome', motion: 'spin', text: 'SIÊU PHẨM'}, 'Chữ 3D bạc', 'Box')}
        {L.CARD_MOVES.slice(0, 4).map(([k, l]) => card('card3d', {move: k}, 'Ảnh 3D · ' + l, 'Rotate3d'))}
      </div>
      <h4>Khối có sẵn</h4>
      <div className="ccgrid">{['orbit', 'mapTour', 'map', 'chip', 'priceHook', 'rangeCard', 'bigQuestion', 'checklist', 'cta', 'dayBadge', 'pip', 'broll', 'audio'].map((ty) => card(ty))}</div>
    </>
  );
}
function StickerTab({ctx}: any) {
  const add = (icon: string) => ctx.addEl('sticker', {icon});
  const st = L.withStyle(ctx.plan, ctx.data).style || {};
  const mine: string[] = st.icons?.set || [];
  const lay = st.layout || {};
  return (
    <>
      {mine.length > 0 && (
        <>
          <h4>Icon theo phong cách mẫu</h4>
          <div className="ccgrid sm">
            {mine.map((n) => (
              <button key={n} className="cccard" onClick={() => add(n)} title={n}>
                <div className="demo" style={{fontSize: 28, color: st.icons?.color}}>{/^[A-Z]/.test(n) ? <Ic n={n} s={26} /> : n}</div>
              </button>
            ))}
          </div>
          <div className="ccgrid sm">
            {mine.slice(0, 4).map((n) => (
              <button key={'c' + n} className="cccard" onClick={() => ctx.addEl('chip', {icon: n})} title={'Nhãn có icon ' + n}>
                <div className="demo" style={{fontSize: 18}}>{/^[A-Z]/.test(n) ? <Ic n={n} s={18} /> : n} Nhãn</div>
              </button>
            ))}
          </div>
          <p className="hint">Học từ video mẫu: {st.icons?.kind === 'emoji' ? 'emoji' : 'icon nét'}{st.icons?.bg && st.icons.bg !== 'none' ? ', có nền' : ''}{lay.align ? `, chữ căn ${({left: 'trái', right: 'phải', center: 'giữa'} as any)[lay.align]}` : ''}{lay.iconPos && lay.iconPos !== 'none' ? `, icon bên ${({left: 'trái', right: 'phải', above: 'trên', below: 'dưới'} as any)[lay.iconPos]} chữ` : ''}.</p>
        </>
      )}
      <h4>Emoji</h4>
      <div className="ccgrid sm">
        {EMOJIS.map((n) => (
          <button key={n} className="cccard" onClick={() => add(n)}>
            <div className="demo" style={{fontSize: 28}}>{n}</div>
          </button>
        ))}
      </div>
      <h4>Biểu tượng</h4>
      <div className="ccgrid sm">
        {['ArrowDown', 'ArrowUp', 'ArrowRight', 'ArrowLeft', 'MoveDown', 'Hand', 'Pointer', 'Heart', 'Star', 'Flame', 'Check', 'X', 'CircleAlert', 'Sparkles', 'ThumbsUp', 'Zap', 'Crown', 'Gift', 'Bell', 'MapPin'].map((n) => (
          <button key={n} className="cccard" onClick={() => add(n)} title={n}>
            <div className="demo"><Ic n={n} s={26} /></div>
          </button>
        ))}
      </div>
    </>
  );
}
function FxTab({ctx}: any) {
  const {addEl, plan, setP} = ctx;
  const icons: Record<string, string> = {smooth: 'Waves', punch: 'ZoomIn', in: 'Maximize2', out: 'Minimize2', pulse: 'Activity', shake: 'Vibrate'};
  return (
    <>
      <h4>Zoom video chính (thêm ở vạch đỏ)</h4>
      <div className="ccgrid">
        {L.ZOOM_STYLES.map(([k, l]) => (
          <button key={k} className="cccard" onClick={() => addEl('zoom', {style: k})}>
            <div className="demo" style={{color: TYPE_COLOR.zoom}}><Ic n={icons[k] || 'ZoomIn'} s={26} /></div>
            <small>{l}</small>
          </button>
        ))}
      </div>
      <ShotsBox ctx={ctx} />
      <h4>Hiệu ứng khung hình (áp cả khung, mặc định 2 giây)</h4>
      <div className="ccgrid">
        {L.FRAME_FX.map(([k, l]) => (
          <button key={k} className="cccard" onClick={() => addEl('fx', {style: k})}>
            <div className="demo" style={{color: '#a78bfa'}}><Ic n={({shake: 'Vibrate', glitch: 'Zap', rgb: 'Layers', flash: 'Sun', vhs: 'Tv', blur: 'Droplets', beat: 'Music2', bw: 'Contrast'} as any)[k] || 'Wand'} s={26} /></div>
            <small>{l}</small>
          </button>
        ))}
      </div>
      <h4>Lớp hiệu ứng phủ (hoà trộn với video — kiểu AE)</h4>
      <div className="ccgrid">
        {L.OVERLAY_KINDS.map(([k, l]) => (
          <button key={k} className="cccard" onClick={() => addEl('overlay', {kind: k, ...(k === 'filmburn' ? {} : {})}, k === 'filmburn' ? Math.max(0, ctx.t - 0.5) : undefined)}>
            <div className="demo" style={{color: TYPE_COLOR.overlay}}><Ic n={({lightleak: 'SunMedium', flare: 'Sun', rays: 'Sunrise', bokeh: 'CircleDot', particles: 'Sparkle', sparkle: 'Sparkles', filmburn: 'Flame', dust: 'Film', grain: 'Grip', snow: 'Snowflake', confetti: 'PartyPopper'} as any)[k] || 'Wand'} s={26} /></div>
            <small>{l}</small>
          </button>
        ))}
      </div>
      <AeAutoBox ctx={ctx} />
      <label className="chk">
        <input type="checkbox" checked={(plan.cutFx || '').includes('flash')} onChange={(e) => setP({cutFx: e.target.checked ? 'flash' : undefined})} /> Chớp sáng ở chỗ đổi cảnh trong video gốc
      </label>
      <p className="hint">Hiệu ứng hiện / ẩn của từng chữ, ảnh: chọn khối rồi mở tab <b>Hoạt ảnh</b> ở cột phải.</p>
    </>
  );
}
/* ---- bám vật thể (motion tracking, scripts/track.py) ---- */
function TrackBox({ctx, i, el}: any) {
  const [busy, setBusy] = useState(false);
  const n = Array.isArray(el.trackPts) ? el.trackPts.length : 0;
  const run = async () => {
    setBusy(true);
    ctx.say('Đang bám vật thể…');
    try {
      const r = await api(`/api/video/${ENC}/track`, {plan: ctx.plan, i});
      ctx.setEl(i, {trackPts: r.pts});
      ctx.say(`Đã bám: ${r.pts.length} điểm — khối sẽ chạy theo vật. Ctrl+Z để bỏ`);
    } catch (e: any) {
      ctx.say(e.message);
    }
    setBusy(false);
  };
  return (
    <div className="row" style={{gap: 6, alignItems: 'center', flexWrap: 'wrap'}}>
      <button disabled={busy} onClick={run} title={el.type === 'shape' && ['arrow', 'line', undefined].includes(el.kind) ? 'Bám chỗ đầu mũi tên đang chỉ vào' : 'Bám chỗ tâm khối đang nằm (ở lúc khối bắt đầu)'}>
        <Ic n="Crosshair" s={14} /> {busy ? 'Đang bám…' : n ? 'Bám lại vật thể' : 'Bám vật thể'}
      </button>
      {n > 0 && <button onClick={() => ctx.setEl(i, {trackPts: undefined})}><Ic n="X" s={14} /> Bỏ bám</button>}
      <small className="hint" style={{margin: 0}}>Đặt khối lên vật (cái bàn, cửa sổ…) ở lúc khối bắt đầu rồi bấm — khối dính theo vật khi máy quay di chuyển.</small>
    </div>
  );
}
/* ---- tự đặt lớp hiệu ứng + bắt nhịp nhạc (scripts/ae.py) ---- */
function AeAutoBox({ctx}: any) {
  const {plan, commit, say} = ctx;
  const [busy, setBusy] = useState('');
  const run = async (op: string) => {
    setBusy(op);
    try {
      const r = await api(`/api/video/${ENC}/ae`, {plan, op});
      commit(r.plan);
      say(r.msg + ' — Ctrl+Z để hoàn tác');
    } catch (e: any) {
      say(e.message);
    }
    setBusy('');
  };
  return (
    <div className="row" style={{gap: 6, flexWrap: 'wrap', margin: '6px 0'}}>
      <button disabled={!!busy} onClick={() => run('tu-gan')} title="Light leak ở mở đầu, cháy phim ở điểm nối khác cảnh, lấp lánh ở kêu gọi cuối…">
        <Ic n="Wand2" s={14} /> {busy === 'tu-gan' ? 'Đang đặt…' : 'Tự đặt lớp hiệu ứng'}
      </button>
      <button disabled={!!busy} onClick={() => run('bat-nhip')} title="Dời điểm hiện của chữ, zoom, hiệu ứng tới nhịp nhạc nền gần nhất (lệch ≤ 0,15s)">
        <Ic n="Music2" s={14} /> {busy === 'bat-nhip' ? 'Đang bắt nhịp…' : 'Bắt nhịp nhạc'}
      </button>
    </div>
  );
}
/* ---- cỡ cảnh tự động: toàn / trung / cận, cắt thẳng ở chỗ ngắt câu (thay cho zoom) ---- */
function ShotsBox({ctx}: any) {
  const {plan, commit, say} = ctx;
  const [busy, setBusy] = useState(false);
  const [dens, setDens] = useState('thua');
  const shots: any[] = plan.shots || [];
  const n = (k: string) => shots.filter((x) => x.k === k).length;
  const run = async (off = false) => {
    setBusy(true);
    try {
      const r = await api(`/api/video/${ENC}/shots`, {plan, density: dens, off});
      commit(r.plan);
      say(off ? 'Đã tắt đổi cỡ cảnh' : `Đã tạo ${r.n} cảnh toàn / trung / cận — Ctrl+Z để hoàn tác`);
    } catch (e: any) {
      say(e.message);
    }
    setBusy(false);
  };
  return (
    <div className="card">
      <div className="ctitle"><Ic n="Clapperboard" s={14} /> Cỡ cảnh tự động (toàn · trung · cận)</div>
      <p className="hint">Như quay nhiều máy: đổi cỡ khung đúng chỗ ngắt câu, hoà trộn nhẹ giữa 2 cỡ, phóng quanh mặt người nói — không zoom, không giật. {shots.length ? <>Đang có <b>{shots.length}</b> cảnh: toàn {n('toan')} · trung {n('trung')} · cận {n('can')}.</> : plan.shots ? 'Đang tắt.' : 'Chưa có.'}</p>
      <div className="row">
        <Sel value={dens} onChange={setDens} opts={[['thua', 'Thưa (≥ 14s/cảnh)'], ['vua', 'Vừa (≥ 9s)'], ['day', 'Dày (≥ 6s)']]} />
        <button className="pri" disabled={busy} onClick={() => run()}><Ic n="Wand2" /> {shots.length ? 'Tạo lại' : 'Tạo'}</button>
        {shots.length > 0 && <button disabled={busy} onClick={() => run(true)}>Tắt</button>}
      </div>
      {shots.length > 0 && (
        <Fld label="Khi đổi cỡ cảnh">
          <Sel value={String(plan.shotFade ?? 0.5)} onChange={(v: string) => ctx.setP({shotFade: +v === 0.5 ? undefined : +v})} opts={[['0', 'Cắt thẳng'], ['0.3', 'Hoà trộn nhanh (0,3s)'], ['0.5', 'Hoà trộn nhẹ (0,5s)'], ['0.9', 'Hoà trộn chậm (0,9s)']]} />
        </Fld>
      )}
    </div>
  );
}
function TransTab({ctx}: any) {
  const {plan, sel, setP, data} = ctx;
  const segs = L.segsOf(plan, ctx.dur0);
  const q = sel?.kind === 'seg' && sel.i < segs.length - 1 ? sel.i : sel?.kind === 'jsfx' ? (sel as any).q : -1;
  const key = q >= 0 ? L.jKey(segs[q][1], segs[q + 1][0]) : '';
  const now = q >= 0 ? plan.joinFx?.[key] || 'auto' : plan.transition || 'auto';
  const icons: Record<string, string> = {auto: 'Wand2', zoom: 'ZoomIn', fade: 'Blend', cut: 'Scissors', flash: 'Zap', whip: 'Wind', slide: 'MoveRight', up: 'MoveUp', zoomin: 'Focus', blur: 'Droplets'};
  const apply = (v: string) => {
    if (q >= 0) {
      const jf = {...(plan.joinFx || {})};
      if (v === 'auto') delete jf[key];
      else jf[key] = v;
      setP({joinFx: Object.keys(jf).length ? jf : undefined});
    } else setP({transition: v === 'auto' ? undefined : v});
  };
  return (
    <>
      <p className="hint">
        {q >= 0 ? <>Đang đổi <b>điểm nối {q + 1}</b> (đoạn {q + 1} → {q + 2}).</> : <>Áp cho <b>mọi điểm nối</b>. Muốn đổi riêng 1 chỗ: bấm vào điểm nối (◆) hoặc đoạn video trên timeline.</>}
        {segs.length < 2 && <><br />Video chưa có điểm nối — tách đoạn (S) trên timeline trước.</>}
      </p>
      <div className="ccgrid">
        {L.JOIN_FX.map(([k, l]) => (
          <button key={k} className={'cccard' + (now === k ? ' on' : '')} onClick={() => apply(k)}>
            <div className="demo"><Ic n={icons[k] || 'ArrowLeftRight'} s={24} /></div>
            <small>{l}</small>
          </button>
        ))}
      </div>
    </>
  );
}
function FilterTab({ctx}: any) {
  const {plan, setP, t, data, dur0} = ctx;
  const c = plan.color || {};
  const src = L.outToSrc(plan, t, dur0);
  const img = `/api/video/${ENC}/frame?t=${(Math.round(src * 2) / 2).toFixed(1)}`;
  const same = (v: any) => JSON.stringify(Object.fromEntries(Object.entries(c).filter(([k]) => k !== 'all'))) === JSON.stringify(v);
  return (
    <>
      <div className="ccgrid">
        {PRESETS.map(([n, v]) => (
          <button key={n} className={'cccard flt' + (same(v) ? ' on' : '')} onClick={() => setP({color: Object.keys(v).length ? {...v, all: c.all} : undefined})}>
            <div className="demo ph" style={{backgroundImage: `url(${img})`, filter: colorFilter(v) || undefined}}>
              {v.warmth ? <i style={{background: v.warmth > 0 ? 'rgb(255,150,40)' : 'rgb(40,130,255)', opacity: Math.abs(v.warmth) / 160}} /> : null}
              {v.tint && v.tintAmount ? <i style={{background: v.tint, opacity: v.tintAmount / 160}} /> : null}
              {v.vignette ? <i style={{background: `radial-gradient(ellipse, transparent 45%, rgba(0,0,0,${v.vignette / 110}))`}} /> : null}
            </div>
            <small>{n}</small>
          </button>
        ))}
      </div>
      <p className="hint">Ảnh mẫu lấy từ khung ở vạch đỏ. Chỉnh chi tiết ở tab <b>Điều chỉnh</b>.</p>
    </>
  );
}

/* tự cắt khoảng lặng & từ đệm */
function autoTrim(ctx: any, gap = 0.6, fillers = true) {
  const {plan, data, dur0, commit, say} = ctx;
  if (!(data.words || []).length) return say('Video chưa có mốc lời nói (chạy Chuẩn bị trước)');
  const cuts = L.silenceCuts(plan, data, gap, fillers);
  if (!cuts.length) return say('Không thấy khoảng lặng / từ đệm nào cần cắt');
  const n = L.cutRanges(plan, dur0, cuts);
  const saved = L.outDur(plan, dur0) - L.outDur(n, dur0);
  commit(n);
  say(`Đã cắt ${cuts.length} chỗ, video ngắn đi ${saved.toFixed(1)} giây (Ctrl+Z để hoàn tác)`);
}
function SilenceBox({ctx}: any) {
  const {plan, data} = ctx;
  const [gap, setGap] = useState(0.6);
  const [fil, setFil] = useState(true);
  const cuts = (data.words || []).length ? L.silenceCuts(plan, data, gap, fil) : [];
  const sec = cuts.reduce((s: number, [a, b]: number[]) => s + b - a, 0);
  return (
    <div className="card">
      <div className="ctitle"><Ic n="ScissorsLineDashed" s={14} /> Tự cắt khoảng lặng & từ đệm</div>
      <Fld label="Cắt chỗ lặng dài hơn">
        <Slide value={Math.round(gap * 10)} min={3} max={20} onChange={(x: number) => setGap(x / 10)} show={(x: number) => (x / 10).toFixed(1) + ' giây'} />
      </Fld>
      <label className="chk"><input type="checkbox" checked={fil} onChange={(e) => setFil(e.target.checked)} /> Cắt cả từ đệm đứng riêng (à, ừ, ừm, ờ…)</label>
      <p className="hint">{cuts.length ? <>Sẽ cắt <b>{cuts.length}</b> chỗ · ngắn đi <b>{sec.toFixed(1)}s</b>. Chừa 0,12s mỗi bên cho khỏi cụt chữ.</> : 'Không có chỗ nào cần cắt với mức này.'}</p>
      <button className="pri" disabled={!cuts.length} onClick={() => autoTrim(ctx, gap, fil)}><Ic n="Scissors" /> Cắt ngay</button>
    </div>
  );
}

/* ---- DỰNG THÔ: người dùng tự cắt ghép + chuyển cảnh trước, Claude chỉ lo chữ / minh họa -> đỡ tốn lượt Claude ---- */
function RoughTab({ctx}: any) {
  const {plan, setP, data, save, say} = ctx;
  const n = (plan.segments || []).length;
  const [busy, setBusy] = useState(false);
  const [catLang, setCatLang] = useState(true);
  if (data.info?.tho)
    return (
      <>
        <div className="card">
          <div className="ctitle"><Ic n="Clapperboard" s={14} /> Dựng thô — trước khi chuẩn bị</div>
          <p className="hint">
            Mỗi clip là 1 khối riêng trên track Video, xếp theo thứ tự. Tự cắt (phím S rồi Delete, hoặc kéo mép khối), kéo khối để đổi thứ tự, chỉnh khung hình… Chuyển cảnh không chọn thì tool tự thêm (cùng clip → zoom cut, khác clip → mờ chồng). Bấm Xong là tool tự nhận giọng, tạo phụ đề. (chưa có phụ đề
            — sẽ nhận giọng sau). Chữ / ảnh thêm ở bước này sẽ KHÔNG được giữ.
          </p>
          <p className="hint">{n ? `Đang giữ ${n} đoạn.` : 'Chưa cắt đoạn nào (dùng cả video).'}</p>
          <label className="chk">
            <input type="checkbox" checked={catLang} onChange={(e) => setCatLang(e.target.checked)} /> Sau khi nhận giọng, tự cắt à / ừ / ờ… và khoảng lặng dài còn sót
          </label>
          <button
            className="pri"
            disabled={busy}
            onClick={async () => {
              if (!confirm('Xong dựng thô?\n\nTool sẽ xuất bản thô thành 1 video liền (dung-tho.mp4), cất clip gốc vào _nguon-tho/, rồi Chuẩn bị đầy đủ (nhận giọng, phụ đề…) trên video đó.')) return;
              setBusy(true);
              try {
                await save(true);
                await api(`/api/video/${ENC}/run`, {action: 'xongtho', args: catLang ? ['--cat-lang'] : []});
                location.href = '/?p=' + ENC;
              } catch (e: any) {
                say(e.message);
                setBusy(false);
              }
            }}
          >
            <Ic n="CircleCheck" /> Xong dựng thô → Chuẩn bị
          </button>
        </div>
        <AddTab ctx={ctx} />
      </>
    );
  return (
    <>
      <div className="card">
        <div className="ctitle"><Ic n="Clapperboard" s={14} /> Dựng thô trước — tiết kiệm lượt Claude</div>
        <p className="hint">
          1. Cắt bỏ đoạn hỏng / câu đọc lại / khoảng lặng (dưới đây, hoặc phím <kbd>S</kbd> tách rồi Delete đoạn thừa trên track Video).<br />
          2. Chọn chuyển cảnh ở điểm nối (tab <b>Chuyển cảnh</b>).<br />
          3. Tích ô dưới rồi <b>Lưu</b>. Claude sẽ GIỮ NGUYÊN phần cắt ghép này, chỉ thêm chữ, minh họa, phụ đề, âm thanh — làm nhanh hơn, tốn ít lượt hơn.
        </p>
        <label className="chk">
          <input type="checkbox" checked={!!plan.roughCut} onChange={(e) => setP({roughCut: e.target.checked || undefined})} /> <b>Đã dựng thô xong</b> — Claude không cắt / sắp lại nữa
        </label>
        <p className="hint">{n ? `Đang giữ ${n} đoạn.` : 'Chưa cắt đoạn nào (dùng cả video).'}</p>
      </div>
      <AddTab ctx={ctx} />
    </>
  );
}
function AddTab({ctx}: any) {
  const {addEl, split, plan, commit, dur0, say, setP, snapCuts} = ctx;
  return (
    <>
      <SilenceBox ctx={ctx} />
      <h4>Cắt video gốc</h4>
      <div className="col">
        <button onClick={split}>
          <Ic n="Scissors" /> Tách tại vạch đỏ <kbd>S</kbd>
        </button>
        <p className="hint">Tách 2 lần quanh đoạn thừa, chọn đoạn đó trên track Video rồi bấm Delete. Hoặc kéo mép đoạn để cắt bớt đầu/cuối. Khối phía sau tự dời theo.</p>
        <button onClick={snapCuts} disabled={!plan.segments?.length} title="Dời mép mỗi đoạn tới chỗ lặng gần nhất (±0,15s) để không cắt giữa từ">
          <Ic n="Wand2" /> Làm mượt điểm cắt
        </button>
        <Fld label="Chuyển cảnh ở điểm nối (mặc định)">
          <Sel value={plan.transition || 'auto'} onChange={(v: string) => setP({transition: v === 'auto' ? undefined : v})} opts={L.JOIN_FX} />
        </Fld>
        <p className="hint">Tự động: nối 2 đoạn cùng một lần quay → <b>zoom cut</b> (đổi cỡ khung, che cú nhảy); khác lần quay → <b>mờ chồng</b> 0,2s. Tiếng luôn được vuốt nhẹ ở chỗ nối. Đổi riêng từng điểm nối ở cột Thuộc tính của đoạn.</p>
        <label className="chk">
          <input type="checkbox" checked={(plan.cutFx || '').includes('flash')} onChange={(e) => setP({cutFx: e.target.checked ? 'flash' : undefined})} /> Chớp sáng ở chỗ đổi cảnh trong video gốc
        </label>
        {plan.segments && (
          <button
            onClick={() => {
              if (!confirm('Bỏ mọi chỗ cắt, dùng lại video đầy đủ? (vị trí các khối KHÔNG tự dời lại — dùng Hoàn tác nếu muốn quay về chính xác)')) return;
              const p = L.clone(plan);
              delete p.segments;
              commit(p);
              say('Đã dùng lại video đầy đủ');
            }}
          >
            <Ic n="RotateCcw" /> Dùng lại video đầy đủ
          </button>
        )}
      </div>
      <h4>Phím tắt</h4>
      <ul className="keys">
        <li><kbd>Space</kbd> phát / dừng</li>
        <li><kbd>←</kbd><kbd>→</kbd> lùi/tới 1 khung (giữ Shift: 1 giây)</li>
        <li><kbd>S</kbd> tách đoạn video</li>
        <li><kbd>Delete</kbd> xoá khối đang chọn</li>
        <li><kbd>Ctrl</kbd>+<kbd>D</kbd> nhân bản khối</li>
        <li><kbd>,</kbd> <kbd>.</kbd> dời khối 0,1 giây</li>
        <li><kbd>Ctrl</kbd>+<kbd>Z</kbd> hoàn tác, <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>Z</kbd> làm lại</li>
        <li><kbd>Ctrl</kbd>+<kbd>S</kbd> lưu · giữ <kbd>Alt</kbd> khi kéo để tắt hút</li>
      </ul>
      <p className="hint">Trên Mac dùng ⌘ thay cho Ctrl.</p>
    </>
  );
}

/* ảnh nhỏ do máy làm sẵn (clip-thumb, có bộ nhớ đệm) — chỉ tạo trình phát video khi rê chuột; dự án nhiều file (video dài) không phải mở hàng trăm video cùng lúc */
function VidThumb({path}: any) {
  const [hov, setHov] = useState(false);
  return (
    <span style={{display: 'block', width: '100%', height: '100%', position: 'relative'}} onMouseEnter={() => setHov(true)} onMouseLeave={() => setHov(false)}>
      <img src={`/api/video/${ENC}/clip-thumb?f=${encodeURIComponent(path)}`} loading="lazy" />
      {hov && <video src={fileUrl(path)} muted autoPlay loop playsInline style={{position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover'}} />}
    </span>
  );
}

function Thumb({a}: any) {
  if (a.kind === 'image') return <img src={fileUrl(a.path)} loading="lazy" />;
  if (a.kind === 'video')
    return <VidThumb path={a.path} />;
  return (
    <div className="aud">
      <Ic n="Music" s={28} />
    </div>
  );
}
function UploadBtn({ctx, label = 'Tải file lên', accept, onDone}: any) {
  const [p, setP] = useState<number | null>(null);
  const ref = useRef<HTMLInputElement>(null);
  const go = async (files: FileList | File[]) => {
    const got: string[] = [];
    for (const f of Array.from(files)) {
      const path = 'assets/' + f.name.replace(/[\\/:*?"<>|#]/g, '_');
      setP(0);
      await upload(path, f, setP);
      got.push(path);
    }
    setP(null);
    await ctx.reloadAssets();
    ctx.say(`Đã thêm ${got.length} file vào assets/`);
    onDone && onDone(got);
  };
  return (
    <div
      className="drop"
      onDragOver={(e) => e.preventDefault()}
      onDrop={(e) => {
        e.preventDefault();
        go(e.dataTransfer.files);
      }}
      onClick={() => ref.current?.click()}
    >
      <input ref={ref} type="file" multiple accept={accept} hidden onChange={(e) => e.target.files && go(e.target.files)} />
      <Ic n="Upload" /> {p == null ? label + ' (hoặc kéo thả vào đây)' : `Đang tải… ${Math.round(p * 100)}%`}
    </div>
  );
}

function SrcTab({ctx}: any) {
  const {data, plan, total, dur0, t, commit, say, setSel} = ctx;
  const clips: any[] = data.clips || [{file: 'Video', start: 0, end: dur0}];
  const [ci, setCi] = useState(0);
  const c = clips[Math.min(ci, clips.length - 1)];
  const v = useRef<HTMLVideoElement>(null);
  const [now, setNow] = useState(c.start);
  const [inP, setIn] = useState<number | null>(null);
  const [outP, setOut] = useState<number | null>(null);
  const [playing, setPlaying] = useState(false);
  const stopAt = useRef<number | null>(null);
  const sents = useMemo(() => L.sentences(data.words || [], c.start, c.end), [data.words, c.start, c.end]);
  useEffect(() => {
    setIn(null);
    setOut(null);
    if (v.current) v.current.currentTime = c.start + 0.01;
    setNow(c.start);
  }, [ci]);
  const onTime = () => {
    const el = v.current;
    if (!el) return;
    setNow(el.currentTime);
    const lim = stopAt.current ?? c.end;
    if (el.currentTime >= lim) {
      el.pause();
      stopAt.current = null;
    }
  };
  const go = (x: number) => {
    if (v.current) v.current.currentTime = Math.max(c.start, Math.min(c.end - 0.05, x));
  };
  const playRange = (a: number, b: number) => {
    go(a);
    stopAt.current = b;
    v.current?.play();
  };
  const a = inP ?? c.start, b = outP ?? c.end;
  const ok = b - a >= 0.2;
  const insert = (at: number, where: string) => {
    if (!ok) return say('Chọn điểm ra sau điểm vào');
    const n = L.insertSeg(plan, dur0, at, L.r2(a), L.r2(b));
    commit(n);
    const segs = L.segsOf(n, dur0);
    const idx = segs.findIndex((x: number[]) => Math.abs(x[0] - a) < 0.02 && Math.abs(x[1] - b) < 0.02);
    if (idx >= 0) setSel({kind: 'seg', i: idx});
    say(`Đã chèn ${(b - a).toFixed(1)}s ${where}`);
  };
  const replaceAll = () => {
    if (!ok) return;
    if (!confirm('Dùng ĐÚNG đoạn này làm video (bỏ các đoạn khác)? Các khối nằm ngoài độ dài mới sẽ bị bỏ.')) return;
    const len = b - a;
    const p = L.clone(plan);
    p.segments = [[L.r2(a), L.r2(b)]];
    p.elements = (p.elements || []).filter((e: any) => e.start < len - 0.2).map((e: any) => ({...e, end: Math.min(e.end, L.r2(len))}));
    if (Array.isArray(p.captions)) p.captions = true;
    delete p.cuts;
    commit(p);
    say('Video giờ chỉ còn đoạn đã chọn — chọn tiếp đoạn khác rồi bấm "Thêm vào cuối"');
  };
  useEffect(() => {
    const h = (e: KeyboardEvent) => {
      if (/^(INPUT|TEXTAREA|SELECT)$/.test((e.target as HTMLElement).tagName)) return;
      if (e.key === 'i' || e.key === 'I') setIn(L.r2(v.current?.currentTime ?? now));
      if (e.key === 'o' || e.key === 'O') setOut(L.r2(v.current?.currentTime ?? now));
    };
    window.addEventListener('keydown', h);
    return () => window.removeEventListener('keydown', h);
  });
  const rel = (x: number) => fmt(Math.max(0, x - c.start));
  return (
    <>
      <h4>{clips.length > 1 ? `${clips.length} file quay — chọn đoạn ưng ở mỗi file` : 'Video gốc'}</h4>
      {clips.length > 1 && (
        <div className="takes">
          {clips.map((x: any, i: number) => (
            <button key={i} className={i === ci ? 'on' : ''} onClick={() => setCi(i)} title={x.file}>
              <b>{i + 1}</b> {String(x.file).replace(/^.*\//, '')} <i>{(x.end - x.start).toFixed(0)}s</i>
            </button>
          ))}
        </div>
      )}
      <div className="srcv">
        <video
          ref={v}
          src={fileUrl(data.info.video) + `#t=${c.start}`}
          onTimeUpdate={onTime}
          onPlay={() => setPlaying(true)}
          onPause={() => setPlaying(false)}
          onLoadedMetadata={() => go(c.start)}
          preload="metadata"
        />
      </div>
      <input type="range" min={c.start} max={c.end} step={0.05} value={now} onChange={(e) => go(+e.target.value)} />
      <div className="row srcbar">
        <button onClick={() => (playing ? v.current?.pause() : v.current?.play())}>
          <Ic n={playing ? 'Pause' : 'Play'} />
        </button>
        <span className="tm">{rel(now)}</span>
        <div className="grow" />
        <button onClick={() => setIn(L.r2(now))} title="Phím I">[ Vào</button>
        <button onClick={() => setOut(L.r2(now))} title="Phím O">Ra ]</button>
      </div>
      <div className={'range' + (ok ? '' : ' bad')}>
        Đoạn chọn: <b>{rel(a)}</b> → <b>{rel(b)}</b> ({(b - a).toFixed(1)}s)
        <button className="link" onClick={() => playRange(a, b)}>
          <Ic n="Play" s={14} /> Xem đoạn
        </button>
      </div>
      <div className="col">
        <button className="pri" onClick={() => insert(total, 'vào cuối video')} disabled={!ok}>
          <Ic n="ListEnd" /> Thêm vào cuối video
        </button>
        <button onClick={() => insert(t, 'tại vạch đỏ')} disabled={!ok}>
          <Ic n="ArrowDownToLine" /> Chèn tại vạch đỏ ({fmt(t)})
        </button>
        <button onClick={replaceAll} disabled={!ok}>
          <Ic n="Replace" /> Chỉ dùng đoạn này (bắt đầu lại)
        </button>
        {clips.length > 1 && data.info.mode !== 'voice' && (
          <button
            title="Tách tiếng làm giọng đọc; các file khác lấy hình"
            onClick={async () => {
              const part = inP != null || outP != null;
              if (!confirm(`Lấy TIẾNG ${part ? `đoạn ${rel(a)}–${rel(b)} của` : 'cả'} "${c.file}" làm giọng đọc (voice)?\n\nFile này sẽ không dùng làm hình nữa; các file còn lại làm hình. Tool chuẩn bị lại theo chế độ voice (kịch bản cũ giữ tên _cu-plan.json).`)) return;
              try {
                await api(`/api/video/${ENC}/voice-from`, {file: c.file, ...(part ? {start: L.r2(a - c.start), end: L.r2(b - c.start)} : {})});
                alert('Đã tách voice. Tool đang chuẩn bị lại — quay về giao diện chính để theo dõi, xong rồi nhờ Claude dựng hoặc mở lại trình chỉnh sửa.');
                location.href = '/';
              } catch (e: any) {
                say(e.message);
              }
            }}
          >
            <Ic n="Mic" /> Lấy tiếng {inP != null || outP != null ? 'đoạn chọn' : 'file này'} làm voice
          </button>
        )}
      </div>
      {sents.length > 0 && (
        <>
          <h4>Lời nói trong file — bấm để chọn câu (Shift+bấm: chọn tới câu đó)</h4>
          <div className="sents">
            {sents.map((x, i) => {
              const inSel = inP != null && outP != null && x.start >= a - 0.2 && x.end <= b + 0.3;
              return (
                <div
                  key={i}
                  className={'sent' + (inSel ? ' on' : '')}
                  onClick={(e) => {
                    if (e.shiftKey && inP != null) setOut(L.r2(x.end + 0.15));
                    else {
                      setIn(L.r2(Math.max(c.start, x.start - 0.1)));
                      setOut(L.r2(Math.min(c.end, x.end + 0.15)));
                    }
                    go(x.start - 0.1);
                  }}
                  onDoubleClick={() => playRange(x.start - 0.1, x.end + 0.15)}
                >
                  <i>{rel(x.start)}</i> {x.text}
                </div>
              );
            })}
          </div>
        </>
      )}
      <p className="hint">Mẹo: quay 2–3 lần thì chọn đoạn ưng nhất ở mỗi file, bấm "Thêm vào cuối video" theo thứ tự. Đoạn trên timeline đổi chỗ được ở cột Thuộc tính.</p>
    </>
  );
}

function LibTab({ctx}: any) {
  const {data, addEl, sel, plan, setEl, setP} = ctx;
  const selEl = sel?.kind === 'el' ? plan.elements[sel.i] : null;
  const canSet = selEl && 'src' in selEl;
  const [filter, setFilter] = useState('all');
  const list = data.assets.filter((a: any) => filter === 'all' || a.kind === filter);
  return (
    <>
      <UploadBtn ctx={ctx} accept="image/*,video/*,audio/*" />
      <div className="seg3">
        {[['all', 'Tất cả'], ['video', 'Video'], ['image', 'Ảnh'], ['audio', 'Âm thanh']].map(([k, l]) => (
          <button key={k} className={filter === k ? 'on' : ''} onClick={() => setFilter(k)}>
            {l}
          </button>
        ))}
      </div>
      {!list.length && <p className="hint">Chưa có file. Tải ảnh/video của bạn lên, hoặc tìm ở tab Stock.</p>}
      <div className="lib">
        {list.map((a: any) => (
          <div className="asset" key={a.path} title={a.path + ' — kéo thả lên timeline'} draggable onDragStart={(e) => e.dataTransfer.setData('text/x-asset', a.path)}>
            <Thumb a={a} />
            <div className="nm">{a.path.replace(/^assets\//, '')}</div>
            {(ctx.data.mineNotes || {})[a.path.replace(/^assets\/cua-ban\//, '')] && a.path.startsWith('assets/cua-ban/') && (
              <div className="anote">✍ {ctx.data.mineNotes[a.path.replace(/^assets\/cua-ban\//, '')]}</div>
            )}
            <div className="acts">
              {canSet && (selEl.type === 'audio' ? a.kind === 'audio' : a.kind !== 'audio') && (
                <button className="pri" onClick={() => setEl(sel.i, {src: a.path})}>
                  Dùng cho khối đang chọn
                </button>
              )}
              {a.kind !== 'audio' ? (
                <>
                  <button onClick={() => (a.kind === 'audio' ? addEl('broll', {src: a.path}) : openCrop({add: 'broll', src: a.path}))} title="Thêm làm cảnh trám — chọn vùng hiện &amp; hiệu ứng">+ Trám</button>
                  <button onClick={() => addEl('pip', {src: a.path})}>+ Khung nổi</button>
                </>
              ) : (
                <>
                  <button onClick={() => addEl('audio', {src: a.path})}>+ Âm thanh</button>
                  <button onClick={() => addMusic(ctx, a.path)}>+ Nhạc nền</button>
                </>
              )}
            </div>
          </div>
        ))}
      </div>
    </>
  );
}

function StockTab({ctx}: any) {
  const {addEl, sel, plan, setEl, say, reloadAssets} = ctx;
  const [q, setQ] = useState('');
  const [video, setVideo] = useState(true);
  const [busy, setBusy] = useState('');
  const [hits, setHits] = useState<any[]>([]);
  const [info, setInfo] = useState<{q: string; video: boolean; page: number; total: number} | null>(null);
  const [orient, setOrient] = useState<'all' | 'v' | 'h'>('all');
  const [srcK, setSrcK] = useState<'pixabay' | 'openverse'>(() => (localStorage.getItem('stockSrc') as any) || 'pixabay');
  const ov = srcK === 'openverse';
  const load = async (page: number) => {
    const qq = page === 1 ? q.trim() : info?.q || '';
    const vv = page === 1 ? video && !ov : !!info?.video;
    if (!qq) return;
    setBusy(page === 1 ? (ov ? 'Đang tìm trên Openverse…' : 'Đang tìm trên Pixabay…') : 'Đang tải thêm…');
    try {
      const r = await api(`/api/video/${ENC}/stock-browse`, {q: qq, video: vv, page, per: 24, src: srcK});
      setHits((h) => (page === 1 ? r.hits : [...h, ...r.hits.filter((x: any) => !h.some((y) => y.id === x.id))]));
      setInfo({q: qq, video: vv, page, total: r.total});
      if (page === 1 && !r.hits.length) say('Không thấy kết quả — thử từ khoá tiếng Anh khác');
    } catch (e: any) {
      say(e.message.slice(0, 160));
    }
    setBusy('');
  };
  const take = async (h: any, how: string) => {
    setBusy('Đang tải về…');
    try {
      const r = await api(`/api/video/${ENC}/stock-take`, {url: h.url, ext: h.ext, id: h.id, q: info?.q, src: h.src});
      await reloadAssets();
      const selEl = sel?.kind === 'el' ? plan.elements[sel.i] : null;
      if (how === 'set' && selEl && 'src' in selEl) {
        setEl(sel.i, {src: r.path, cropX: undefined, cropY: undefined, cropS: undefined});
        if (['broll', 'card3d'].includes(selEl.type)) openCrop({i: sel.i, src: r.path, w: h.w, h: h.h});
      } else if (how === 'pip') { const ni = addEl('pip', {src: r.path}); openCrop({i: ni, type: 'pip', src: r.path, w: h.w, h: h.h}); }
      else openCrop({add: 'broll', src: r.path, w: h.w, h: h.h});
      say('Đã tải ' + r.path);
    } catch (e: any) {
      say(e.message.slice(0, 160));
    }
    setBusy('');
  };
  const selEl = sel?.kind === 'el' ? plan.elements[sel.i] : null;
  const shown = hits.filter((h) => orient === 'all' || (orient === 'v' ? h.h >= h.w : h.w > h.h));
  const more = info && hits.length < info.total;
  return (
    <>
      <h4>Tìm ảnh/video miễn phí</h4>
      <div className="seg3" style={{marginBottom: 6}}>
        <button className={!ov ? 'on' : ''} onClick={() => { setSrcK('pixabay'); localStorage.setItem('stockSrc', 'pixabay'); setHits([]); setInfo(null); }} title="Ảnh & video miễn phí, dùng thương mại không cần ghi nguồn">Pixabay</button>
        <button className={ov ? 'on' : ''} onClick={() => { setSrcK('openverse'); localStorage.setItem('stockSrc', 'openverse'); setHits([]); setInfo(null); }} title="Hơn 800 triệu ảnh Creative Commons — có ảnh địa danh thật; tool tự ghi nguồn">Openverse</button>
      </div>
      {ov && <p className="hint" style={{margin: '0 0 6px'}}>Ảnh Creative Commons (Wikimedia, Flickr…) — có cả <b>địa danh thật</b> (Hồ Gươm, cầu Rồng, Landmark 81…). Chỉ ảnh, phải ghi nguồn: tool tự chèn dòng chữ nhỏ ở góc ảnh.</p>}
      <div className="row">
        <input value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && load(1)} placeholder="Từ khoá TIẾNG ANH, vd: city skyline" />
        <button className="pri" onClick={() => load(1)} disabled={!!busy}>
          <Ic n="Search" />
        </button>
      </div>
      {!ov && (
        <div className="seg3">
          <button className={video ? 'on' : ''} onClick={() => setVideo(true)}>Video</button>
          <button className={!video ? 'on' : ''} onClick={() => setVideo(false)}>Ảnh</button>
        </div>
      )}
      {hits.length > 0 && (
        <div className="seg3" style={{marginTop: 6}}>
          <button className={orient === 'all' ? 'on' : ''} onClick={() => setOrient('all')}>Tất cả</button>
          <button className={orient === 'v' ? 'on' : ''} onClick={() => setOrient('v')}>Dọc</button>
          <button className={orient === 'h' ? 'on' : ''} onClick={() => setOrient('h')}>Ngang</button>
        </div>
      )}
      {info && <p className="hint" style={{margin: '6px 0'}}>“{info.q}”: {info.total.toLocaleString('vi-VN')} kết quả · đang xem {hits.length}</p>}
      <div className="sgrid">
        {shown.map((h) => (
          <div className="sitem" key={h.id} title={h.credit ? `${h.tags}\n${h.credit}` : h.tags}>
            <div className="sthumb" style={{backgroundImage: `url(${h.thumb})`, aspectRatio: `${h.w} / ${h.h}`}}
              onMouseEnter={(e) => { if (h.preview) { const v = document.createElement('video'); v.src = h.preview; v.muted = true; v.loop = true; v.autoplay = true; v.playsInline = true; v.className = 'sprev'; e.currentTarget.appendChild(v); } }}
              onMouseLeave={(e) => e.currentTarget.querySelectorAll('video').forEach((v) => v.remove())}>
              <span className="sbadge">{h.w}×{h.h}{h.dur ? ` · ${h.dur}s` : ''}</span>
            </div>
            <div className="sacts">
              {selEl && 'src' in selEl && selEl.type !== 'audio' && <button className="pri" onClick={() => take(h, 'set')} title="Thay file cho khối đang chọn">Thay</button>}
              <button onClick={() => take(h, 'broll')} title="Thêm làm cảnh trám (chọn vùng hiện & hiệu ứng)">+ Trám</button>
              <button onClick={() => take(h, 'pip')}>+ Khung</button>
            </div>
          </div>
        ))}
      </div>
      {busy && <p className="hint">⏳ {busy}</p>}
      {more && !busy && <button className="ccbig" onClick={() => load((info?.page || 1) + 1)}><Ic n="ChevronsDown" /> Xem thêm</button>}
      <p className="hint">File tải về nằm trong assets/stock/, dùng miễn phí cả cho mục đích thương mại. Rê chuột lên video để xem thử.</p>
    </>
  );
}

function ColorTab({ctx}: any) {
  const {plan, setP} = ctx;
  const c = plan.color || {};
  const set = (k: string, v: any) => setP({color: {...c, [k]: v}}, 'color-' + k);
  const rows: [string, string, number, number, number][] = [
    ['brightness', 'Độ sáng', 50, 150, 100], ['contrast', 'Tương phản', 50, 150, 100], ['saturation', 'Độ bão hoà màu', 0, 200, 100],
    ['warmth', 'Ấm ↔ lạnh', -100, 100, 0], ['hue', 'Tông màu (xoay)', -30, 30, 0], ['sepia', 'Ngả cổ điển', 0, 100, 0],
    ['fade', 'Nâng vùng tối (kiểu phim)', 0, 100, 0], ['vignette', 'Tối 4 góc', 0, 100, 0],
  ];
  return (
    <>
      <h4>Chỉnh màu (mẫu có sẵn ở tab Bộ lọc)</h4>
      {rows.map(([k, l, mn, mx, def]) => (
        <Fld key={k} label={l}>
          <Slide value={c[k] ?? def} min={mn} max={mx} onChange={(v: number) => set(k, v)} show={(v: number) => (k === 'warmth' ? (v > 0 ? 'ấm ' + v : v < 0 ? 'lạnh ' + -v : '0') : k === 'hue' ? v + '°' : v + (['vignette', 'sepia', 'fade'].includes(k) ? '' : '%'))} />
        </Fld>
      ))}
      <Fld label="Phủ màu" row>
        <input type="color" value={c.tint || '#FFB347'} onChange={(e) => set('tint', e.target.value.toUpperCase())} />
        <Slide value={c.tintAmount ?? 0} min={0} max={100} onChange={(v: number) => set('tintAmount', v)} />
      </Fld>
      <label className="chk">
        <input type="checkbox" checked={!!c.all} onChange={(e) => set('all', e.target.checked)} /> Áp dụng cả cho ảnh/video trám
      </label>
      <button onClick={() => setP({color: undefined})}>
        <Ic n="RotateCcw" /> Về màu gốc
      </button>
      <p className="hint">Màu áp cho video chính (và cảnh trám nếu tích ô trên). Xem trước ngay bên giữa, bản xuất giống hệt.</p>
    </>
  );
}

/* ===== làm đẹp người: mịn da, sáng da, son, má hồng, độ nét ===== */
function BeautySection({ctx}: any) {
  const {plan, setP, t, data} = ctx;
  const b = plan.beauty || {};
  const set = (k: string, v: any) => setP({beauty: {...b, [k]: v}}, 'beauty-' + k);
  const [img, setImg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const on = ['smooth', 'bright', 'lip', 'blush', 'sharpen'].some((k) => (b[k] || 0) > 0);
  const cpu = (b.lip || 0) > 0 || (b.blush || 0) > 0; // son / má: xử lý CPU lúc xuất (beauty.py)
  const preview = async () => {
    setBusy(true);
    const src = L.outToSrc ? L.outToSrc(plan, t, data.info.durationSec) : t;
    const url = `/api/video/${ENC}/beauty-preview?t=${src.toFixed(2)}&cfg=${encodeURIComponent(JSON.stringify(b))}&v=${Date.now()}`;
    const im = new Image();
    im.onload = () => {
      setImg(url);
      setBusy(false);
    };
    im.onerror = () => {
      setBusy(false);
      ctx.say('Không xem thử được (máy đang cài OpenCV lần đầu? thử lại sau ít phút)');
    };
    im.src = url;
  };
  const rows: [string, string][] = [['smooth', 'Làm mịn da'], ['bright', 'Sáng da'], ['lip', 'Son môi'], ['blush', 'Má hồng'], ['sharpen', 'Độ nét (cả khung)']];
  return (
    <>
      <h4>Làm đẹp người</h4>
      <div className="presets">
        {([['Tắt', {}], ['Tự nhiên', {smooth: 35, bright: 20, sharpen: 15}], ['Mịn sáng', {smooth: 60, bright: 40, sharpen: 10}], ['Trang điểm nhẹ', {smooth: 50, bright: 30, lip: 45, blush: 30}], ['Nam gọn gàng', {smooth: 30, bright: 15, sharpen: 25}]] as [string, any][]).map(([n, v]) => (
          <button key={n} onClick={() => setP({beauty: Object.keys(v).length ? {...b, ...v, ...(n === 'Tắt' ? {} : {})} : undefined})}>
            {n}
          </button>
        ))}
      </div>
      {rows.map(([k, l]) => (
        <Fld key={k} label={l}>
          <Slide value={b[k] ?? 0} min={0} max={100} onChange={(v: number) => set(k, v)} />
        </Fld>
      ))}
      <Fld label="Màu son / màu má" row>
        <input type="color" value={b.lipColor || '#C2185B'} onChange={(e) => set('lipColor', e.target.value.toUpperCase())} title="Màu son" />
        <input type="color" value={b.blushColor || '#FF6F91'} onChange={(e) => set('blushColor', e.target.value.toUpperCase())} title="Màu má hồng" />
      </Fld>
      {cpu && (
        <button onClick={preview} disabled={busy}>
          <Ic n="ScanFace" /> {busy ? 'Đang xử lý khung…' : 'Xem thử son / má tại vị trí đang xem'}
        </button>
      )}
      {cpu && img && (
        <div className="bprev">
          <img src={img} onClick={() => window.open(img, '_blank')} title="Bấm để xem to" />
          <small>Trái: gốc · Phải: đã làm đẹp (hàng dưới phóng to khuôn mặt)</small>
        </div>
      )}
      <p className="hint">
        {cpu
          ? 'Có son môi / má hồng: khung xem vẫn hiện video gốc (bấm Xem thử để xem 1 khung); khi Xuất video tool làm đẹp các đoạn được dùng (lần đầu mất vài phút, lần sau dùng lại).'
          : on
            ? 'Mịn da · sáng da · độ nét hiện TRỰC TIẾP trên khung xem (chạy bằng card đồ hoạ) — xuất ra giống hệt, không phải chờ xử lý thêm.'
            : 'Mịn da · sáng da · độ nét xem trực tiếp trên khung xem. Son môi / má hồng: xem thử từng khung, làm khi xuất.'}
      </p>
    </>
  );
}

/* ===== hiệu ứng âm thanh: thư viện + tự gán ===== */
const SFX_CATS: Record<string, string> = {'chuyen-canh': 'Chuyển cảnh', 'nhan-manh': 'Nhấn mạnh', 'hien-chu': 'Hiện chữ / giao diện', vui: 'Vui nhộn', 'thong-bao': 'Thông báo / tiền', 'hieu-ung': 'Hiệu ứng khác', 'cua-ban': 'Của bạn'};
const sfxUrl = (n: string) => (/^cua-ban\//.test(n) ? `/sfx/${n.split('/').map(encodeURIComponent).join('/')}` : /[./]/.test(n) ? fileUrl(n) : `/sfx/${n}.wav`);
let _sfxAudio: HTMLAudioElement | null = null;
const playSfx = (n: string, vol = 0.8) => {
  if (!n) return;
  try {
    _sfxAudio?.pause();
    _sfxAudio = new Audio(sfxUrl(n));
    _sfxAudio.volume = vol;
    _sfxAudio.play();
  } catch {}
};
function SfxSel({ctx, value, onChange}: any) {
  const lib: any[] = ctx.data.sfxLib || (ctx.data.sfx || []).map((n: string) => ({name: n, cat: 'hieu-ung', desc: n}));
  const own = ctx.data.assets.filter((a: any) => a.kind === 'audio');
  const known = !value || lib.some((x) => x.name === value) || own.some((a: any) => a.path === value);
  return (
    <div className="row">
      <select value={value || ''} onChange={(e) => onChange(e.target.value)} style={{flex: 1}}>
        <option value="">Không</option>
        {!known && <option value={value}>{value}</option>}
        {Object.keys(SFX_CATS).map((c) => {
          const xs = lib.filter((x) => x.cat === c);
          return xs.length ? (
            <optgroup key={c} label={SFX_CATS[c]}>
              {xs.map((x) => (
                <option key={x.name} value={x.name} title={x.use || ''}>
                  {x.desc || x.name}
                </option>
              ))}
            </optgroup>
          ) : null;
        })}
        {own.length > 0 && (
          <optgroup label="File trong dự án">
            {own.map((a: any) => (
              <option key={a.path} value={a.path}>
                {a.path.replace(/^assets\//, '')}
              </option>
            ))}
          </optgroup>
        )}
      </select>
      <button title="Nghe thử" disabled={!value} onClick={() => playSfx(value)}>
        <Ic n="Play" />
      </button>
    </div>
  );
}
function SfxSection({ctx, big}: any) {
  const {plan, data, commit, say, reloadAssets} = ctx;
  const [dens, setDens] = useState('it');
  const [over, setOver] = useState(false);
  const [busy, setBusy] = useState(false);
  const [show, setShow] = useState(!!big);
  const lib: any[] = data.sfxLib || [];
  const run = async () => {
    setBusy(true);
    try {
      const r = await api(`/api/video/${ENC}/sfx-auto`, {plan, density: dens, overwrite: over, joins: plan.joinSfx !== false});
      const before = (plan.elements || []).filter((e: any) => e && e.sfx).length;
      const after = (r.plan.elements || []).filter((e: any) => e && e.sfx).length;
      commit(r.plan);
      say(`Đã gán âm thanh: ${after} khối có âm thanh (trước ${before})`);
    } catch (e: any) {
      say(e.message);
    }
    setBusy(false);
  };
  const thin = async () => {
    setBusy(true);
    try {
      const r = await api(`/api/video/${ENC}/sfx-thin`, {plan, density: dens});
      commit(r.plan);
      say(r.after < r.before ? `Đã bớt âm thanh hiệu ứng: ${r.before} → ${r.after} tiếng (giữ tiếng chính, giãn cách đều)` : `Âm thanh đã vừa phải (${r.before} tiếng) — không cần bớt`);
    } catch (e: any) {
      say(e.message);
    }
    setBusy(false);
  };
  const upload = async (files: FileList | null) => {
    for (const f of Array.from(files || [])) {
      await fetch(`/api/sfx-upload?name=${encodeURIComponent(f.name)}`, {method: 'POST', body: f});
    }
    const d = await api(`/api/video/${ENC}/editor`);
    ctx.setData && ctx.setData((o: any) => ({...o, sfxLib: d.sfxLib, sfx: d.sfx}));
    say('Đã thêm vào thư viện âm thanh (mục "Của bạn")');
  };
  return (
    <>
      <h4>Hiệu ứng âm thanh</h4>
      <div className="row">
        <Sel value={dens} onChange={setDens} opts={[['it', 'Ít (chỉ chỗ chính)'], ['vua', 'Vừa'], ['nhieu', 'Nhiều']]} />
        <button className="pri" disabled={busy} onClick={run}>
          <Ic n="Wand2" /> {busy ? 'Đang chọn…' : 'Tự gán âm thanh'}
        </button>
      </div>
      <button disabled={busy} onClick={thin} title="Bỏ bớt tiếng dày quá theo mức đã chọn: giữ tiếng ở khoảnh khắc chính (hook, giá, kêu gọi), các tiếng còn lại giãn đều; chuông chỉ ở lần kêu gọi cuối">
        <Ic n="VolumeX" /> Bớt âm thanh dày quá
      </button>
      <label className="chk">
        <input type="checkbox" checked={over} onChange={(e) => setOver(e.target.checked)} /> Làm lại từ đầu (bỏ âm thanh đã gán)
      </label>
      <label className="chk">
        <input type="checkbox" checked={!!plan.joinSfx} onChange={(e) => commit((p: any) => ({...p, joinSfx: e.target.checked || undefined}))} /> Âm "vụt" ở điểm chuyển cảnh
      </label>
      <button onClick={() => { const i = ctx.addEl('sfx', {}, ctx.t); ctx.setSel({kind: 'sfx', i}); }}>
        <Ic n="Plus" /> Thêm tiếng tại vạch đỏ
      </button>
      <p className="hint">Mọi tiếng hiệu ứng hiện trên track <b>SFX</b> của timeline: kéo nốt ♪ để dời, bấm để đổi tiếng / âm lượng / xoá.</p>
      <p className="hint">Tool chọn theo từng khối: chữ bật → pop, chữ gõ → tiếng phím, giá tiền → ka-ching, kêu gọi → chuông, ảnh trám lia → vụt mạnh, zoom giật → đập… Sửa từng khối ở cột Thuộc tính.</p>
      <button className="link" onClick={() => setShow(!show)}>
        <Ic n={show ? 'ChevronUp' : 'ChevronDown'} /> Thư viện âm thanh ({lib.length})
      </button>
      {show && (
        <div className="sfxlib">
          {Object.keys(SFX_CATS).map((c) => {
            const xs = lib.filter((x) => x.cat === c);
            return xs.length ? (
              <div key={c}>
                <b>{SFX_CATS[c]}</b>
                {xs.map((x) => (
                  <div className="sfxi" key={x.name} title={x.use || ''}>
                    <button onClick={() => playSfx(x.name)}>
                      <Ic n="Play" />
                    </button>
                    <button title="Thêm tiếng này tại vạch đỏ" onClick={() => { const i = ctx.addEl('sfx', {sfx: x.name}, ctx.t); ctx.setSel({kind: 'sfx', i}); }}>
                      <Ic n="Plus" />
                    </button>
                    <span>{x.desc}</span>
                    <small>{x.use}</small>
                  </div>
                ))}
              </div>
            ) : null;
          })}
          <label className="upl">
            <Ic n="Upload" /> Thêm âm thanh của bạn (mp3, wav…)
            <input type="file" accept="audio/*" multiple hidden onChange={(e) => upload(e.target.files)} />
          </label>
        </div>
      )}
    </>
  );
}

/* ---- tìm nhạc trên Openverse (giấy phép mở, dùng được thương mại; không cần API key) ---- */
function MusicSearch({ctx}: any) {
  const {say, reloadAssets} = ctx;
  const [q, setQ] = useState('');
  const [list, setList] = useState<any[] | null>(null);
  const [busy, setBusy] = useState('');
  const [page, setPage] = useState(1);
  const [playing, setPlaying] = useState<string | null>(null);
  const au = useRef<HTMLAudioElement | null>(null);
  const SUG = ['vui tươi', 'nhẹ nhàng', 'cinematic', 'piano', 'lofi', 'corporate', 'sôi động', 'acoustic'];
  const EN: Record<string, string> = {'vui tươi': 'happy upbeat', 'nhẹ nhàng': 'calm soft', 'sôi động': 'energetic', 'buồn': 'sad', 'hồi hộp': 'suspense', 'truyền cảm hứng': 'inspiring'};
  const go = async (qq = q, pg = 1) => {
    const term = (qq || '').trim();
    if (!term) return;
    setBusy('tim');
    try {
      const r = await api(`/api/music-search?q=${encodeURIComponent(EN[term.toLowerCase()] || term)}&page=${pg}`);
      setList(r);
      setPage(pg);
      if (!r.length) say('Không thấy bài nào — thử từ khoá tiếng Anh (vd: happy, calm, epic, piano)');
    } catch (e: any) {
      say(e.message);
    }
    setBusy('');
  };
  const play = (x: any) => {
    if (au.current) au.current.pause();
    if (playing === x.url) return setPlaying(null);
    au.current = new Audio(x.url);
    au.current.volume = 0.6;
    au.current.play().catch(() => say('Không phát thử được bài này'));
    au.current.onended = () => setPlaying(null);
    setPlaying(x.url);
  };
  useEffect(() => () => au.current?.pause(), []);
  const add = async (x: any) => {
    setBusy(x.url);
    try {
      const r = await api(`/api/video/${ENC}/music-get`, {url: x.url, title: x.title, credit: x.credit});
      await reloadAssets();
      addMusic(ctx, r.path);
      if (r.credit) say('Đã thêm nhạc — bài này cần GHI NGUỒN, dòng ghi nguồn đã lưu ở assets/nhac/_nguon.txt (dán vào mô tả video)');
    } catch (e: any) {
      say(e.message);
    }
    setBusy('');
  };
  return (
    <div className="card">
      <div className="ctitle"><Ic n="Search" s={14} /> Tìm nhạc (miễn phí, dùng được thương mại)</div>
      <div className="row">
        <input value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && go()} placeholder="vd: happy, calm, epic, piano…" style={{flex: 1}} />
        <button className="pri" disabled={busy === 'tim'} onClick={() => go()}>{busy === 'tim' ? '…' : 'Tìm'}</button>
      </div>
      <div className="row" style={{flexWrap: 'wrap', gap: 4, marginTop: 6}}>
        {SUG.map((x) => <button key={x} className="ghost" style={{fontSize: 11, padding: '2px 8px'}} onClick={() => { setQ(x); go(x); }}>{x}</button>)}
      </div>
      {list && (
        <div className="mlist">
          {list.map((x) => (
            <div key={x.id || x.url} className={'mres' + (playing === x.url ? ' on' : '')}>
              <button className="mplay" title="Nghe thử" onClick={() => play(x)}><Ic n={playing === x.url ? 'Pause' : 'Play'} s={14} /></button>
              <div className="minfo">
                <b title={x.title}>{x.title}</b>
                <small title={x.creator}>{x.creator}{x.sec ? ` · ${Math.floor(x.sec / 60)}:${String(x.sec % 60).padStart(2, '0')}` : ''}</small>
                <span className={'mlic' + (x.credit ? ' need' : '')}>{x.credit ? 'Cần ghi nguồn' : 'Không cần ghi nguồn'}</span>
              </div>
              <button className="madd" title="Thêm lên timeline" disabled={!!busy} onClick={() => add(x)}><Ic n={busy === x.url ? 'Loader' : 'Plus'} s={14} /> Thêm</button>
            </div>
          ))}
        </div>
      )}
      {list && list.length >= 20 && (
        <div className="row" style={{justifyContent: 'space-between', marginTop: 6}}>
          <button disabled={page <= 1 || !!busy} onClick={() => go(q, page - 1)}>‹ Trước</button>
          <small className="muted">Trang {page}</small>
          <button disabled={page >= 12 || !!busy} onClick={() => go(q, page + 1)}>Sau ›</button>
        </div>
      )}
      <p className="hint">Nguồn: Openverse (Jamendo, Freesound… giấy phép CC0 / CC BY). Muốn nhạc chất lượng hơn: tải ở Mixkit hoặc Pixabay Music rồi kéo thả file vào đây.</p>
    </div>
  );
}

/* ---- video dựng theo VOICE: tiếng voice + nhạc + tiếng gốc được ghép sẵn vào video — chỉnh lại / tách nhạc ra khối riêng ---- */
function VoiceMixBox({ctx}: any) {
  const {data, plan, commit, save, say} = ctx;
  const vm = data.voiceMix;
  const canh = vm?.canh || {};
  const [orig, setOrig] = useState(Math.round((canh.origVolume ?? 0) * 100));
  const [mus, setMus] = useState(Math.round((canh.musicVolume ?? 0.12) * 100));
  const [busy, setBusy] = useState(false);
  if (!vm || !canh.scenes) return null;
  const apply = async (nc: any, msg: string) => {
    setBusy(true);
    try {
      await save(true);
      await api(`/api/video/${ENC}/save`, {file: 'canh.json', content: JSON.stringify(nc, null, 1)});
      await api(`/api/video/${ENC}/run`, {action: 'assemble'});
      say('Đang ghép lại tiếng theo voice…');
      const poll = async (): Promise<void> => {
        const j = await api('/api/job');
        if (j.running) return new Promise((ok) => setTimeout(() => ok(poll()), 1500));
      };
      await poll();
      say(msg);
      setTimeout(() => location.reload(), 600);
    } catch (e: any) {
      say(e.message);
      setBusy(false);
    }
  };
  const split = async () => {
    const v = Math.max(0.02, mus / 100);
    commit((p: any) => ({...p, elements: [...p.elements, {type: 'audio', src: vm.music, start: 0, end: L.r2(data.info.durationSec), volume: L.r2(v), bgm: true, loop: true, fadeOut: 1.5}]}));
    await new Promise((ok) => setTimeout(ok, 50));
    apply({...canh, musicVolume: 0}, 'Đã tách nhạc ra khối riêng trên hàng Âm thanh — giờ kéo / cắt / chỉnh âm lượng, tốc độ như nhạc thường');
  };
  return (
    <div className="card">
      <div className="ctitle"><Ic n="AudioLines" s={14} /> Tiếng khi ghép theo voice</div>
      <p className="hint">Video này dựng theo voice: tiếng voice{vm.music ? ', nhạc' : ''} và tiếng gốc của footage được ghép sẵn vào video. Chỉnh rồi bấm Áp dụng (máy ghép lại tiếng, vài giây – 1 phút). Âm lượng voice: thanh "Tiếng gốc của video" ở trên.</p>
      <Fld label="Tiếng gốc của footage (cảnh quay)">
        <Slide value={orig} min={0} max={100} step={5} onChange={setOrig} show={(v: number) => (v ? v + '%' : 'tắt')} />
      </Fld>
      {vm.music && (canh.musicVolume ?? 0.12) > 0 && (
        <Fld label={`Nhạc nền (${vm.music})`}>
          <Slide value={mus} min={0} max={50} step={1} onChange={setMus} show={(v: number) => (v ? v + '%' : 'tắt')} />
        </Fld>
      )}
      <div className="row">
        <button className="pri" disabled={busy} onClick={() => apply({...canh, origVolume: orig / 100, musicVolume: vm.music && (canh.musicVolume ?? 0.12) > 0 ? mus / 100 : canh.musicVolume}, 'Đã ghép lại tiếng')}>{busy ? 'Đang ghép…' : 'Áp dụng'}</button>
        {vm.music && (canh.musicVolume ?? 0.12) > 0 && <button disabled={busy} onClick={split} title="Bỏ nhạc khỏi tiếng đã ghép, đưa thành khối nhạc trên timeline để cắt / căn / đổi tốc độ">Tách nhạc ra khối riêng</button>}
      </div>
    </div>
  );
}

/* thêm nhạc = 1 khối âm thanh dài đúng bằng bài nhạc, đặt từ đầu video (dài hơn video thì timeline tự kéo dài) */
function addMusic(ctx: any, src: string) {
  const i = ctx.addEl('audio', {src, volume: 0.2, bgm: true, fadeIn: 0.5, fadeOut: 2}, 0);
  ctx.setSel({kind: 'el', i});
  ctx.say('Đã thêm nhạc lên timeline — kéo / cắt khối nhạc ở hàng Âm thanh cho vừa video');
}

function AudioTab({ctx}: any) {
  const {plan, setP, data, cleanSrc, setCleanSrc, cleaning, setCleaning, say, setSel, commit, total} = ctx;
  const a = plan.audio || {};
  const audios = data.assets.filter((x: any) => x.kind === 'audio');
  const apply = async (next: any) => {
    const on = next.denoise || next.normalize || next.voice || next.vocals;
    setP({audio: on ? next : undefined});
    if (!on) {
      setCleanSrc(null);
      return;
    }
    setCleaning(true);
    try {
      const r = await api(`/api/video/${ENC}/audio-clean`, next);
      setCleanSrc(r.src);
      say('Đã xử lý âm thanh — bấm phát để nghe thử');
    } catch (e: any) {
      say('Lỗi xử lý âm thanh: ' + e.message);
    }
    setCleaning(false);
  };
  return (
    <>
      <VoiceMixBox ctx={ctx} />
      <h4>Âm lượng</h4>
      <Fld label={data.voiceMix ? 'Tiếng của video (voice + phần đã ghép)' : 'Tiếng gốc của video'}>
        <Slide value={Math.round((plan.videoVolume ?? 1) * 100)} min={0} max={200} step={5} onChange={(v: number) => setP({videoVolume: v === 100 ? undefined : v / 100}, 'vv')} show={(v: number) => v + '%'} />
      </Fld>
      <Fld label="Hiệu ứng (pop, tick…)">
        <Slide value={Math.round((plan.sfxVolume ?? 0.35) * 100)} min={0} max={100} step={5} onChange={(v: number) => setP({sfxVolume: v / 100}, 'sv')} show={(v: number) => v + '%'} />
      </Fld>
      <p className="hint">Tiếng hiệu ứng (pop, vụt…): tab <b>Hiệu ứng âm</b> bên cạnh.</p>
      <h4>Làm sạch tiếng gốc</h4>
      <Fld label="Lọc ồn">
        <Sel value={String(a.denoise || 0)} onChange={(v: string) => apply({...a, denoise: +v})} opts={[['0', 'Tắt'], ['1', 'Nhẹ'], ['2', 'Vừa'], ['3', 'Mạnh']]} />
      </Fld>
      <label className="chk">
        <input type="checkbox" checked={!!a.normalize} onChange={(e) => apply({...a, normalize: e.target.checked})} /> Cân bằng âm lượng chuẩn TikTok (−14 LUFS)
      </label>
      <label className="chk">
        <input type="checkbox" checked={!!a.vocals} onChange={(e) => apply({...a, vocals: e.target.checked || undefined})} /> Tách giọng nói khỏi nhạc nền / tiếng ồn (AI — lần đầu tải mô hình ~65MB, video dài mất vài phút)
      </label>
      <Fld label="Đổi giọng (giữ nguyên tốc độ nói)">
        <Sel value={a.voice || ''} onChange={(v: string) => apply({...a, voice: v || undefined})} opts={[['', 'Giọng gốc'], ['deep', 'Trầm'], ['high', 'Cao'], ['chipmunk', 'Chuột chip'], ['robot', 'Robot'], ['echo', 'Vang (hội trường)'], ['phone', 'Điện thoại'], ['radio', 'Loa phát thanh']]} />
      </Fld>
      <p className="hint">{cleaning ? '⏳ Đang xử lý âm thanh…' : cleanSrc ? '✅ Đang nghe bản đã xử lý.' : 'Lọc ồn giảm tiếng rè, tiếng quạt; cân bằng giúp tiếng to rõ đều.'}</p>
      <TtsBox ctx={ctx} />
      <h4>Nhạc nền</h4>
      <p className="hint">Nhạc thêm vào là 1 khối trên hàng <b>Âm thanh</b> của timeline, dài đúng bằng bài nhạc — dài hơn video thì timeline tự kéo dài theo (khung cuối đứng hình), bạn kéo / cắt khối nhạc cho vừa. Bấm khối để chỉnh âm lượng, tốc độ, to dần / nhỏ dần.</p>
      {audios.length > 0 && (
        <Fld label="Thêm nhạc từ file đã tải">
          <Sel value="" onChange={(v: string) => v && addMusic(ctx, v)} opts={[['', '— chọn file nhạc —'], ...audios.map((x: any) => [x.path, x.path.replace(/^assets\//, '')])]} />
        </Fld>
      )}
      <UploadBtn ctx={ctx} label="Tải nhạc lên & thêm vào timeline" accept="audio/*" onDone={(got: string[]) => got[0] && addMusic(ctx, got[0])} />
      <MusicSearch ctx={ctx} />
      <BeatBox ctx={ctx} />
      {plan.music?.src && <h4>Nhạc nền lặp cả video (kiểu cũ)</h4>}
      {plan.music?.src && <Fld label="File nhạc">
        <Sel
          value={plan.music?.src || ''}
          onChange={(v: string) => setP({music: v ? {...(plan.music || {volume: 0.15}), src: v} : undefined})}
          opts={[['', '— Không có —'], ...audios.map((x: any) => [x.path, x.path.replace(/^assets\//, '')])]}
        />
      </Fld>}
      {plan.music?.src && (
        <>
          <Fld label="Tốc độ nhạc">
            <Sel value={String(plan.music.rate ?? 1)} onChange={(v: string) => setP({music: {...plan.music, rate: +v === 1 ? undefined : +v}})} opts={L.ARATES} />
          </Fld>
          <Fld label="Âm lượng nhạc">
            <Slide value={Math.round((plan.music.volume ?? 0.15) * 100)} min={0} max={100} step={1} onChange={(v: number) => setP({music: {...plan.music, volume: v / 100}}, 'mv')} show={(v: number) => v + '%'} />
          </Fld>
          <Fld label="Bắt đầu từ giây (trong file nhạc)">
            <Num value={plan.music.from ?? 0} onChange={(v: number) => setP({music: {...plan.music, from: Math.max(0, v)}})} />
          </Fld>
          <button onClick={() => setSel({kind: 'music'})}>Chọn trên timeline</button>
        </>
      )}
      {plan.music?.src && <p className="hint">Kiểu cũ: nhạc tự lặp hết video, nhỏ dần ở đầu và cuối.</p>}
      {plan.music?.src && (
        <button onClick={() => {
          const m = plan.music;
          commit((p: any) => {
            const n = {...p, elements: [...p.elements, {type: 'audio', src: m.src, start: 0, end: L.r2(total), volume: m.volume ?? 0.15, from: m.from || undefined, rate: m.rate || undefined, bgm: true, loop: true, fadeIn: 0.5, fadeOut: 1.5}]};
            delete n.music;
            return n;
          });
          say('Đã chuyển nhạc nền thành khối trên hàng Âm thanh — kéo / cắt / chỉnh tốc độ tự do');
        }}>Chuyển thành khối nhạc để cắt / căn tự do</button>
      )}
    </>
  );
}

/* ---- giọng đọc AI: giọng clone qua API (⚙ Cài đặt) + 2 giọng offline ---- */
let TTS_VOICES: {id: string; name: string}[] | null = null;
const loadTtsVoices = async () => {
  if (TTS_VOICES) return TTS_VOICES;
  try { TTS_VOICES = (await api('/api/tts-voices')).voices; } catch { TTS_VOICES = [{id: 'nu1', name: 'Nữ rõ — offline'}, {id: 'nu2', name: 'Nữ nhẹ — offline'}]; }
  return TTS_VOICES!;
};
let TTS_LAST = '';
async function ttsInsert(ctx: any, text: string, voice = '', speed = 1, at?: number) {
  const {addEl, say, reloadAssets, t, total} = ctx;
  const v = voice || TTS_LAST || (await loadTtsVoices())[0]?.id || 'nu1';
  say(v.startsWith('api:') ? 'Đang tạo giọng đọc qua API…' : 'Đang tạo giọng đọc… (lần đầu tải giọng ~65MB)');
  try {
    const r = await api(`/api/video/${ENC}/tts`, {text, voice: v, speed});
    await reloadAssets();
    const s = at ?? t;
    const i = addEl('audio', {src: r.path, volume: 1, end: L.r2(s + r.dur)}, s);
    ctx.setSel({kind: 'el', i});
    say(`Đã chèn giọng đọc ${r.dur.toFixed(1)}s tại ${fmt(s)}` + (s + r.dur > total + 0.05 ? ` — dài hơn video: video tự kéo dài thêm ${(s + r.dur - total).toFixed(1)}s (đứng hình khung cuối)` : ''));
  } catch (e: any) {
    say(e.message);
  }
}
function TtsBox({ctx}: any) {
  const [txt, setTxt] = useState('');
  const [voices, setVoices] = useState<{id: string; name: string}[]>(TTS_VOICES || []);
  const [voice, setVoice] = useState(TTS_LAST);
  const [speed, setSpeed] = useState(10);
  const [busy, setBusy] = useState(false);
  useEffect(() => { loadTtsVoices().then((v) => { setVoices(v); if (!voice || !v.some((x) => x.id === voice)) setVoice(v[0]?.id || 'nu1'); }); }, []);
  const isApi = voice.startsWith('api:');
  const sel = selectedText(ctx);
  return (
    <div className="card">
      <div className="ctitle"><Ic n="AudioLines" s={14} /> Giọng đọc AI (chữ → giọng nói)</div>
      <textarea rows={3} value={txt} onChange={(e) => setTxt(e.target.value)} placeholder="Gõ / dán đoạn cần đọc, vd: Căn hộ 2 phòng ngủ, giá chỉ hai tỷ rưỡi…" />
      <div className="row2">
        <Fld label="Giọng"><Sel value={voice} onChange={(v: string) => { setVoice(v); TTS_LAST = v; }} opts={voices.map((v) => [v.id, v.name])} /></Fld>
        <Fld label="Tốc độ"><Slide value={speed} min={7} max={15} onChange={setSpeed} show={(x: number) => (x / 10).toFixed(1) + '×'} /></Fld>
      </div>
      <button className="pri" disabled={busy || !txt.trim()} onClick={async () => { setBusy(true); TTS_LAST = voice; await ttsInsert(ctx, txt, voice, speed / 10); setBusy(false); }}>
        <Ic n="Plus" /> {busy ? 'Đang tạo…' : 'Tạo & chèn tại vạch đỏ'}
      </button>
      {sel ? <button disabled={busy} onClick={async () => { setBusy(true); TTS_LAST = voice; await ttsInsert(ctx, sel.text, voice, speed / 10, sel.start); setBusy(false); }}><Ic n="Type" /> Đọc chữ đang chọn ("{sel.text.slice(0, 24)}{sel.text.length > 24 ? '…' : ''}")</button> : null}
      <p className="hint">{isApi ? 'Giọng clone của bạn qua API (tốn lượt theo trang giọng đọc). ' : 'Giọng offline: chạy ngay trên máy, không tốn phí. '}
        Muốn cả video dựng theo giọng đọc: trang dự án → 📝 Tạo voice từ kịch bản. Thêm / đổi giọng API ở ⚙ Cài đặt.</p>
    </div>
  );
}
const selectedText = (ctx: any) => {
  const e = ctx.selected?.length === 1 ? ctx.plan.elements[ctx.selected[0]] : null;
  return e && typeof e.text === 'string' && e.text.trim() ? {text: e.text.replace(/\n/g, ' ').trim(), start: e.start} : null;
};

/* ---- khớp nhịp nhạc + DỰNG THEO NHỊP (trailer, đoạn mở đầu, video không lời) ---- */
function BeatBox({ctx}: any) {
  const {plan, setP, commit, say, total, addEl, selected, t, data} = ctx;
  const [busy, setBusy] = useState('');
  const [tempo, setTempo] = useState<number | null>(null);
  const [kieus, setKieus] = useState<any[]>([]);
  useEffect(() => { api('/api/beat-styles').then(setKieus).catch(() => {}); }, []);
  const beats: number[] = plan.beats || [];
  const be: any = plan.beatEdit || {};
  const on = !!be.on;
  const hasMusic = !!plan.music?.src || (plan.elements || []).some((e: any) => e && e.type === 'audio' && e.src && e.end - e.start >= 4);
  const range = be.range || (be.from > 0.05 || (be.to != null && be.to < total - 0.3) ? (be.from > 0.05 ? 'custom' : 'intro') : 'all');
  const setBE = (o: any) => setP({beatEdit: {...be, ...o}});
  const ft = () => (range === 'all' ? [0, total] : range === 'intro' ? [0, Math.min(total, be.to ?? 10)] : [be.from ?? 0, be.to ?? Math.min(total, (be.from ?? 0) + 10)]);
  const detect = async () => {
    setBusy('detect');
    try {
      const r = await api(`/api/video/${ENC}/beats`, {plan: ctx.planRef.current, total});
      setTempo(r.tempo);
      setP({beats: r.beats.length ? r.beats : undefined});
      say(r.beats.length ? `Dò được ${r.beats.length} nhịp (${Math.round(r.tempo)} BPM) — vạch nhịp hiện trên thước timeline, kéo khối sẽ hít vào nhịp` : 'Không dò được nhịp');
    } catch (e: any) {
      say(e.message);
    }
    setBusy('');
  };
  const autoCut = async () => {
    const [a, b] = ft();
    setBusy('cut');
    say('Đang dò nhịp & chọn cảnh… (lần đầu có thể mất 10–30 giây)');
    try {
      const r = await api(`/api/video/${ENC}/beat-cut`, {plan: ctx.planRef.current, opts: {tu: a, den: b, mat_do: be.density || 'auto', nguon: be.source || 'tat-ca', hieu_ung: be.fx || 'vua', che_do: be.mode || 'tu-dong', kieu: be.pick || 'auto', cam_giac: be.feelPick && be.feelPick !== 'auto' ? be.feelPick : undefined}});
      commit({...r.plan, beatEdit: {...r.plan.beatEdit, range, pick: be.pick || 'auto', feelPick: be.feelPick}});
      say((r.report?.[0] || 'Đã dựng theo nhịp') + ' — hoàn tác được (Ctrl+Z)');
    } catch (e: any) {
      say(e.message);
    }
    setBusy('');
  };
  // nguồn mặc định cho Khung nhịp / Dải chéo: video tư liệu đầu tiên, không có thì video chính
  const firstVid = () => (data.assets || []).map((x: any) => x.path).find((p: string) => /\.(mp4|mov|m4v|webm)$/i.test(p) && !/\/(_xu-ly|nhac|giong-doc)\//.test(p)) || data.info.video;
  const addBeatEl = (type: string) => {
    const at = beats.find((b) => b >= t - 0.05) ?? t;
    const nb = beats.filter((b) => b >= at - 0.01);
    const len = type === 'beatFrames' ? (nb[7] != null ? nb[7] - at + 0.3 : 4) : (nb[3] != null ? nb[3] - at + 0.4 : 2.5);
    addEl(type, {src: firstVid(), start: L.r2(at), end: L.r2(Math.min(total, at + len)), ...(type === 'beatFrames' ? {collapse: true, exit: 'expand'} : {count: 3})}, at);
    say(type === 'beatFrames' ? 'Đã thêm Khung nhịp — các khung bật theo từng nhịp; đổi cảnh / số khung / bố cục ở bảng bên phải' : 'Đã thêm Dải chéo — các dải lộ cảnh mới theo nhịp');
  };
  const near = (x: number) => beats.reduce((b, y) => (Math.abs(y - x) < Math.abs(b - x) ? y : b), beats[0]);
  const snapEls = () => {
    const ids: number[] = selected.length ? selected : plan.elements.map((e: any, i: number) => (L.isLayerEl(e) && e.type !== 'dayBadge' ? i : -1)).filter((i: number) => i >= 0);
    commit((p: any) => ({...p, elements: p.elements.map((e: any, i: number) => {
      if (!ids.includes(i)) return e;
      const s = near(e.start), d = s - e.start;
      if (Math.abs(d) > 0.4) return e; // xa nhịp quá thì giữ nguyên (tránh lệch lời nói)
      const n = {...e, start: L.r2(s), end: L.r2(e.end + d)};
      if (e.items) n.items = e.items.map((it: any) => ({...it, at: L.r2(it.at + d)}));
      return n;
    })}));
    say(`Đã đưa ${selected.length ? 'các khối đang chọn' : 'mọi khối'} vào nhịp gần nhất (lệch ≤ 0,4s)`);
  };
  const [fa, fb] = ft();
  return (
    <div className="card">
      <div className="ctitle"><Ic n="Music2" s={14} /> Nhịp nhạc</div>
      {!hasMusic && <p className="hint">Thêm nhạc nền (ở trên) trước để dò nhịp và dựng theo nhịp.</p>}
      <button disabled={!!busy || !hasMusic} onClick={detect}><Ic n="Activity" /> {busy === 'detect' ? 'Đang dò nhịp…' : beats.length ? 'Dò lại nhịp' : 'Dò nhịp nhạc'}</button>
      {beats.length > 0 && <p className="hint">{beats.length} nhịp{tempo ? ` · ${Math.round(tempo)} BPM` : ''} — hiện trên thước timeline; kéo khối tự hít vào nhịp.</p>}
      <label className="chk" style={{marginTop: 8}}>
        <input type="checkbox" checked={on} disabled={!hasMusic} onChange={(e) => setBE({on: e.target.checked || undefined, ...(e.target.checked && !plan.beatEdit ? {from: 0, to: L.r2(Math.min(total, 10)), range: 'intro'} : {})})} />
        <b>Dựng theo nhịp nhạc</b> <span className="muted">(trailer, đoạn mở đầu, video không lời)</span>
      </label>
      {on && (
        <div className="col" style={{gap: 6, marginTop: 4}}>
          <Fld label="Đoạn dựng theo nhịp">
            <Sel value={range} onChange={(v: string) => setBE(v === 'all' ? {range: v, from: 0, to: L.r2(total)} : v === 'intro' ? {range: v, from: 0, to: L.r2(Math.min(total, be.to && be.to < total ? be.to : 10))} : {range: v, from: L.r2(be.from ?? 0), to: L.r2(be.to ?? Math.min(total, 10))})}
              opts={[['intro', 'Đoạn mở đầu'], ['all', 'Cả video'], ['custom', 'Tự chọn đoạn']]} />
          </Fld>
          {range === 'intro' && <Fld label="Dài (giây)"><Num value={L.r2(fb)} onChange={(v: number) => setBE({from: 0, to: L.r2(Math.max(1, Math.min(total, v)))})} /></Fld>}
          {range === 'custom' && (
            <div className="row" style={{gap: 6, alignItems: 'center', fontSize: 12}}>
              <span className="muted">Từ</span><Num value={L.r2(fa)} onChange={(v: number) => setBE({from: L.r2(Math.max(0, v))})} />
              <button className="sm ghost" title="Lấy vạch đỏ" onClick={() => setBE({from: L.r2(t)})}>⌖</button>
              <span className="muted">đến</span><Num value={L.r2(fb)} onChange={(v: number) => setBE({to: L.r2(Math.min(total, v))})} />
              <button className="sm ghost" title="Lấy vạch đỏ" onClick={() => setBE({to: L.r2(t)})}>⌖</button>
            </div>
          )}
          <Fld label="Kiểu dựng nhịp">
            <Sel value={be.pick || 'auto'} onChange={(v: string) => setBE({pick: v})} opts={[['auto', 'Theo phong cách dự án / tự chọn theo nhạc'], ...kieus.map((k: any) => [k.id, k.ten])]} />
          </Fld>
          {(() => { const k = kieus.find((x: any) => x.id === (be.pick && be.pick !== 'auto' ? be.pick : be.style)); return k ? <p className="hint" style={{marginTop: -4}}>{be.pick && be.pick !== 'auto' ? '' : 'Lần trước chọn: '}<b>{k.ten}</b> — {k.moTa}</p> : null; })()}
          <Fld label="Cảm giác bài nhạc">
            <Sel value={be.feelPick || 'auto'} onChange={(v: string) => setBE({feelPick: v})} opts={[['auto', be.feel ? `Tự nhận (lần trước: ${({em: 'êm', vua: 'vừa', manh: 'mạnh'} as any)[be.feel]})` : 'Tự nhận theo bài'], ['em', 'Êm — cắt theo câu nhạc, mờ chồng chậm'], ['vua', 'Vừa — cắt theo ô nhịp, chuyển đoạn mềm'], ['manh', 'Mạnh — cắt theo phách, nhấn cao trào']]} />
          </Fld>
          <Fld label="Nhịp cắt cảnh">
            <Sel value={be.density || 'auto'} onChange={(v: string) => setBE({density: v})} opts={[['auto', 'Tự động — nhạc mạnh cắt dày, nhẹ cắt thưa'], ['1', 'Mỗi nhịp 1 cảnh (dồn dập)'], ['2', 'Mỗi 2 nhịp'], ['4', 'Mỗi 4 nhịp (chậm rãi)']]} />
          </Fld>
          <Fld label="Lấy cảnh từ">
            <Sel value={be.source || 'tat-ca'} onChange={(v: string) => setBE({source: v})} opts={[['tat-ca', 'Video chính + tư liệu'], ['video', 'Chỉ video chính'], ['tu-lieu', 'Chỉ tư liệu (assets)']]} />
          </Fld>
          <Fld label="Hiệu ứng theo nhịp">
            <Sel value={be.fx || 'vua'} onChange={(v: string) => setBE({fx: v})} opts={[['khong', 'Không'], ['it', 'Ít'], ['vua', 'Vừa'], ['nhieu', 'Nhiều']]} />
          </Fld>
          <button className="pri" disabled={!!busy} onClick={autoCut}><Ic n="Scissors" /> {busy === 'cut' ? 'Đang dựng theo nhịp…' : be.seed ? `Phương án khác (${fmt(fa)}–${fmt(fb)})` : `Tự cắt cảnh theo nhịp (${fmt(fa)}–${fmt(fb)})`}</button>
          <div className="row" style={{gap: 6}}>
            <button disabled={!hasMusic} onClick={() => addBeatEl('beatFrames')} title="Các khung bo góc bật theo từng nhịp, kín khung rồi thu lại thành ô — bố cục tự theo khung dọc / vuông / ngang"><Ic n="Columns3" /> Khung nhịp</button>
            <button disabled={!hasMusic} onClick={() => addBeatEl('beatStrips')} title="Các dải xiên lần lượt lộ cảnh mới theo nhịp (chuyển cảnh)"><Ic n="Slash" /> Dải chéo</button>
          </div>
          <label className="chk"><input type="checkbox" checked={!!be.keepSfx} onChange={(e) => setBE({keepSfx: e.target.checked || undefined})} /> Vẫn phát tiếng hiệu ứng trong đoạn này <span className="muted">(mặc định tắt — nhạc đã đủ nhịp)</span></label>
          <p className="hint">Tự cắt: chọn cảnh đẹp trong video chính / tư liệu, mỗi lần đổi cảnh rơi đúng nhịp. Cả video không lời nói thì cắt thẳng video chính; còn lại đặt các cảnh trám đè lên (giữ lời nói). Bấm lại để ra phương án mới; Ctrl+Z để quay lại.</p>
        </div>
      )}
      {beats.length > 0 && (
        <div className="col" style={{marginTop: 6}}>
          <button onClick={snapEls}><Ic n="Magnet" /> Đưa {selected.length ? 'khối đang chọn' : 'mọi khối'} vào nhịp</button>
          <button onClick={() => { addEl('fx', {style: 'beat', amount: 50, start: 0, end: L.r2(total)}, 0); say('Đã thêm hiệu ứng nảy theo nhịp cho cả video'); }}><Ic n="Music2" /> Khung hình nảy theo nhịp</button>
          <button onClick={() => setP({beats: undefined})}>Bỏ vạch nhịp</button>
        </div>
      )}
    </div>
  );
}

function CapTab({ctx}: any) {
  const {plan, setP, data, t, commit, setSel} = ctx;
  const on = !!plan.captions;
  const manual = Array.isArray(plan.captions);
  const fixes: [string, string][] = plan.fixes || [];
  return (
    <>
      <label className="chk big">
        <input type="checkbox" checked={on} onChange={(e) => setP({captions: e.target.checked ? true : false})} /> Hiện phụ đề
      </label>
      {on && (
        <>
          <Fld label="Kiểu phụ đề">
            <Sel value={plan.style?.captions?.preset || L.withStyle(plan, data).style?.captions?.preset || 'tiktok'} onChange={(v: string) => setP({style: L.deepMerge(plan.style, {captions: {preset: v}})})} opts={L.CAP_PRESETS} />
          </Fld>
          <p className="hint">{manual ? 'Đang dùng phụ đề sửa tay — bấm vào khối trên track Phụ đề để sửa chữ.' : 'Phụ đề tự tạo từ lời nói (chữ sai sửa ở danh sách bên dưới).'}</p>
          <Fld label="Bắt đầu hiện từ giây">
            <div className="row">
              <Num value={plan.captionsFrom ?? 0} onChange={(v: number) => setP({captionsFrom: Math.max(0, v)})} />
              <button onClick={() => setP({captionsFrom: L.r2(t)})} title="Lấy vị trí vạch đỏ">
                <Ic n="Crosshair" />
              </button>
            </div>
          </Fld>
          <Fld label="Vị trí dọc">
            <Slide value={plan.captionTop ?? 1390} min={800} max={1560} step={10} onChange={(v: number) => setP({captionTop: v}, 'ct')} />
          </Fld>
          <Fld label="Vị trí ngang">
            <Slide value={plan.captionX ?? 0} min={-400} max={400} step={5} onChange={(v: number) => setP({captionX: v || undefined}, 'cx')} show={(v: number) => (v ? (v > 0 ? 'phải ' : 'trái ') + Math.abs(v) + 'px' : 'giữa')} />
          </Fld>
          <Fld label="Cỡ chữ">
            <Slide value={plan.captionSize ?? 70} min={40} max={110} onChange={(v: number) => setP({captionSize: v}, 'cs')} />
          </Fld>
          <label className="chk">
            <input type="checkbox" checked={plan.captionUpper ?? true} onChange={(e) => setP({captionUpper: e.target.checked})} /> VIẾT HOA
          </label>
          {!manual && (
            <>
              <Fld label="Số chữ mỗi dòng">
                <Slide value={plan.wordsPerPage ?? 3} min={1} max={6} onChange={(v: number) => setP({wordsPerPage: v}, 'wpp')} />
              </Fld>
              <h4>Sửa chữ nhận sai (tự áp cho cả video)</h4>
              {fixes.map(([a, b], i) => (
                <div className="row fix" key={i}>
                  <input value={a} onChange={(e) => setP({fixes: fixes.map((f, k) => (k === i ? [e.target.value.toUpperCase(), f[1]] : f))}, 'fx' + i)} />
                  <span>→</span>
                  <input value={b} onChange={(e) => setP({fixes: fixes.map((f, k) => (k === i ? [f[0], e.target.value] : f))}, 'fy' + i)} />
                  <button onClick={() => setP({fixes: fixes.filter((_, k) => k !== i)})}>
                    <Ic n="X" />
                  </button>
                </div>
              ))}
              <button onClick={() => setP({fixes: [...fixes, ['CHỮ SAI', 'CHỮ ĐÚNG']]})}>
                <Ic n="Plus" /> Thêm chữ cần sửa
              </button>
              <button onClick={() => commit((p: any) => ({...p, captions: L.autoPages(p, data)}))}>
                <Ic n="PenLine" /> Chuyển sang sửa tay từng câu
              </button>
            </>
          )}
          {manual && (
            <>
              <button
                onClick={() => {
                  if (confirm('Bỏ phụ đề đã sửa tay và tạo lại tự động từ lời nói?')) {
                    setP({captions: true});
                    setSel(null);
                  }
                }}
              >
                <Ic n="RotateCcw" /> Tạo lại phụ đề tự động
              </button>
              <button
                onClick={() => {
                  const pages = plan.captions;
                  const page = [{w: 'CHỮ', start: L.r2(t), end: L.r2(t + 0.6)}, {w: 'MỚI', start: L.r2(t + 0.6), end: L.r2(t + 1.4)}];
                  commit((p: any) => ({...p, captions: [...pages, page].sort((x: any, y: any) => x[0].start - y[0].start)}));
                }}
              >
                <Ic n="Plus" /> Thêm câu phụ đề tại vạch đỏ
              </button>
            </>
          )}
        </>
      )}
    </>
  );
}

/* ===== Phong cách: font, kiểu chữ, phụ đề, kiểu chèn minh họa (mặc định cho cả video) ===== */
function StyleTab({ctx}: any) {
  const {plan, data, setP, commit, say} = ctx;
  const eff = L.withStyle(plan, data).style || {};
  const st = plan.style || {};
  const upd = (patch: any, key?: string) => setP({style: L.deepMerge(st, patch)}, key);
  const tx = eff.text || {}, cp = eff.captions || {}, br = eff.broll || {};
  const styles = [...(data.styles || [])].sort((a: any, b: any) => (b.fav ? 1 : 0) - (a.fav ? 1 : 0)); // yêu thích lên đầu
  const applyPreset = (name: string) => {
    const s = styles.find((x: any) => x.name === name);
    if (!s) return;
    fetch(`/api/style/${encodeURIComponent(name)}`)
      .then((r) => r.json())
      .then((j) => {
        commit((p: any) => {
          const n: any = {...p, style: L.clone(j.style || {})};
          for (const [k, v] of Object.entries(j.plan || {})) n[k] = L.clone(v);
          return n;
        });
        say('Đã áp phong cách "' + (j.ten || name) + '"');
      });
  };
  const col = (label: string, v: string | undefined, on: (x: string | undefined) => void, key: string) => (
    <Fld label={label} row>
      <input type="color" value={v || '#ffffff'} onChange={(e) => on(e.target.value.toUpperCase())} />
      {v && <button onClick={() => on(undefined)}>Mặc định</button>}
    </Fld>
  );
  const saveAsStyle = async () => {
    const n = await askText('Đặt tên cho bộ phong cách (giữ nguyên tên = lưu đè bộ đó):', data.projectStyle?.ten && !String(data.projectStyle.ten).startsWith('Video mẫu') ? data.projectStyle.ten : NAME.replace(/^_hoc-/, ''));
    if (!n || !n.trim()) return;
    try {
      await ctx.save(true); // lưu bản đang sửa trước để phong cách lấy đúng như đang thấy
      await api(`/api/video/${ENC}/save-style`, {name: n.trim()});
      say(`Đã lưu phong cách "${n.trim()}" — có trong thư viện phong cách (ảnh minh họa đang vẽ)`);
    } catch (e: any) {
      say(e.message);
    }
  };
  return (
    <>
      <button className="pri" style={{width: '100%', marginBottom: 10}} onClick={saveAsStyle} title="Lưu kiểu chữ, phụ đề, chuyển cảnh, hiệu ứng, màu, âm thanh của video này thành bộ phong cách dùng lại cho video khác">
        <Ic n="Star" /> Lưu phong cách từ video này
      </button>
      {data.projectStyle && (
        <p className="hint">
          Dự án đang theo phong cách <b>{data.projectStyle.ten || 'từ video mẫu'}</b>. Chỉnh ở đây sẽ ghi đè riêng cho video này.
        </p>
      )}
      {(data.components || []).length > 0 && (styles.length > 0 || data.mauStyle) && (
        <>
          <h4>Thành phần — lấy từ bộ nào</h4>
          {(data.components || []).map(([c, lab]: any) => {
            const opts = [['', 'Mặc định'], ...(data.mauStyle?.comps?.includes(c) ? [['_mau', '🎬 Video mẫu']] : []), ...styles.filter((x: any) => (x.comps || []).includes(c)).map((x: any) => [x.name, (x.fav ? '⭐ ' : '🎨 ') + x.ten])];
            return (
              <Fld key={c} label={lab}>
                <Sel
                  value={(data.mix || {})[c] || ''}
                  onChange={async (v: string) => {
                    const m = {...(data.mix || {})};
                    if (v) m[c] = v;
                    else delete m[c];
                    await api(`/api/video/${ENC}/tron`, {mix: m});
                    const d = await api(`/api/video/${ENC}/editor`);
                    ctx.setData((o: any) => ({...o, mix: d.mix, projectStyle: d.projectStyle}));
                    say('Đã đổi: ' + lab);
                  }}
                  opts={opts}
                />
              </Fld>
            );
          })}
          <p className="hint">Mỗi thành phần (chữ, phụ đề, chuyển cảnh…) lấy từ một bộ — trộn được nhiều bộ cho 1 video.</p>
        </>
      )}
      {styles.length > 0 && (
        <Fld label="Áp một bộ phong cách đã lưu">
          <Sel value="" onChange={(v: string) => v && applyPreset(v)} opts={[['', '— chọn —'], ...styles.map((x: any) => [x.name, (x.fav ? '⭐ ' : '') + x.ten + (x.mo_ta ? ' · ' + x.mo_ta : '')])]} />
        </Fld>
      )}
      <h4>Font</h4>
      <Fld label="Chữ to / tiêu đề">
        <Sel value={st.heading || ''} onChange={(v: string) => upd({heading: v || undefined})} opts={FONT_OPTS} />
      </Fld>
      <Fld label="Chữ thường / phụ đề">
        <Sel value={st.font || ''} onChange={(v: string) => upd({font: v || undefined})} opts={FONT_OPTS} />
      </Fld>
      <div className="fontprev" style={{fontFamily: fontCss(eff.heading || eff.font), fontWeight: 900}}>Giá chỉ 2,5 TỶ</div>
      <div className="fontprev sm" style={{fontFamily: fontCss(eff.font)}}>Ngày hôm qua thật bất ngờ</div>
      <h4>Chữ tự do (mặc định)</h4>
      <Fld label="Kiểu chữ">
        <Sel value={st.text?.look || ''} onChange={(v: string) => upd({text: {look: v || undefined}})} opts={L.TEXT_LOOKS} />
      </Fld>
      <Fld label="Hiệu ứng hiện">
        <Sel value={st.text?.anim || ''} onChange={(v: string) => upd({text: {anim: v || undefined}})} opts={L.TEXT_ANIMS} />
      </Fld>
      <Fld label="Hiệu ứng ẩn">
        <Sel value={st.text?.out || ''} onChange={(v: string) => upd({text: {out: v || undefined}})} opts={L.TEXT_OUTS} />
      </Fld>
      {col('Màu chữ', tx.color, (x) => upd({text: {color: x}}), 'tc')}
      {col('Màu từ khóa', tx.hlColor, (x) => upd({text: {hlColor: x}}), 'th')}
      {col('Màu nền chữ', tx.bg, (x) => upd({text: {bg: x}}), 'tb')}
      {col('Màu viền / bóng', tx.strokeColor, (x) => upd({text: {strokeColor: x}}), 'ts')}
      <label className="chk">
        <input type="checkbox" checked={!!tx.upper} onChange={(e) => upd({text: {upper: e.target.checked}})} /> VIẾT HOA
      </label>
      <h4>Phụ đề</h4>
      <Fld label="Kiểu phụ đề">
        <Sel value={cp.preset || 'tiktok'} onChange={(v: string) => upd({captions: {preset: v}})} opts={L.CAP_PRESETS} />
      </Fld>
      <Fld label="Font phụ đề">
        <Sel value={st.captions?.font || ''} onChange={(v: string) => upd({captions: {font: v || undefined}})} opts={FONT_OPTS} />
      </Fld>
      {col('Màu chữ', cp.color, (x) => upd({captions: {color: x}}), 'cc')}
      {col('Màu từ đang đọc', cp.active, (x) => upd({captions: {active: x}}), 'ca')}
      {col('Màu nền (kiểu có nền)', cp.activeBg, (x) => upd({captions: {activeBg: x}}), 'cb')}
      <h4>Lớp da khối có sẵn</h4>
      <Fld label="Thẻ giá, nhãn, checklist, nút kêu gọi, nhãn ngày">
        <Sel value={st.skin || ''} onChange={(v: string) => upd({skin: v || undefined})} opts={[['', eff.skin ? `Theo phong cách (${({'3d': '3D bóng', flat: 'Kính tối hiện đại', light: 'Thẻ trắng', classic: 'Cổ điển', med: 'Địa Trung Hải', luxe: 'Đen vàng', indochine: 'Đông Dương', japandi: 'Japandi', scrap: 'Giấy dán', ticket: 'Vé tàu', podcast: 'Podcast', info: 'Infographic', news: 'Bản tin'} as any)[eff.skin]})` : 'Theo phong cách (3D bóng)'], ['flat', 'Kính tối hiện đại'], ['light', 'Thẻ trắng sáng'], ['classic', 'Cổ điển (ngà, chỉ vàng kép)'], ['med', 'Địa Trung Hải (vòm, xanh – gạch)'], ['luxe', 'Đen vàng thượng lưu'], ['indochine', 'Đông Dương (xanh rêu, đồng)'], ['japandi', 'Japandi (be gỗ)'], ['info', 'Infographic phẳng'], ['news', 'Bản tin truyền hình'], ['scrap', 'Giấy dán băng keo (vlog)'], ['ticket', 'Vé tàu (du lịch)'], ['podcast', 'Tối mềm (podcast)'], ['3d', '3D bóng (kiểu cũ)']]} />
      </Fld>
      {col('Màu nhấn', eff.accent, (x) => upd({accent: x}), 'ac')}
      <Fld label="Khung trang trí cả video">
        <Sel value={typeof st.frame === 'string' ? st.frame : st.frame === undefined ? '' : Array.isArray(st.frame) ? 'multi' : st.frame?.type === 'ink' ? 'ink:' + (st.frame.palette || 'mono') : st.frame?.type || ''} onChange={(v: string) => upd({frame: v === '' ? undefined : v === 'off' ? 'none' : v.startsWith('ink:') ? {type: 'ink', palette: v.slice(4)} : v})} opts={[['', 'Theo phong cách'], ['off', 'Không có'], ['ink:mono', 'Thủy mặc mực tàu (dải giấy trên + lau sậy)'], ['ink:color', 'Thủy mặc nhạt màu'], ['ink:night', 'Thủy mặc đêm trăng'], ['ink:dawn', 'Thủy mặc bình minh'], ['classic', 'Viền chỉ kép + hoa văn góc'], ['arch', 'Viền vòm'], ['corners', 'Góc chữ L'], ['letterbox', 'Dải đen điện ảnh'], ['grain', 'Hạt phim'], ['leak', 'Vệt sáng hắt'], ['datestamp', 'Ngày tháng máy film'], ['rec', 'Khung REC máy quay'], ['wave', 'Sóng âm podcast'], ['ticker', 'Dải chữ chạy thời sự'], ['live', 'Nhãn LIVE + giờ'], ['grid', 'Lưới tọa độ'], ['coords', 'La bàn + tọa độ (bản đồ)'], ...(Array.isArray(st.frame) ? [['multi', 'Nhiều kiểu (theo phong cách)']] : [])]} />
      </Fld>
      <h4>Bố cục & icon</h4>
      <Fld label="Căn chữ mặc định">
        <Sel value={st.layout?.align || ''} onChange={(v: string) => upd({layout: {align: v || undefined}})} opts={[['', eff.layout?.align ? `Theo mẫu (${({left: 'trái', right: 'phải', center: 'giữa'} as any)[eff.layout.align]})` : 'Giữa'], ['center', 'Giữa'], ['left', 'Trái'], ['right', 'Phải']]} />
      </Fld>
      <Fld label="Lề ngang (px)">
        <input type="number" min={24} max={240} value={eff.layout?.marginX ?? 60} onChange={(e) => upd({layout: {marginX: +e.target.value}})} />
      </Fld>
      <Fld label="Icon bên nào của chữ">
        <Sel value={st.layout?.iconPos || ''} onChange={(v: string) => upd({layout: {iconPos: v || undefined}})} opts={[['', 'Theo mẫu / trái'], ['left', 'Trái'], ['right', 'Phải']]} />
      </Fld>
      <Fld label="Nền sau icon">
        <Sel value={st.icons?.bg || ''} onChange={(v: string) => upd({icons: {bg: v || undefined}})} opts={[['', eff.icons?.bg ? 'Theo mẫu' : 'Huy hiệu 3D'], ['badge', 'Huy hiệu 3D'], ['circle', 'Tròn phẳng'], ['square', 'Vuông bo'], ['none', 'Không nền']]} />
      </Fld>
      <Fld label="Kiểu icon">
        <Sel value={st.icons?.kind || ''} onChange={(v: string) => upd({icons: {kind: v || undefined}})} opts={[['', 'Theo mẫu'], ['lucide', 'Icon nét'], ['filled', 'Icon đặc'], ['emoji', 'Emoji']]} />
      </Fld>
      {col('Màu icon', eff.icons?.color, (x) => upd({icons: {color: x}}), 'ic')}
      {eff.icons?.set?.length > 0 && <p className="hint">Bộ icon mẫu hay dùng: {eff.icons.set.join('  ')}</p>}
      <h4>Chèn minh họa</h4>
      <Fld label="Cảnh trám vào">
        <Sel value={st.broll?.enter || ''} onChange={(v: string) => upd({broll: {enter: v || undefined}})} opts={L.BROLL_IN} />
      </Fld>
      <Fld label="Cảnh trám ra">
        <Sel value={st.broll?.exit || ''} onChange={(v: string) => upd({broll: {exit: v || undefined}})} opts={L.BROLL_OUT} />
      </Fld>
      <Fld label="Vùng cảnh trám">
        <Sel value={st.broll?.area || ''} onChange={(v: string) => upd({broll: {area: v || undefined}})} opts={L.BROLL_AREA} />
      </Fld>
      <Fld label="Kiểu khung nổi">
        <Sel value={st.broll?.pip || ''} onChange={(v: string) => upd({broll: {pip: v || undefined}})} opts={L.PIP_LOOKS} />
      </Fld>
      <label className="chk">
        <input type="checkbox" checked={br.kenburns !== false} onChange={(e) => upd({broll: {kenburns: e.target.checked}})} /> Ảnh trám chuyển động chậm (Ken Burns)
      </label>
      {plan.style && (
        <button onClick={() => setP({style: undefined})}>
          <Ic n="RotateCcw" /> Bỏ chỉnh riêng (về phong cách {data.projectStyle ? 'dự án' : 'mặc định'})
        </button>
      )}
      <p className="hint">Chữ/khung nào chỉnh riêng ở cột Thuộc tính thì giữ chỉnh riêng. Lưu phong cách thành bộ dùng lại: nhờ Claude hoặc rút từ video mẫu.</p>
    </>
  );
}

function BrandTab({ctx}: any) {
  const {plan, data, setP} = ctx;
  const th = plan.theme || data.theme;
  const names: Record<string, string> = {light: 'Xanh sáng', mid: 'Màu chính', dark: 'Màu đậm (viền chữ)', gold1: 'Vàng sáng (chữ nổi bật)', gold2: 'Vàng đậm'};
  return (
    <>
      <h4>Màu đồ hoạ của video này</h4>
      {Object.keys(names).map((k) => (
        <Fld key={k} label={names[k]} row>
          <input type="color" value={th[k] || '#000000'} onChange={(e) => setP({theme: {...th, [k]: e.target.value.toUpperCase()}}, 'th' + k)} />
        </Fld>
      ))}
      {plan.theme && <button onClick={() => setP({theme: undefined})}>Dùng màu thương hiệu chung</button>}
      <p className="hint">Màu chung cho mọi video đổi ở ⚙ Cài đặt của giao diện chính.</p>
    </>
  );
}

/** Đặt khối ra SAU người (cần tách người khỏi nền) */
function BehindBox({ctx, el, i}: any) {
  const {plan, data, cutting, runCutout, commit, selected} = ctx;
  const ids = selected.length > 1 ? selected : [i];
  const z = L.zOfE(el), back = z < 0;
  const pcs = back ? L.personPieces(plan, data.info.durationSec) : [];
  const have = new Set(data.personFiles || []);
  const missing = new Set(pcs.filter((x: any) => !have.has(x.file)).map((x: any) => x.file)).size;
  const side = plan.elements.filter((e: any) => L.isLayerEl(e) && (L.zOfE(e) < 0) === back).map(L.zOfE);
  const vals = [...new Set([...side, ...(plan.captions && !back ? [L.capZOf(plan)] : [])])].sort((a: number, b: number) => b - a);
  const pos = vals.indexOf(z) + 1;
  const mv = (op: any, msg: string) => {
    const n = L.moveLayer(plan, ids, op);
    if (n === plan) return ctx.say('Đã ở lớp ' + (op === 'up' ? 'trên cùng' : 'dưới cùng') + (back ? ' (phía sau người)' : ''));
    commit(n);
    ctx.say(msg);
  };
  return (
    <div className="card">
      <div className="ctitle">
        <Ic n="Layers" s={14} /> Lớp
        <div className="grow" />
        <span className="hint" style={{margin: 0}}>{back ? 'sau người' : 'trước người'} · {pos}/{vals.length} từ trên xuống</span>
      </div>
      <div className="row lyrbtn">
        <button title="Đưa lên trên cùng (Ctrl+Shift+])" onClick={() => mv('top', 'Đã đưa lên trên cùng')}><Ic n="ChevronsUp" /></button>
        <button title="Lên 1 lớp (Ctrl+])" onClick={() => mv('up', 'Đã đưa lên 1 lớp')}><Ic n="ChevronUp" /></button>
        <button title="Xuống 1 lớp (Ctrl+[)" onClick={() => mv('down', 'Đã đưa xuống 1 lớp')}><Ic n="ChevronDown" /></button>
        <button title="Xuống dưới cùng (Ctrl+Shift+[)" onClick={() => mv('bottom', 'Đã đưa xuống dưới cùng')}><Ic n="ChevronsDown" /></button>
        {back ? (
          <button onClick={() => mv('front', 'Đã đưa ra TRƯỚC người')}><Ic n="UserRound" /> Ra trước người</button>
        ) : (
          <button onClick={() => mv('behind', 'Đã đặt SAU người')}><Ic n="UserRound" /> Ra sau người</button>
        )}
      </div>
      <p className="hint">Hoặc kéo khối lên / xuống giữa các hàng trên timeline (hàng trên đè hàng dưới; thả dưới hàng <b>Người</b> = sau người).</p>
      {back &&
        (cutting ? (
          <p className="hint">⏳ Đang tách người khỏi nền cho phần mới… {cutting.pct}%{cutting.eta ? ` · còn khoảng ${Math.max(1, Math.round(cutting.eta / 60))} phút` : ''}</p>
        ) : missing ? (
          <>
            <p className="hint warn">Còn {missing} khúc chưa tách người (tool tự tách trong nền; bấm Xuất video cũng tự tách).</p>
            <button onClick={runCutout}><Ic n="UserRoundCheck" /> Tách người ngay</button>
          </>
        ) : (
          <p className="hint">✅ Đã tách người — dời / kéo dài khối thoải mái, phần mới tool tự tách thêm.</p>
        ))}
    </div>
  );
}

/* ================= cột phải: thuộc tính ================= */
const FIELDS0: Record<string, any[]> = {
  presenter: [['mode', 'Kiểu', 'sel', L.PRES_MODES], ['bg', 'Nền phía sau', 'sel', L.PRES_BG], ['bgColor', 'Màu nền (kiểu Một màu)', 'color'], ['s', 'Cỡ thẻ', 'frac'], ['x', 'Tâm ngang', 'frac'], ['y', 'Tâm dọc (px)', 'y'], ['inDur', 'Thời gian chuyển vào (giây)', 'num']],
  phrase: [['sm', 'Dòng dẫn nhỏ', 'text'], ['big', 'Chữ lớn in nghiêng (**bôi vàng**, __ô đen__)', 'area'], ['tag', 'Hộp chữ in hoa', 'text'], ['tagStyle', 'Kiểu hộp', 'sel', [['box', 'Hộp màu IN HOA'], ['pill', 'Viên trắng']]],
    ['size', 'Cỡ chữ lớn', 'range', 60, 200, 120], ['color', 'Màu chữ lớn', 'color'], ['align', 'Căn', 'sel', [['', 'Theo phong cách'], ['left', 'Trái'], ['center', 'Giữa'], ['right', 'Phải']]], ['y', 'Vị trí dọc', 'y']],
  counter: [['label', 'Nhãn trên', 'text'], ['to', 'Số cuối (vd 2,55)', 'text'], ['from', 'Đếm từ', 'text'], ['prefix', 'Chữ trước số', 'text'], ['suffix', 'Đơn vị sau số (tỷ, m²…)', 'text'], ['note', 'Dòng dưới', 'text'],
    ['count', 'Thời gian đếm (giây)', 'num'], ['size', 'Cỡ số', 'range', 120, 360, 230], ['color', 'Màu số', 'color'], ['y', 'Vị trí dọc', 'y']],
  stamp: [['icon', 'Dấu', 'sel', [['x', '✕ Không'], ['check', '✓ Có']]], ['text', 'Chữ dưới dấu', 'text'], ['size', 'Cỡ', 'range', 120, 500, 260], ['color', 'Màu', 'color'], ['x', 'Vị trí ngang', 'frac'], ['y', 'Vị trí dọc', 'y'], ['rotate', 'Nghiêng (độ)', 'range', -30, 30, -8]],
  tabs: [['title', 'Tiêu đề', 'text'], ['items', 'Các tab (lúc chuyển sang)', 'items'], ['size', 'Cỡ chữ', 'range', 30, 70, 44], ['y', 'Vị trí dọc', 'y']],
  beatFrames: [['src', 'Cảnh (1 file: các khung ghép thành 1 cảnh)', 'asset'], ['from', 'Bắt đầu từ giây (trong file)', 'num'],
    ['layout', 'Bố cục', 'sel', [['auto', 'Tự theo khung hình'], ['cols', 'Khung đứng xếp ngang'], ['rows', 'Dải ngang xếp chồng'], ['grid', 'Lưới ô']]],
    ['count', 'Số khung (0 = tự theo khung hình)', 'range', 0, 8, 0], ['every', 'Mỗi khung bật sau (số nhịp)', 'range', 1, 4, 1], ['gap', 'Khe hở (px)', 'range', 0, 60, 13], ['radius', 'Bo góc (px)', 'range', 0, 120, 38],
    ['soft', 'Hiện dần (mềm, hợp nhạc êm)', 'chk'], ['collapse', 'Thu lại thành ô vuông sau khi đủ khung', 'chk'], ['exit', 'Kết thúc', 'sel', [['expand', 'Bung ra kín khung'], ['cut', 'Cắt thẳng']]], ['bg', 'Màu nền', 'color']],
  beatStrips: [['src', 'Cảnh mới (lộ qua các dải)', 'asset'], ['from', 'Bắt đầu từ giây (trong file)', 'num'], ['count', 'Số dải', 'range', 2, 7, 3],
    ['every', 'Mỗi dải sau (số nhịp)', 'range', 1, 4, 1], ['soft', 'Trượt vào mềm (hợp nhạc êm)', 'chk'], ['angle', 'Độ nghiêng (độ, 0 = tự theo khung hình)', 'range', -60, 60, 0], ['line', 'Màu đường kẻ (none = không kẻ)', 'color']],
  solid: [['color', 'Màu', 'color'], ['fadeIn', 'Hiện dần (giây)', 'num'], ['fadeOut', 'Mờ dần (giây)', 'num']],
  bars: [['color', 'Màu viền', 'color'], ['size', 'Độ dày (px, trống = tự theo khung)', 'num']],
  tiles: [['items', 'Các ô (lúc bật)', 'items'], ['size', 'Cỡ chữ', 'range', 26, 60, 38], ['y', 'Vị trí dọc', 'y']],
  note: [['title', 'Tiêu đề (chữ viết tay)', 'text'], ['items', 'Các dòng', 'items'], ['size', 'Cỡ chữ', 'range', 30, 70, 46], ['rotate', 'Nghiêng (độ)', 'range', -8, 8, -1.5], ['y', 'Vị trí dọc', 'y']],
  bubble: [['text', 'Câu hỏi (**bôi vàng**)', 'area'], ['side', 'Đuôi bóng', 'sel', [['r', 'Bên phải'], ['l', 'Bên trái']]], ['size', 'Cỡ chữ', 'range', 34, 90, 54], ['bg', 'Màu bóng', 'color'], ['color', 'Màu chữ', 'color'], ['x', 'Vị trí ngang', 'frac'], ['y', 'Vị trí dọc', 'y']],
  chart: [['kind', 'Kiểu biểu đồ', 'sel', [['bar', 'Cột'], ['hbar', 'Thanh ngang'], ['donut', 'Tròn'], ['line', 'Đường'], ['progress', 'Thanh tiến độ']]], ['title', 'Tiêu đề', 'text'],
    ['data', 'Số liệu (Nhãn: số, Nhãn: số…)', 'area'], ['unit', 'Đơn vị', 'text'], ['highlight', 'Tô nổi nhãn', 'text'], ['max', 'Giá trị tối đa (tiến độ)', 'num'], ['source', 'Nguồn số liệu', 'text'],
    ['color', 'Màu', 'color'], ['y', 'Vị trí dọc', 'y']],
  spark: [['size', 'Cỡ', 'range', 30, 160, 70], ['color', 'Màu', 'color'], ['count', 'Số sao', 'num1'], ['x', 'Vị trí ngang', 'frac'], ['y', 'Vị trí dọc', 'y']],
  text: [['text', 'Nội dung', 'area'], ['hl', 'Từ khóa tô màu (cách nhau dấu phẩy)', 'hl'], ['hlStyle', 'Kiểu tô từ khóa', 'sel', L.HL_STYLES], ['look', 'Kiểu chữ', 'sel', L.TEXT_LOOKS], ['font', 'Font', 'font'],
    ['size', 'Cỡ chữ', 'range', 40, 200], ['color', 'Màu chữ', 'color'],
    ['hlColor', 'Màu từ khóa', 'color'], ['bg', 'Màu nền (kiểu Nền màu / Dạ quang)', 'color'], ['stroke', 'Độ dày viền', 'range', 0, 40, 11], ['strokeColor', 'Màu viền / bóng', 'color'],
    ['upper', 'VIẾT HOA', 'chk'], ['italic', 'Nghiêng', 'chk'], ['x', 'Vị trí ngang', 'frac'], ['y', 'Vị trí dọc', 'y'], ['rotate', 'Xoay (độ)', 'range', -25, 25, 0],
    ['width', 'Bề ngang khung chữ (px)', 'range', 160, 1060, 960], ['autofit', 'Tự co chữ cho vừa khung', 'chk'], ['maxLines', 'Số dòng tối đa khi tự co', 'num1'],
    ['curve', 'Uốn cong chữ (âm = cong xuống)', 'range', -100, 100, 0], ['grad', 'Chữ màu chuyển sắc', 'grad'], ['fillSrc', 'Lồng ảnh vào chữ', 'asset'], ['count', 'Số chạy từ 0 lên', 'chk']],
  sticker: [['icon', 'Emoji hoặc tên icon', 'sticker'], ['size', 'Cỡ', 'range', 60, 420, 150], ['color', 'Màu (icon)', 'color'],
    ['loop', 'Chuyển động', 'sel', L.LOOPS], ['x', 'Vị trí ngang', 'frac'], ['y', 'Vị trí dọc', 'y'], ['rotate', 'Xoay (độ)', 'range', -45, 45, 0]],
  chip: [['text', 'Chữ (nên ≤ 24 ký tự)', 'text'], ['icon', 'Icon', 'icon'], ['y', 'Vị trí dọc', 'y']],
  priceHook: [['price', 'Giá / số lớn', 'text'], ['sub', 'Dòng phụ', 'text'], ['y', 'Vị trí dọc', 'y']],
  rangeCard: [['label', 'Nhãn', 'text'], ['value', 'Giá trị', 'text'], ['note', 'Ghi chú (tuỳ chọn)', 'text'], ['y', 'Vị trí dọc', 'y']],
  bigQuestion: [['text', 'Chữ', 'text'], ['y', 'Vị trí dọc', 'y']],
  checklist: [['title', 'Tiêu đề', 'text'], ['items', 'Các dòng', 'items'], ['y', 'Vị trí dọc', 'y']],
  cta: [['text', 'Chữ', 'text'], ['icon', 'Icon', 'icon'], ['y', 'Vị trí dọc', 'y']],
  broll: [['src', 'File ảnh/video', 'asset'], ['from', 'Đoạn lấy trong file (kéo 2 mép / kéo giữa)', 'trim'], ['label', 'Nhãn (tuỳ chọn)', 'text'],
    ['area', 'Vùng hiện', 'sel', L.BROLL_AREA], ['split', 'Chiều cao vùng trám (% khung)', 'range', 25, 70, 45], ['feather', 'Độ hoà trộn mép giao (px)', 'range', 0, 400, 170], ['seam', 'Đường kẻ mép giao (màu)', 'color'], ['transition', 'Hiệu ứng vào', 'sel', L.BROLL_IN], ['exit', 'Hiệu ứng ra', 'sel', L.BROLL_OUT], ['rate', 'Tốc độ video trám', 'rate'], ['volume', 'Tiếng của video trám', 'vol'],
    ['mask', 'Mặt nạ', 'sel', L.MASKS], ['maskX', 'Tâm mặt nạ — ngang', 'mfrac'], ['maskY', 'Tâm mặt nạ — dọc', 'mfrac'], ['maskS', 'Cỡ mặt nạ', 'msize']],
  pip: [['src', 'File ảnh/video', 'asset'], ['from', 'Đoạn lấy trong file (kéo 2 mép / kéo giữa)', 'trim'], ['label', 'Nhãn (tuỳ chọn)', 'text'], ['look', 'Kiểu khung', 'sel', L.PIP_LOOKS], ['w', 'Bề rộng khung (px)', 'range', 200, 1080, 880], ['h', 'Chiều cao phần ảnh (px)', 'range', 120, 1700, 560], ['x', 'Tâm ngang', 'frac'], ['y', 'Vị trí dọc', 'y'], ['rate', 'Tốc độ video', 'rate'], ['volume', 'Tiếng của video', 'vol'],
    ['mask', 'Mặt nạ (ảnh trong khung)', 'sel', L.MASKS], ['maskX', 'Tâm mặt nạ — ngang', 'mfrac'], ['maskY', 'Tâm mặt nạ — dọc', 'mfrac'], ['maskS', 'Cỡ mặt nạ', 'msize']],
  fx: [['style', 'Kiểu hiệu ứng', 'sel', L.FRAME_FX], ['amount', 'Cường độ', 'range', 10, 100, 60]],
  overlay: [['kind', 'Loại', 'sel', L.OVERLAY_KINDS], ['amount', 'Cường độ', 'range', 10, 150, 70], ['blend', 'Hoà trộn', 'sel', L.BLENDS], ['color', 'Màu (bỏ = mặc định)', 'color'],
    ['density', 'Mật độ hạt', 'range', 0.3, 3, 1], ['speed', 'Tốc độ', 'range', 0.2, 3, 1], ['seed', 'Biến thể (số)', 'num1'], ['x', 'Tâm ngang (lóa / tia)', 'frac'], ['y', 'Tâm dọc (px)', 'y']],
  shape: [['kind', 'Hình', 'sel', L.SHAPE_KINDS], ['text', 'Chữ (chú thích)', 'text'], ['color', 'Màu', 'color'], ['width', 'Độ dày nét', 'range', 3, 40, 11], ['draw', 'Thời gian vẽ ra (giây)', 'num'],
    ['x', 'X điểm đầu / tâm (px)', 'range', 0, 1080, 540], ['y', 'Y điểm đầu / tâm (px)', 'range', 0, 1920, 900], ['x2', 'X điểm cuối (mũi tên, chú thích)', 'range', 0, 1080, 800], ['y2', 'Y điểm cuối', 'range', 0, 1920, 700],
    ['w', 'Rộng (khoanh, khung, gạch chân)', 'range', 60, 1000, 360], ['h', 'Cao', 'range', 40, 900, 200], ['bend', 'Độ cong (mũi tên)', 'range', -0.6, 0.6, 0.25], ['wave', 'Gạch lượn sóng', 'chk'], ['marker', 'Kiểu bút dạ (gạch chân)', 'chk'], ['glow', 'Phát sáng', 'chk']],
  text3d: [['text', 'Nội dung', 'area'], ['face', 'Mặt chữ', 'sel', L.T3D_FACE], ['motion', 'Chuyển động', 'sel', L.T3D_MOTION], ['font', 'Font', 'font'], ['size', 'Cỡ chữ', 'range', 60, 260, 140],
    ['depth', 'Độ dày khối', 'range', 4, 60, 26], ['color', 'Màu mặt (trơn)', 'color'], ['side', 'Màu thành khối', 'color'], ['upper', 'VIẾT HOA', 'chk'], ['glow', 'Phát sáng', 'chk'], ['x', 'Vị trí ngang', 'frac'], ['y', 'Vị trí dọc', 'y']],
  text3dPro: [['text', 'Nội dung (Enter = xuống dòng)', 'area'], ['sub', 'Dòng phụ nhỏ', 'text'], ['mat', 'Chất liệu', 'sel', L.T3DP_MATS], ['color', 'Màu (chất liệu Màu tự chọn)', 'color'],
    ['font', 'Font 3D', 'sel', L.T3DP_FONTS], ['anim', 'Hiện ra', 'sel', L.T3DP_ANIMS], ['size', 'Cỡ chữ (px)', 'range', 80, 320, 190], ['depth', 'Độ dày khối (× cỡ chữ)', 'range', 0.05, 0.8, 0.28],
    ['width', 'Bề ngang tối đa (px)', 'range', 300, 1060, 920], ['x', 'Tâm ngang (px)', 'range', 0, 1080, 540], ['y', 'Vị trí dọc', 'y'], ['stagger', 'Giây giữa 2 chữ', 'num'],
    ['noGlint', 'Tắt vệt sáng chạy qua', 'chk'], ['noShadow', 'Tắt bóng đổ', 'chk'], ['noSway', 'Tắt lắc nhẹ', 'chk']],
  photo3d: [],
  screen3d: [['look', 'Kiểu màn hình (điểm xuất phát)', 'sel', L.S3D_LOOKS], ['enter', 'Hiện ra', 'sel', L.S3D_ENTER], ['color', 'Màu chủ đạo (viền / neon)', 'color'], ['x', 'Tâm ngang (px)', 'range', 0, 1080, 330], ['y', 'Vị trí dọc', 'y'],
    ['w', 'Rộng (px)', 'range', 240, 1040, 620], ['ratio', 'Tỉ lệ cao / rộng', 'range', 0.4, 1.8, 0.64], ['tiltY', 'Nghiêng ngang (độ)', 'range', -60, 60, 16], ['tiltX', 'Nghiêng dọc (độ)', 'range', -30, 30, 4], ['handFollow', 'Nghiêng theo tay (0–1)', 'range', 0, 1, 0.5]],
  object3d: [['pitch', 'Góc nhìn xuống mặt đất (độ)', 'range', 5, 60, 24], ['noShadow', 'Tắt bóng đổ', 'chk']],
  card3d: [['src', 'File ảnh/video', 'asset'], ['from', 'Đoạn lấy trong file (kéo 2 mép / kéo giữa)', 'trim'], ['move', 'Camera', 'sel', L.CARD_MOVES], ['label', 'Nhãn', 'text'], ['w', 'Rộng (px)', 'range', 300, 1000, 760],
    ['ratio', 'Tỉ lệ cao/rộng', 'range', 0.5, 1.8, 1.25], ['radius', 'Bo góc', 'range', 0, 80, 28], ['reflect', 'Phản chiếu dưới chân', 'chk'], ['x', 'Tâm ngang', 'frac'], ['y', 'Tâm dọc (px)', 'y'], ['volume', 'Tiếng của video', 'vol']],
  scene: [['kind', 'Loại cảnh', 'sel', L.SCENE_KINDS], ['title', 'Tiêu đề', 'text'], ['kicker', 'Nhãn nhỏ trên (mở đầu)', 'text'], ['sub', 'Dòng phụ', 'text'], ['handle', 'Tên kênh (kết)', 'text'],
    ['rows', 'Các dòng — mỗi dòng "[Icon] Nhãn: giá trị" (so sánh dạng bảng: "Nhãn: A / B")', 'rows'], ['accent', 'Màu nhấn', 'color'], ['bg', 'Nền', 'sel', [['', 'Tự động'], ['none', 'Không (thấy video)'], ['dim', 'Làm tối video'], ['dark', 'Nền tối đặc'], ['brand', 'Màu thương hiệu']]],
    ['a', 'Bên A (so sánh) — dòng 1 tên, "= giá", các dòng ý ("-" = nhược)', 'side'], ['b', 'Bên B (so sánh)', 'side'],
    ['win', 'Bên thắng', 'sel', [['', 'Không'], ['a', 'A'], ['b', 'B']]], ['light', 'Thẻ sáng (chữ đen)', 'chk'], ['step', 'Mỗi dòng hiện cách (giây)', 'num'], ['y', 'Vị trí dọc', 'y']],
  dayBadge: [['day', 'Ngày thứ', 'num1'], ['total', 'Tổng số ngày', 'num1']],
  canhAI: [['canh', 'Cảnh (thư mục trong dự án)', 'canh'], ['data', 'Dữ liệu đưa vào cảnh (JSON)', 'json'], ['from', 'Bắt đầu từ giây thứ (của cảnh)', 'num'], ['speed', 'Tốc độ chạy cảnh', 'num'],
    ['fit', 'Khớp khung', 'sel', [['', 'Phủ kín (cover)'], ['contain', 'Vừa khung (contain)']]], ['fadeIn', 'Mờ vào (giây)', 'num'], ['fadeOut', 'Mờ ra (giây)', 'num'], ['opacity', 'Độ đậm', 'range', 0, 1, 1], ['z', 'Lớp chồng (z — số nhỏ nằm dưới)', 'num']],
  blenderFx: [['fx', 'Thư mục khung (fx/<tên>)', 'text'], ['from', 'Bắt đầu từ giây thứ (của hiệu ứng)', 'num'], ['speed', 'Tốc độ', 'num'],
    ['loop', 'Lặp vòng', 'chk'], ['blend', 'Hoà trộn', 'sel', [['', 'Thường'], ['screen', 'Sáng (screen)'], ['add', 'Cộng sáng'], ['overlay', 'Overlay']]],
    ['fadeIn', 'Mờ vào (giây)', 'num'], ['fadeOut', 'Mờ ra (giây)', 'num'], ['opacity', 'Độ đậm', 'range', 0, 1, 1], ['z', 'Lớp chồng (z — số nhỏ nằm dưới)', 'num']],
  theNha: [['img', 'Ảnh căn nhà', 'asset'], ['title', 'Tiêu đề', 'text'], ['price', 'Giá (thẻ vàng)', 'text'], ['items', 'Thẻ thông tin (JSON: [{label, value, icon}])', 'json'],
    ['accent', 'Màu nhấn', 'color'], ['bg', 'Nền xanh đêm kín khung', 'chk'], ['y', 'Vị trí dọc', 'y']],
  luoiLoang: [['cells', 'Các ô (JSON: [{src, from, at, reveal}])', 'json'], ['layout', 'Bố cục', 'sel', [['', 'Tự động'], ['2x2', '2 × 2'], ['doc', 'Xếp dọc'], ['ngang', 'Xếp ngang']]],
    ['reveal', 'Kiểu hiện ô', 'sel', [['', 'Mực loang'], ['mo', 'Mờ dần'], ['truot', 'Trượt']]], ['dur', 'Giây mỗi ô loang', 'num'], ['lines', 'Câu trích (JSON: [{text, sub, at}])', 'json'],
    ['color', 'Màu chữ', 'color'], ['textY', 'Vị trí dọc chữ (px)', 'num'], ['full', 'Cuối khối ô cuối phóng kín khung', 'chk']],
  hieuUng: [['kind', 'Kiểu', 'sel', [['frameBreak', 'Bước ra khỏi khung'], ['digitalZoom', 'Zoom kỹ thuật số'], ['uiWorld', 'Thế giới giao diện'], ['textBehind', 'Chữ sau người']]],
    ['text', 'Chữ', 'text'], ['sub', 'Dòng phụ', 'text'], ['frame', 'Khung (Bước ra khỏi khung)', 'sel', [['card', 'Thẻ'], ['polaroid', 'Polaroid'], ['phone', 'Điện thoại']]],
    ['tilt', 'Nghiêng khung (độ)', 'num'], ['color', 'Màu chữ', 'color'], ['scale', 'Độ phóng (Zoom)', 'num'], ['label', 'Nhãn (Zoom)', 'text'], ['items', 'Thẻ giao diện (JSON: [{text, sub, icon} | {src}])', 'json']],
  mapBds: [['places', 'Địa điểm (JSON: [{name, lng, lat, img, sub, label}])', 'json'], ['rings', 'Vòng bán kính km (JSON, vd [1, 3, 5])', 'json'], ['centerLabel', 'Nhãn tâm', 'text'],
    ['order', 'Thứ tự đoạn (JSON)', 'json'], ['basemap', 'Nền bản đồ', 'sel', [['', 'Vệ tinh Esri'], ['eox', 'Vệ tinh EOX'], ['toi', 'Nền tối']]], ['dim', 'Làm tối nền', 'range', 0, 1, 0.3], ['color', 'Màu nhấn', 'color']],
  audio: [['src', 'File âm thanh', 'asset'], ['from', 'Đoạn lấy trong file (kéo 2 mép / kéo giữa)', 'trim'], ['volume', 'Âm lượng', 'vol2'], ['rate', 'Tốc độ phát', 'arate'],
    ['fadeIn', 'To dần ở đầu (giây)', 'num'], ['fadeOut', 'Nhỏ dần ở cuối (giây)', 'num'], ['loop', 'Lặp lại khi hết file', 'chk']],
  zoom: [['style', 'Kiểu zoom', 'sel', L.ZOOM_STYLES], ['scale', 'Độ phóng', 'scale'], ['x', 'Điểm zoom ngang', 'frac'], ['y', 'Điểm zoom dọc', 'frac']],
};
// khối chỉ có "Vị trí dọc" -> thêm "Dời ngang" (kéo trên khung hình cũng dời ngang được)
const FIELDS: Record<string, any[]> = Object.fromEntries(
  Object.entries(FIELDS0).map(([k, f]) => [k, f.some((x: any) => x[0] === 'y') && !f.some((x: any) => x[0] === 'x' || x[0] === 'dx') ? [...f, ['dx', 'Dời ngang (px)', 'range', -540, 540, 0]] : f]),
);

function AssetPick({ctx, value, kind, onChange}: any) {
  const list = ctx.data.assets.filter((a: any) => (kind === 'audio' ? a.kind === 'audio' : a.kind !== 'audio'));
  const mainV = kind !== 'audio' ? ctx.data.info?.video : ''; // video chính cũng chọn được (cảnh trám / khung nhịp lấy từ video gốc)
  const missing = value && value !== mainV && !list.some((a: any) => a.path === value);
  return (
    <div className="col">
      <select value={value || ''} onChange={(e) => onChange(e.target.value)} className={missing || !value ? 'warn' : ''}>
        <option value="">— chọn file —</option>
        {missing && <option value={value}>⚠ thiếu: {value}</option>}
        {mainV && <option value={mainV}>🎬 Video chính ({mainV.split('/').pop()})</option>}
        {list.map((a: any) => (
          <option key={a.path} value={a.path}>
            {a.path.replace(/^assets\//, '')}
          </option>
        ))}
      </select>
      <UploadBtn ctx={ctx} label="Tải file mới" accept={kind === 'audio' ? 'audio/*' : 'image/*,video/*'} onDone={(g: string[]) => g[0] && onChange(g[0])} />
    </div>
  );
}

/* ---- cột thuộc tính: chia mục gọn (Nội dung · Kiểu dáng · Vị trí & kích thước · Khác), nhớ mục đang thu gọn ---- */
const NO_RESET = new Set(['text', 'src', 'kind', 'price', 'title', 'items', 'rows', 'a', 'b', 'data', 'places', 'icon', 'style', 'mode', 'day', 'total', 'to', 'big']);
const SEC_OF = (f: any): string => {
  const k = String(f[0]), kind = f[2];
  if (kind === 'arate' || kind === 'vol2' || k === 'fadeIn' || k === 'fadeOut') return 'nd'; // khối âm thanh: âm lượng / tốc độ / vuốt ở mục chính
  if (/^(x|y|dx|x2|y2|w|h|rotate|bend|ratio|area|split|feather|seam|s|radius|width|align|side)$/.test(k) && !(k === 'side' && f[2] === 'side')) return k === 'width' && f[2] === 'range' && f[1].includes('nét') ? 'kieu' : k === 'side' ? 'kieu' : 'vitri';
  if (/^(look|font|size|color|hlColor|hlStyle|bg|bgColor|stroke|strokeColor|upper|italic|face|depth|glow|marker|wave|accent|light|tagStyle|loop|blend|amount|density|speed|seed|reflect|motion|move|weight|spacing|kb|curve|grad|fillSrc|count|autofit|maxLines)$/.test(k) || kind === 'color') return 'kieu';
  if (/^(from|rate|volume|draw|step|count|max|unit|source|highlight|win|transition|exit|inDur)$/.test(k)) return 'khac';
  return 'nd';
};
const SECS: [string, string][] = [['nd', 'Nội dung'], ['kieu', 'Kiểu dáng'], ['vitri', 'Vị trí & kích thước'], ['khac', 'Khác']];
function FieldSections({fields, field}: any) {
  const [closed, setClosed] = useState<string[]>(() => {
    try { return JSON.parse(localStorage.getItem('secClosed') || '[]'); } catch { return []; }
  });
  const tog = (k: string) => setClosed((c) => {
    const n = c.includes(k) ? c.filter((x) => x !== k) : [...c, k];
    try { localStorage.setItem('secClosed', JSON.stringify(n)); } catch {}
    return n;
  });
  const groups = SECS.map(([k, l]) => [k, l, fields.filter((f: any) => SEC_OF(f) === k).map(field).filter(Boolean)] as [string, string, any[]]).filter((g) => g[2].length);
  if (groups.length <= 1) return <>{groups[0]?.[2]}</>;
  return (
    <>
      {groups.map(([k, l, nodes]) => (
        <div key={k} className={'fsec' + (closed.includes(k) ? ' shut' : '')}>
          <button className="fsech" onClick={() => tog(k)}><Ic n={closed.includes(k) ? 'ChevronRight' : 'ChevronDown'} s={14} /> {l} <small>{nodes.length}</small></button>
          {!closed.includes(k) && <div className="fsecb">{nodes}</div>}
        </div>
      ))}
    </>
  );
}
/* chọn màu: ô màu + màu thương hiệu + màu dùng gần đây */
function ColorPick({value, theme, onChange}: any) {
  const recent: string[] = (() => { try { return JSON.parse(localStorage.getItem('recentColors') || '[]'); } catch { return []; } })();
  const pick = (c: string | undefined) => {
    if (c) {
      const n = [c.toUpperCase(), ...recent.filter((x) => x.toUpperCase() !== c.toUpperCase())].slice(0, 8);
      try { localStorage.setItem('recentColors', JSON.stringify(n)); } catch {}
    }
    onChange(c);
  };
  const th = theme || {};
  const brand = [th.light, th.mid, th.dark, th.gold1, th.gold2].filter(Boolean);
  const base = ['#FFFFFF', '#111111', '#FFE600', '#FF3B30', '#22C55E', '#3B82F6'];
  const sw = (c: string, tip: string) => <button key={tip + c} className={'csw' + ((value || '').toUpperCase() === c.toUpperCase() ? ' on' : '')} style={{background: c}} title={tip + ' ' + c} onClick={(e) => { e.preventDefault(); pick(c); }} />;
  return (
    <div className="cpick">
      <div className="row" style={{gap: 6, alignItems: 'center'}}>
        <input type="color" value={value || '#ffffff'} onChange={(e) => onChange(e.target.value)} onBlur={(e) => pick(e.target.value)} />
        <span className="muted" style={{fontSize: 12}}>{value ? value.toUpperCase() : 'mặc định'}</span>
        {value && <button onClick={(e) => { e.preventDefault(); onChange(undefined); }}>Mặc định</button>}
      </div>
      <div className="cswrow">{brand.map((c: string) => sw(c, 'Màu thương hiệu'))}<i className="csep" />{base.map((c) => sw(c, 'Màu'))}</div>
      {recent.length > 0 && <div className="cswrow"><small className="muted">Gần đây</small>{recent.map((c) => sw(c, 'Gần đây'))}</div>}
    </div>
  );
}
/* sao / dán KIỂU (màu, font, cỡ, hiệu ứng vào-ra…) giữa các khối; áp cho mọi khối cùng loại */
const STYLE_KEYS = ['grad', 'curve', 'count', 'look', 'font', 'size', 'weight', 'color', 'hlColor', 'hlStyle', 'bg', 'bgColor', 'stroke', 'strokeColor', 'shadow', 'upper', 'italic', 'spacing', 'radius',
  'anim', 'out', 'fxIn', 'fxOut', 'inDur', 'outDur', 'ease', 'mblur', 'face', 'depth', 'side', 'glow', 'motion', 'move', 'width', 'marker', 'wave', 'accent', 'light', 'blend', 'amount',
  'loop', 'tagStyle', 'transition', 'exit', 'look', 'sfx', 'sfxVolume'];
let styleClip: {type: string; st: any} | null = null;
function StyleClip({ctx, el, i}: any) {
  const [, force] = useState(0);
  const pickSt = (e: any) => Object.fromEntries(STYLE_KEYS.filter((k) => e[k] !== undefined).map((k) => [k, e[k]]));
  const same = (ctx.plan.elements || []).filter((x: any, q: number) => x && q !== i && x.type === el.type).length;
  return (
    <>
      <button title="Lưu khối đang chọn (chọn nhiều khối = lưu cả cụm) thành MẪU CỦA TÔI — dùng lại ở mọi dự án" onClick={async () => {
        const idx: number[] = ctx.selected.length ? ctx.selected : [i];
        const els = idx.map((q: number) => ctx.plan.elements[q]).filter(Boolean);
        if (!els.length) return;
        const name = await askText('Đặt tên cho mẫu (vd "Giá đỏ nảy", "Cụm tiện ích"):', els[0].text?.split('\n')[0]?.slice(0, 24) || TYPE_NAME[els[0].type] || 'Mẫu của tôi');
        if (!name || !name.trim()) return;
        const t0 = Math.min(...els.map((e: any) => e.start));
        const clean = els.map((e: any) => {
          const c = JSON.parse(JSON.stringify(e));
          ['_i', 'start', 'end', 'trackPts', 'locked', 'hidden', 'group'].forEach((k) => delete c[k]);
          c.at = L.r2(e.start - t0);
          c.dur = L.r2(e.end - e.start);
          if (Array.isArray(c.items)) c.items = c.items.map((it: any) => (it && typeof it.at === 'number' ? {...it, at: L.r2(it.at - e.start)} : it));
          return c;
        });
        try {
          await api('/api/presets', {name: name.trim(), els: clean, dur: L.r2(Math.max(...els.map((e: any) => e.end)) - t0)});
          await loadMine();
          ctx.say(`Đã lưu mẫu "${name.trim()}" — có ở tab Mẫu chữ / Mẫu đồ hoạ → ⭐ Của tôi`);
        } catch (er: any) { ctx.say(er.message); }
      }}><Ic n="Star" /></button>
      <button title="Sao kiểu khối này (màu, font, cỡ, hiệu ứng…)" onClick={() => { styleClip = {type: el.type, st: pickSt(el)}; force((n) => n + 1); ctx.say('Đã sao kiểu — chọn khối khác rồi bấm Dán kiểu'); }}><Ic n="Paintbrush" /></button>
      <button title={styleClip ? `Dán kiểu đã sao (từ ${TYPE_NAME[styleClip.type] || styleClip.type})` : 'Chưa sao kiểu nào'} disabled={!styleClip} onClick={() => {
        if (!styleClip) return;
        const clear = Object.fromEntries(STYLE_KEYS.map((k) => [k, undefined]));
        ctx.setEl(i, {...clear, ...styleClip.st});
        ctx.say('Đã dán kiểu');
      }}><Ic n="ClipboardPaste" /></button>
      {same > 0 && (
        <button title={`Áp kiểu khối này cho ${same} khối ${TYPE_NAME[el.type] || el.type} khác`} onClick={() => {
          if (!confirm(`Áp kiểu (màu, font, cỡ, hiệu ứng vào/ra…) của khối này cho ${same} khối "${TYPE_NAME[el.type] || el.type}" khác?`)) return;
          const st = pickSt(el), clear = Object.fromEntries(STYLE_KEYS.map((k) => [k, undefined]));
          ctx.commit((p: any) => ({...p, elements: p.elements.map((x: any, q: number) => (x && q !== i && x.type === el.type ? JSON.parse(JSON.stringify({...x, ...clear, ...st})) : x))}));
          ctx.say(`Đã áp kiểu cho ${same} khối — Ctrl+Z để hoàn tác`);
        }}><Ic n="CopyCheck" /></button>
      )}
    </>
  );
}

/* ---- tiếng hiệu ứng (track "Hiệu ứng âm") ---- */
function SfxPanel({ctx, i}: any) {
  const {plan, setEl, t, seek, setSel, delSel, previewRange} = ctx;
  const e = plan.elements[i];
  if (!e) return <aside className="right" />;
  const solo = e.type === 'sfx';
  const at = Math.max(0, e.start + (e.sfxOff || 0));
  const setAt = (v: number) => {
    v = L.r2(Math.max(0, v));
    if (solo) setEl(i, {start: v, end: L.r2(v + (e.end - e.start))});
    else setEl(i, {sfxOff: L.r2(v - e.start) || undefined});
  };
  return (
    <aside className="right">
      <h3>
        <span className="sw" style={{background: TYPE_COLOR.sfx}}>
          <Ic n="AudioWaveform" s={14} />
        </span>
        Tiếng hiệu ứng
        <div className="grow" />
        <button className="danger" title="Gỡ tiếng này (Delete)" onClick={delSel}>
          <Ic n="Trash2" />
        </button>
      </h3>
      {!solo && (
        <p className="hint">
          Gắn với khối <b>{TYPE_NAME[e.type] || e.type}: {elLabel(e)}</b> —{' '}
          <button className="link" onClick={() => setSel({kind: 'el', i})}>mở khối</button>
        </p>
      )}
      <Fld label="Âm thanh">
        <SfxSel ctx={ctx} value={e.sfx || ''} onChange={(v: string) => { if (!v) return delSel(); setEl(i, {sfx: v}); playSfx(v); }} />
      </Fld>
      <Fld label="Kêu lúc (giây trên video)">
        <div className="row">
          <Num value={L.r2(at)} step={0.05} onChange={setAt} />
          <button title="= vạch đỏ" onClick={() => setAt(t)}>
            <Ic n="Crosshair" />
          </button>
        </div>
      </Fld>
      {!solo && (e.sfxOff || 0) !== 0 && (
        <p className="hint">
          Lệch {e.sfxOff > 0 ? '+' : ''}{e.sfxOff}s so với lúc khối hiện ({fmt(e.start)}).{' '}
          <button className="link" onClick={() => setEl(i, {sfxOff: undefined})}>Về đúng lúc hiện</button>
        </p>
      )}
      <Fld label="Âm lượng">
        <Slide value={Math.round((e.sfxVolume ?? plan.sfxVolume ?? 0.35) * 100)} min={0} max={150} step={5} onChange={(x: number) => setEl(i, {sfxVolume: x / 100}, 'sfxv' + i)} show={(x: number) => x + '%'} />
      </Fld>
      <div className="row">
        <button onClick={() => playSfx(e.sfx, e.sfxVolume ?? 0.8)}>
          <Ic n="Volume2" /> Nghe tiếng
        </button>
        <button onClick={() => previewRange(at - 1, at + 1.2)}>
          <Ic n="Play" /> Xem đoạn này
        </button>
      </div>
      <p className="hint">Kéo nốt ♪ trên track "SFX" để dời (tự hít vào mốc gần, giữ Alt để tự do). Nút + (đi theo vạch đỏ) thêm tiếng mới tại vạch đỏ.</p>
    </aside>
  );
}
/** chọn tiếng cho 1 điểm nối (dùng ở bảng đoạn video và bảng tiếng điểm nối) */
function JoinSfxBox({ctx, q}: any) {
  const {plan, props, setP} = ctx;
  const j = joinSounds(props)[q];
  if (!j) return null;
  const map = plan.joinSfxMap || {};
  const k = Object.keys(map).find((x) => {
    const [u, v] = x.split('>').map(Number);
    const [a, b] = j.key.split('>').map(Number);
    return Math.abs(u - a) < 0.02 && Math.abs(v - b) < 0.02;
  });
  const set = (v: string | undefined) => {
    const m = {...map};
    if (k) delete m[k];
    if (v !== undefined) m[j.key] = v;
    setP({joinSfxMap: Object.keys(m).length ? m : undefined});
    if (v) playSfx(v);
  };
  return (
    <Fld label={`Tiếng ở điểm nối ${q + 1}${k === undefined ? ` (mặc định: ${j.d || 'không'})` : ''}`}>
      <SfxSel ctx={ctx} value={j.s} onChange={(v: string) => set(v)} />
      {k !== undefined && (
        <button className="link" onClick={() => set(undefined)}>
          Về mặc định ({j.d || 'không có tiếng'})
        </button>
      )}
    </Fld>
  );
}
function JoinSfxPanel({ctx, q}: any) {
  const {props, seek, setSel} = ctx;
  const j = joinSounds(props)[q];
  return (
    <aside className="right">
      <h3>
        <span className="sw" style={{background: TYPE_COLOR.sfx}}>
          <Ic n="AudioWaveform" s={14} />
        </span>
        Tiếng điểm nối {q + 1}
      </h3>
      <JoinSfxBox ctx={ctx} q={q} />
      <div className="row">
        <button onClick={() => j && ctx.previewRange(j.t - 1, j.t + 1)}>
          <Ic n="Play" /> Xem đoạn này
        </button>
        <button onClick={() => setSel({kind: 'seg', i: q})}>
          <Ic n="Film" /> Kiểu chuyển cảnh
        </button>
      </div>
      <p className="hint">Bật/tắt tiếng "vụt" cho mọi điểm nối ở tab Âm thanh. Ở đây đổi riêng điểm này (chọn "Không" để tắt).</p>
    </aside>
  );
}

/* ---- lật / cắt khung / đứng hình / phát ngược / xoá phông cho ảnh-video trám ---- */
const FLIPS: [string, string][] = [['', 'Không'], ['h', 'Lật ngang'], ['v', 'Lật dọc'], ['hv', 'Cả hai']];
/* ---- hộp CHỌN VÙNG HIỆN cho ảnh/video trám: khung 9:16 kéo trên ảnh gốc, kiểu vừa khung, hiệu ứng vào/ra ---- */
const openCrop = (cfg: any) => window.dispatchEvent(new CustomEvent('cropdlg', {detail: cfg}));
function CropHost({ctx}: any) {
  const [cfg, setCfg] = useState<any>(null);
  useEffect(() => {
    const h = (e: any) => setCfg(e.detail);
    window.addEventListener('cropdlg', h);
    return () => window.removeEventListener('cropdlg', h);
  }, []);
  return cfg ? <CropDialog key={cfg.src + (cfg.i ?? 'n')} ctx={ctx} cfg={cfg} onClose={() => setCfg(null)} /> : null;
}
function CropDialog({ctx, cfg, onClose}: any) {
  const {plan, setEl, addEl, say} = ctx;
  const el = cfg.i != null ? plan.elements[cfg.i] : null;
  const type = el?.type || cfg.type || cfg.add || 'broll';
  const st = (L.withStyle(plan, ctx.data).style || {}).broll || {};
  const [nat, setNat] = useState<{w: number; h: number} | null>(cfg.w && cfg.h ? {w: cfg.w, h: cfg.h} : null);
  const [cx, setCx] = useState<number>(el?.cropX ?? 0.5);
  const [cy, setCy] = useState<number>(el?.cropY ?? 0.5);
  const [cs, setCs] = useState<number>(el?.cropS ?? 1);
  const [fit, setFit] = useState<string>(el?.fit || 'cover');
  const [tin, setTin] = useState<string>(el?.transition || '');
  const [tout, setTout] = useState<string>(el?.exit || '');
  const [kb, setKb] = useState<boolean>(el ? el.kb !== false : true);
  const area = type === 'broll' ? el?.area || st.area || 'full' : 'full';
  let split = el?.split ?? st.split ?? 0.45;
  if (split > 1) split /= 100;
  const pl = el?.look || st.pip || 'card3d';
  const pipW = el?.w ?? (pl === 'round' ? 640 : pl === 'card3d' ? 880 : 860), pipPad = pl === 'polaroid' ? 44 : pl === 'card3d' ? 24 : pl === 'round' ? 20 : 16;
  const r = type === 'pip' ? (pipW - pipPad) / (el?.h ?? (pl === 'round' ? pipW - 20 : 560)) : type === 'card3d' ? 1 / (el?.ratio ?? 1.25) : area === 'full' ? 1080 / 1920 : 1080 / (1920 * Math.max(0.25, Math.min(0.7, split)));
  const vid = /\.(mp4|mov|webm|m4v)$/i.test(cfg.src);
  const a = nat ? nat.w / nat.h : 16 / 9;
  // khung nhìn được (tỉ lệ so với ảnh gốc)
  const fw0 = a > r ? r / a : 1, fh0 = a > r ? 1 : a / r;
  const fw = fw0 / cs, fh = fh0 / cs;
  const left = cx * (1 - fw), top = cy * (1 - fh);
  const box = useRef<HTMLDivElement>(null);
  const BW = a >= 1 ? 420 : Math.round(420 * a * 1.0), BH = Math.round(BW / a);
  const bw = Math.min(BW, Math.round(440 * a)), bh = Math.round(bw / a);
  const drag = (e: React.PointerEvent) => {
    e.preventDefault();
    const b = box.current!.getBoundingClientRect();
    const x0 = e.clientX, y0 = e.clientY, l0 = left, t0 = top;
    const mv = (ev: PointerEvent) => {
      const nl = Math.max(0, Math.min(1 - fw, l0 + (ev.clientX - x0) / b.width));
      const nt = Math.max(0, Math.min(1 - fh, t0 + (ev.clientY - y0) / b.height));
      setCx(1 - fw > 1e-3 ? nl / (1 - fw) : 0.5);
      setCy(1 - fh > 1e-3 ? nt / (1 - fh) : 0.5);
    };
    const up = () => { window.removeEventListener('pointermove', mv); window.removeEventListener('pointerup', up); };
    window.addEventListener('pointermove', mv);
    window.addEventListener('pointerup', up);
  };
  const ok = () => {
    const v: any = {cropX: Math.abs(cx - 0.5) < 0.005 ? undefined : L.r2(cx), cropY: Math.abs(cy - 0.5) < 0.005 ? undefined : L.r2(cy), cropS: cs > 1.001 ? L.r2(cs) : undefined, fit: fit === 'cover' ? undefined : fit};
    if (type === 'broll') Object.assign(v, {transition: tin || undefined, exit: tout || undefined});
    if (type === 'broll' || type === 'pip') v.kb = kb ? undefined : false;
    if (cfg.add) addEl(cfg.add, {src: cfg.src, ...v});
    else setEl(cfg.i, v);
    say(cfg.add ? 'Đã thêm cảnh trám' : 'Đã cập nhật vùng hiện');
    onClose();
  };
  const url = fileUrl(cfg.src);
  const media = vid
    ? <video src={url} muted loop autoPlay playsInline onLoadedMetadata={(e) => !nat && setNat({w: e.currentTarget.videoWidth, h: e.currentTarget.videoHeight})} style={{width: '100%', height: '100%', display: 'block'}} />
    : <img src={url} onLoad={(e) => !nat && setNat({w: e.currentTarget.naturalWidth, h: e.currentTarget.naturalHeight})} style={{width: '100%', height: '100%', display: 'block'}} />;
  return (
    <div className="kbhelp" onClick={onClose}>
      <div className="box cropbox" onClick={(e) => e.stopPropagation()}>
        <div className="row" style={{alignItems: 'center', marginBottom: 10}}><b style={{flex: 1, fontSize: 16}}>✂ Chọn vùng hiện {type === 'broll' ? '· cảnh trám' : type === 'card3d' ? '· ảnh 3D' : type === 'pip' ? '· khung nổi' : ''}</b><button onClick={onClose}><Ic n="X" /></button></div>
        <div className="row" style={{gap: 18, alignItems: 'flex-start', flexWrap: 'wrap'}}>
          <div>
            <div ref={box} className="cropsrc" style={{width: bw, height: bh}}>
              {media}
              {fit === 'cover' && (
                <>
                  <div className="cropdim" style={{clipPath: `polygon(0 0, 100% 0, 100% 100%, 0 100%, 0 ${top * 100}%, ${left * 100}% ${top * 100}%, ${left * 100}% ${(top + fh) * 100}%, ${(left + fw) * 100}% ${(top + fh) * 100}%, ${(left + fw) * 100}% ${top * 100}%, 0 ${top * 100}%)`}} />
                  <div className="cropfr" style={{left: `${left * 100}%`, top: `${top * 100}%`, width: `${fw * 100}%`, height: `${fh * 100}%`}} onPointerDown={drag}><span>Kéo để chọn phần hiện</span></div>
                </>
              )}
            </div>
            <p className="hint" style={{marginTop: 6}}>{nat ? `Gốc ${nat.w}×${nat.h}` : ''}{fit === 'cover' ? ' · khung sáng = phần hiện trong video' : ''}</p>
          </div>
          <div style={{flex: 1, minWidth: 240}}>
            <Fld label="Kiểu khung">
              <div className="seg3" style={{flexWrap: 'wrap'}}>
                <button className={fit === 'cover' ? 'on' : ''} onClick={() => setFit('cover')}>Phủ kín (cắt)</button>
                <button className={fit === 'blur' ? 'on' : ''} onClick={() => setFit('blur')}>Vừa khung · nền mờ</button>
                <button className={fit === 'contain' ? 'on' : ''} onClick={() => setFit('contain')}>Vừa khung · nền đen</button>
              </div>
            </Fld>
            {fit === 'cover' && (
              <Fld label="Phóng to phần chọn">
                <Slide value={Math.round(cs * 100)} min={100} max={300} step={5} onChange={(x: number) => setCs(x / 100)} show={(x: number) => x + '%'} />
              </Fld>
            )}
            {fit === 'cover' && <button onClick={() => { setCx(0.5); setCy(0.5); setCs(1); }}><Ic n="Crosshair" /> Về giữa</button>}
            {type === 'broll' && (
              <>
                <Fld label="Hiệu ứng vào"><Sel value={tin} onChange={setTin} opts={L.BROLL_IN} /></Fld>
                <Fld label="Hiệu ứng ra"><Sel value={tout} onChange={setTout} opts={L.BROLL_OUT} /></Fld>
              </>
            )}
            {(type === 'broll' || type === 'pip') && <label className="chk"><input type="checkbox" checked={kb} onChange={(e) => setKb(e.target.checked)} /> Zoom chậm (Ken Burns) cho sống động</label>}
            <div className="row" style={{justifyContent: 'flex-end', gap: 8, marginTop: 16}}>
              <button onClick={onClose}>Huỷ</button>
              <button className="pri" onClick={ok}>{cfg.add ? 'Thêm vào video' : 'Áp dụng'}</button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
function MediaXfBox({ctx, el, i}: any) {
  const {setEl, say, reloadAssets} = ctx;
  const [busy, setBusy] = useState('');
  const [col, setCol] = useState(el.keyColor || '#00FF00');
  const [sim, setSim] = useState(el.keySim ?? 18);
  const isVid = /\.(mp4|mov|webm|m4v)$/i.test(el.src || '');
  const proc = async (op: string, extra: any = {}) => {
    setBusy(op);
    try {
      const base = el.srcOrig || el.src;
      const src = op === 'key' && el.reverse ? el.src : op === 'reverse' && el.keyColor ? el.src : base;
      const r = await api(`/api/video/${ENC}/process`, {op, src, ...extra});
      await reloadAssets();
      return r.path;
    } catch (e: any) {
      say(e.message);
    } finally {
      setBusy('');
    }
  };
  return (
    <div className="card">
      <div className="ctitle"><Ic n="Crop" s={14} /> Lật · cắt khung · đứng hình</div>
      {(el.type === 'broll' || el.type === 'card3d' || el.type === 'pip') && el.src && (
        <button className="ccbig" style={{whiteSpace: 'normal', textAlign: 'left', lineHeight: 1.35}} onClick={() => openCrop({i, src: el.src})}><Ic n="Crop" /> {el.type === 'broll' ? 'Chọn vùng hiện · kiểu khung · chuyển cảnh…' : 'Chọn phần ảnh hiện trong khung (vị trí, phóng to)…'}</button>
      )}
      {(el.type === 'pip' || el.type === 'broll' || el.type === 'card3d') && <p className="hint">💡 <b>Bấm đúp</b> vào ảnh trên khung hình để chỉnh ảnh bên trong ngay tại chỗ: kéo để dời, cuộn chuột để phóng to / nhỏ.</p>}
      {el.type === 'pip' && <p className="hint">Đổi cỡ khung tự do: kéo 4 thanh ở giữa các cạnh khung trên khung hình (hoặc chỉnh Bề rộng / Chiều cao ở mục Vị trí & kích thước).</p>}
      <div className="seg3">
        {FLIPS.map(([k, l]) => (
          <button key={k || 'n'} className={(el.flip || '') === k ? 'on' : ''} onClick={() => setEl(i, {flip: k || undefined})}>{l}</button>
        ))}
      </div>
      <Fld label="Xoay ảnh bên trong khung">
        <div className="row" style={{gap: 6, alignItems: 'center'}}>
          <button title="Xoay trái 90°" onClick={() => setEl(i, {rotIn: ((((el.rotIn || 0) - 90) % 360) + 360) % 360 || undefined})}><Ic n="RotateCcw" /></button>
          <Slide value={(((el.rotIn || 0) + 180) % 360) - 180} min={-180} max={180} step={1} onChange={(x: number) => setEl(i, {rotIn: ((x % 360) + 360) % 360 || undefined}, 'rotin' + i)} show={(x: number) => x + '°'} />
          <button title="Xoay phải 90°" onClick={() => setEl(i, {rotIn: ((el.rotIn || 0) + 90) % 360 || undefined})}><Ic n="RotateCw" /></button>
        </div>
      </Fld>
      <Fld label="Cắt khung (phóng to phần muốn giữ)">
        <Slide value={Math.round((el.cropS ?? 1) * 100)} min={100} max={300} step={5} onChange={(x: number) => setEl(i, {cropS: x === 100 ? undefined : x / 100}, 'crop' + i)} show={(x: number) => x + '%'} />
      </Fld>
      {(el.cropS ?? 1) > 1 && (
        <div className="row2">
          <Fld label="Giữ phần — ngang"><Slide value={Math.round((el.cropX ?? 0.5) * 100)} min={0} max={100} onChange={(x: number) => setEl(i, {cropX: x / 100}, 'cx' + i)} show={(x: number) => x + '%'} /></Fld>
          <Fld label="Giữ phần — dọc"><Slide value={Math.round((el.cropY ?? 0.5) * 100)} min={0} max={100} onChange={(x: number) => setEl(i, {cropY: x / 100}, 'cy' + i)} show={(x: number) => x + '%'} /></Fld>
        </div>
      )}
      {isVid && (
        <label className="chk"><input type="checkbox" checked={!!el.freeze} onChange={(e) => setEl(i, {freeze: e.target.checked || undefined})} /> Đứng hình (dừng ở khung đầu)</label>
      )}
      {el.type === 'broll' && (
        <label className="chk"><input type="checkbox" checked={el.kb === false} onChange={(e) => setEl(i, {kb: e.target.checked ? false : undefined})} /> Tắt zoom chậm (giữ khung đứng yên)</label>
      )}
      {isVid && (
        <div className="row">
          {el.reverse ? (
            <button onClick={() => setEl(i, {src: el.srcOrig, srcOrig: undefined, reverse: undefined, keyColor: undefined, keySim: undefined})}><Ic n="Undo2" /> Bỏ phát ngược</button>
          ) : (
            <button disabled={!!busy} onClick={async () => { const pth = await proc('reverse'); if (pth) { setEl(i, {src: pth, srcOrig: el.srcOrig || el.src, reverse: true}); say('Đã tạo bản phát ngược (tối đa 60 giây đầu)'); } }}>
              <Ic n="History" /> {busy === 'reverse' ? 'Đang xử lý…' : 'Phát ngược'}
            </button>
          )}
        </div>
      )}
      {(!isVid || el.parallax) && el.src && (
        <>
          <h4>Ảnh tĩnh → video 2.5D (chiều sâu, vật gần trôi nhanh hơn nền)</h4>
          {el.parallax ? (
            <button onClick={() => setEl(i, {src: el.srcOrig, srcOrig: undefined, parallax: undefined})}><Ic n="Undo2" /> Bỏ 2.5D (về ảnh gốc)</button>
          ) : (
            <div className="row" style={{flexWrap: 'wrap', gap: 6}}>
              {([['dolly', 'Tiến vào'], ['orbit', 'Bay vòng'], ['pan', 'Lia ngang'], ['rise', 'Nâng lên'], ['zoomout', 'Lùi ra']] as [string, string][]).map(([m, l]) => (
                <button key={m} disabled={!!busy} onClick={async () => {
                  say('Đang dựng 2.5D (ước lượng độ sâu, vài giây)…');
                  const pth = await proc('parallax', {move: m, dur: Math.max(2, Math.min(10, (el.end - el.start) + 0.5))});
                  if (pth) { setEl(i, {src: pth, srcOrig: el.srcOrig || el.src, parallax: m, from: 0}); say('Đã tạo video 2.5D — ' + l); }
                }}>
                  <Ic n="Layers3" /> {busy === 'parallax' ? '…' : l}
                </button>
              ))}
            </div>
          )}
        </>
      )}
      <h4>Xoá phông (phông xanh / màu)</h4>
      <div className="row">
        <input type="color" value={col} onChange={(e) => setCol(e.target.value.toUpperCase())} title="Màu phông cần xoá" />
        <Slide value={sim} min={2} max={50} onChange={setSim} show={(x: number) => 'nhạy ' + x} />
      </div>
      <div className="row">
        <button disabled={!!busy} onClick={async () => { const pth = await proc('key', {color: col, sim: sim / 100}); if (pth) { setEl(i, {src: pth, srcOrig: el.srcOrig || el.src, keyColor: col, keySim: sim}); say('Đã xoá phông — chỉnh độ nhạy rồi bấm lại nếu còn viền'); } }}>
          <Ic n="Eraser" /> {busy === 'key' ? 'Đang xử lý…' : el.keyColor ? 'Xoá phông lại' : 'Xoá phông'}
        </button>
        {el.keyColor && <button onClick={() => setEl(i, {src: el.srcOrig, srcOrig: undefined, keyColor: undefined, keySim: undefined, reverse: undefined})}>Bỏ</button>}
      </div>
      <p className="hint">Phát ngược và xoá phông tạo bản sao trong assets/_xu-ly (file gốc giữ nguyên). Video dài xử lý mất vài chục giây.</p>
    </div>
  );
}
/* ---- khung hình video chính (cả video / riêng đoạn): kích thước, dời, xoay, cắt mép, bo góc, lật, nền + đóng băng hình ---- */
function SegXfBox({ctx, a}: any) {
  const {plan, commit, xfScope, setXfScope} = ctx;
  const scope = xfScope || 'all';
  const v = L.xfGet(plan, scope, a);
  const set = (patch: any, key?: string) => commit((p: any) => L.xfSet(p, scope, a, patch), key);
  const c: number[] = v.crop || [0, 0, 0, 0];
  const setC = (j: number, x: number) => {
    const n = [...c];
    n[j] = x;
    set({crop: n}, 'xfc' + j + scope + a);
  };
  const segHas = Object.keys(L.xfGet(plan, 'seg', a)).length > 0;
  const bg = plan.mainXf?.bg || 'black';
  return (
    <div className="card">
      <div className="ctitle"><Ic n="Crop" s={14} /> Khung hình video chính</div>
      <div className="seg3">
        <button className={scope === 'all' ? 'on' : ''} onClick={() => setXfScope('all')}>Cả video</button>
        <button className={scope === 'seg' ? 'on' : ''} onClick={() => setXfScope('seg')}>Chỉ đoạn này{segHas ? ' •' : ''}</button>
      </div>
      <p className="hint">Hoặc kéo thẳng video trên khung hình để di chuyển, kéo 4 góc để đổi cỡ (khi đang chọn đoạn video).</p>
      <Fld label="Kích thước">
        <Slide value={Math.round((v.s ?? 1) * 100)} min={20} max={300} step={1} onChange={(x: number) => set({s: x / 100}, 'xfs' + scope + a)} show={(x: number) => x + '%'} />
      </Fld>
      <div className="row2">
        <Fld label="Dời ngang"><Slide value={Math.round(v.dx || 0)} min={-1080} max={1080} onChange={(x: number) => set({dx: x}, 'xfx' + scope + a)} show={(x: number) => x + 'px'} /></Fld>
        <Fld label="Dời dọc"><Slide value={Math.round(v.dy || 0)} min={-1920} max={1920} onChange={(x: number) => set({dy: x}, 'xfy' + scope + a)} show={(x: number) => x + 'px'} /></Fld>
      </div>
      <Fld label="Xoay"><Slide value={Math.round(v.rot || 0)} min={-180} max={180} onChange={(x: number) => set({rot: x}, 'xfr' + scope + a)} show={(x: number) => x + '°'} /></Fld>
      <h4>Cắt mép (crop)</h4>
      <div className="row2">
        <Fld label="Trên"><Slide value={c[0] || 0} min={0} max={45} onChange={(x: number) => setC(0, x)} show={(x: number) => x + '%'} /></Fld>
        <Fld label="Dưới"><Slide value={c[2] || 0} min={0} max={45} onChange={(x: number) => setC(2, x)} show={(x: number) => x + '%'} /></Fld>
      </div>
      <div className="row2">
        <Fld label="Trái"><Slide value={c[3] || 0} min={0} max={45} onChange={(x: number) => setC(3, x)} show={(x: number) => x + '%'} /></Fld>
        <Fld label="Phải"><Slide value={c[1] || 0} min={0} max={45} onChange={(x: number) => setC(1, x)} show={(x: number) => x + '%'} /></Fld>
      </div>
      <Fld label="Bo góc"><Slide value={v.round || 0} min={0} max={160} onChange={(x: number) => set({round: x}, 'xfo' + scope + a)} show={(x: number) => x + 'px'} /></Fld>
      <Fld label="Lật">
        <div className="seg3">
          {FLIPS.map(([f, l]) => (
            <button key={f || 'n'} className={(v.flip || '') === f ? 'on' : ''} onClick={() => set({flip: f || undefined})}>{l}</button>
          ))}
        </div>
      </Fld>
      <Fld label="Nền lộ ra khi thu nhỏ / dời (cả video)">
        <div className="row">
          <Sel value={bg.startsWith('#') ? 'color' : bg} onChange={(x: string) => commit((p: any) => L.xfSet(p, 'all', a, {bg: x === 'color' ? '#111827' : x}))} opts={[['black', 'Đen'], ['blur', 'Mờ từ chính video'], ['color', 'Một màu']]} />
          {bg.startsWith('#') && <input type="color" value={bg} onChange={(e) => commit((p: any) => L.xfSet(p, 'all', a, {bg: e.target.value.toUpperCase()}), 'xfbg')} />}
        </div>
      </Fld>
      <div className="row">
        <button onClick={() => commit((p: any) => (scope === 'all' ? {...p, mainXf: p.mainXf?.bg ? {bg: p.mainXf.bg} : undefined} : L.xfSet({...p, segXf: Object.fromEntries(Object.entries(p.segXf || {}).filter(([k]) => Math.abs(+k - a) >= 0.006))}, 'seg', a, {})))}>
          <Ic n="RotateCcw" /> Đặt lại {scope === 'all' ? 'cả video' : 'đoạn này'}
        </button>
      </div>
      <button onClick={() => freezeAt(ctx)}><Ic n="Snowflake" /> Đóng băng hình tại vạch đỏ (2 giây)</button>
      <p className="hint">"Chỉ đoạn này" ghi đè lên "Cả video" cho riêng đoạn đang chọn. Đóng băng: hình dừng ở khung tại vạch đỏ 2 giây (tiếng vẫn chạy).</p>
    </div>
  );
}
async function freezeAt(ctx: any) {
  const {plan, t, dur0, addEl, say, reloadAssets, total} = ctx;
  try {
    const r = await api(`/api/video/${ENC}/process`, {op: 'still', t: L.outToSrc(plan, t, dur0)});
    await reloadAssets();
    const i = addEl('broll', {src: r.path, label: '', transition: 'cut', exit: 'cut', kb: false, sfx: undefined, end: L.r2(Math.min(total, t + 2))}, t);
    ctx.setSel({kind: 'el', i});
    say('Đã đóng băng hình 2 giây tại vạch đỏ');
  } catch (e: any) {
    say(e.message);
  }
}

/* ---- BẢN ĐỒ: địa điểm, đường đi, kiểu ---- */
/** lấy toạ độ từ link Google Maps (…/@21.03,105.85,15z hoặc !3d21.03!4d105.85) hoặc "21.03, 105.85" */
const parseLatLng = (s: string): [number, number] | null => {
  const m = /!3d(-?\d+(?:\.\d+)?)!4d(-?\d+(?:\.\d+)?)/.exec(s) || /@(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)/.exec(s) || /(?:q=|ll=|^\s*)(-?\d{1,2}\.\d+)\s*,\s*(-?\d{1,3}\.\d+)/.exec(s);
  return m ? [+m[2], +m[1]] : null; // [lng, lat]
};
/** VÒNG QUAY: chọn ảnh / video của dự án cho vòng quanh người + chỉnh cỡ, tốc độ */
function OrbitBox({ctx, el, i}: any) {
  const {setEl} = ctx;
  const items: any[] = (el.items || []).map((x: any) => (typeof x === 'string' ? {src: x} : x));
  const media = (ctx.data.assets || []).filter((a: any) => a.kind === 'image' || a.kind === 'video');
  const has = (p: string) => items.some((x) => x.src === p);
  const toggle = (p: string) => setEl(i, {items: has(p) ? items.filter((x) => x.src !== p) : [...items, {src: p}]});
  const num = (k: string, v: number) => setEl(i, {[k]: v}, 'orb' + k + i);
  return (
    <div className="card">
      <div className="ctitle"><Ic n="Orbit" s={14} /> Ảnh / video quay quanh người ({items.length})</div>
      <p className="hint">Nửa vòng phía sau tự nằm SAU người (máy tự tách người khi xuất). Tâm vòng tự theo mặt người nói nếu không chỉnh.</p>
      <div className="orbgrid">
        {media.map((a: any) => (
          <button key={a.path} className={'orbit-it' + (has(a.path) ? ' on' : '')} onClick={() => toggle(a.path)} title={a.path}>
            {a.kind === 'image' ? <img src={fileUrl(a.path)} /> : <video src={fileUrl(a.path)} muted preload="metadata" />}
            {has(a.path) && <b>{items.findIndex((x) => x.src === a.path) + 1}</b>}
          </button>
        ))}
        {!media.length && <small>Chưa có ảnh / video trong dự án — thêm ở tab Nguồn.</small>}
      </div>
      <div className="row2">
        <Fld label="Giây / 1 vòng"><Num value={el.period ?? 9} step={0.5} min={1.5} onChange={(v: number) => num('period', v)} /></Fld>
        <Fld label="Chiều quay"><Sel value={String(el.dir === -1 ? -1 : 1)} onChange={(v: string) => setEl(i, {dir: v === '-1' ? -1 : undefined})} opts={[['1', 'Trái → phải'], ['-1', 'Phải → trái']]} /></Fld>
      </div>
      <div className="row2">
        <Fld label="Rộng vòng (px)"><Num value={el.rx ?? 430} step={10} onChange={(v: number) => num('rx', v)} /></Fld>
        <Fld label="Độ nghiêng (px)"><Num value={el.ry ?? 80} step={5} onChange={(v: number) => num('ry', v)} /></Fld>
      </div>
      <div className="row2">
        <Fld label="Thẻ rộng"><Num value={el.cardW ?? 230} step={10} onChange={(v: number) => num('cardW', v)} /></Fld>
        <Fld label="Thẻ cao"><Num value={el.cardH ?? 330} step={10} onChange={(v: number) => num('cardH', v)} /></Fld>
      </div>
      <div className="row2">
        <Fld label="Tâm dọc (px, trống = theo mặt)"><input type="number" value={el.cy ?? ''} placeholder="tự động" onChange={(e) => setEl(i, {cy: e.target.value === '' ? undefined : +e.target.value})} /></Fld>
        <Fld label="Tâm ngang (0–1)"><input type="number" step={0.01} value={el.cx ?? ''} placeholder="tự động" onChange={(e) => setEl(i, {cx: e.target.value === '' ? undefined : +e.target.value})} /></Fld>
      </div>
      <div className="row2">
        <Fld label="Kiểu thẻ"><Sel value={el.look || 'glass'} onChange={(v: string) => setEl(i, {look: v})} opts={[['glass', 'Kính bóng'], ['clean', 'Trơn'], ['white', 'Viền trắng']]} /></Fld>
        <label className="chk"><input type="checkbox" checked={el.behind !== false} onChange={(e) => setEl(i, {behind: e.target.checked ? undefined : false})} /> Nửa sau nằm sau người</label>
      </div>
    </div>
  );
}

/** ẢNH BAY 3D (Three.js): chọn ảnh, chú thích, ảnh phóng ra trước mặt (hero) */
function Photo3DBox({ctx, el, i}: any) {
  const {setEl} = ctx;
  const items: any[] = (el.items || []).map((x: any) => (typeof x === 'string' ? {src: x} : x));
  const media = (ctx.data.assets || []).filter((a: any) => a.kind === 'image');
  const has = (p: string) => items.some((x) => x.src === p);
  const toggle = (p: string) => setEl(i, {items: has(p) ? items.filter((x) => x.src !== p) : [...items, {src: p}]});
  const setIt = (k: number, v: any) => setEl(i, {items: items.map((x, j) => (j === k ? {...x, ...v} : x))}, 'p3d' + k + i);
  const hero: any[] = el.hero || [];
  const setH = (k: number, v: any) => setEl(i, {hero: hero.map((h, j) => (j === k ? {...h, ...v} : h))}, 'p3dh' + k + i);
  const num = (k: string, v: number) => setEl(i, {[k]: v}, 'p3' + k + i);
  return (
    <div className="card">
      <div className="ctitle"><Ic n="GalleryHorizontalEnd" s={14} /> Ảnh bay 3D ({items.length})</div>
      <p className="hint">Ảnh bay vào, xoay vòng quanh người (nửa sau tự nằm SAU người khi xuất), cuối khối bay ra. Chỉ dùng ảnh. Tâm vòng tự theo mặt người nói nếu không chỉnh.</p>
      <div className="orbgrid">
        {media.map((a: any) => (
          <button key={a.path} className={'orbit-it' + (has(a.path) ? ' on' : '')} onClick={() => toggle(a.path)} title={a.path}>
            <img src={fileUrl(a.path)} />
            {has(a.path) && <b>{items.findIndex((x) => x.src === a.path) + 1}</b>}
          </button>
        ))}
        {!media.length && <small>Chưa có ảnh trong dự án — thêm ở tab Nguồn.</small>}
      </div>
      {(el.look || 'polaroid') === 'polaroid' && items.map((it, k) => (
        <Fld key={k} label={'Chú thích ảnh ' + (k + 1)}><input value={it.caption || ''} placeholder="(trống)" onChange={(e) => setIt(k, {caption: e.target.value || undefined})} /></Fld>
      ))}
      <div className="row2">
        <Fld label="Kiểu ảnh"><Sel value={el.look || 'polaroid'} onChange={(v: string) => setEl(i, {look: v})} opts={L.P3D_LOOKS} /></Fld>
        <Fld label="Kiểu xếp"><Sel value={el.layout || 'ring'} onChange={(v: string) => setEl(i, {layout: v === 'ring' ? undefined : v, ...(v !== 'ring' ? {behind: false} : {})})} opts={L.P3D_LAYOUTS} /></Fld>
        <Fld label="Giây / 1 vòng"><Num value={el.period ?? 7} step={0.5} min={1.5} onChange={(v: number) => num('period', v)} /></Fld>
      </div>
      <div className="row2">
        <Fld label="Bán kính vòng (px)"><Num value={el.rx ?? 380} step={10} onChange={(v: number) => num('rx', v)} /></Fld>
        <Fld label="Nghiêng vòng (độ)"><Num value={el.tilt ?? 18} step={2} onChange={(v: number) => num('tilt', v)} /></Fld>
      </div>
      <div className="row2">
        <Fld label="Ảnh rộng (px)"><Num value={el.cardW ?? 250} step={10} onChange={(v: number) => num('cardW', v)} /></Fld>
        <Fld label="Chiều quay"><Sel value={String(el.dir === -1 ? -1 : 1)} onChange={(v: string) => setEl(i, {dir: v === '-1' ? -1 : undefined})} opts={[['1', 'Trái → phải'], ['-1', 'Phải → trái']]} /></Fld>
      </div>
      <div className="row2">
        <Fld label="Tâm dọc (px, trống = theo mặt)"><input type="number" value={el.cy ?? ''} placeholder="tự động" onChange={(e) => setEl(i, {cy: e.target.value === '' ? undefined : +e.target.value})} /></Fld>
        <Fld label="Tâm ngang (0–1)"><input type="number" step={0.01} value={el.cx ?? ''} placeholder="tự động" onChange={(e) => setEl(i, {cx: e.target.value === '' ? undefined : +e.target.value})} /></Fld>
      </div>
      <div className="ctitle" style={{marginTop: 8}}>Phóng ảnh ra trước mặt</div>
      <p className="hint">Chọn ảnh và giây (tính từ lúc khối hiện) — đặt đúng lúc người nói nhắc tới căn / phòng đó.</p>
      {hero.map((h, k) => (
        <div className="row2" key={k}>
          <Fld label="Ảnh số"><Num value={(h.i ?? 0) + 1} step={1} min={1} onChange={(v: number) => setH(k, {i: Math.max(0, Math.round(v) - 1)})} /></Fld>
          <Fld label="Lúc (giây)"><Num value={h.at ?? 2} step={0.1} onChange={(v: number) => setH(k, {at: v})} /></Fld>
          <Fld label="Giữ (giây)"><Num value={h.hold ?? 1.5} step={0.1} onChange={(v: number) => setH(k, {hold: v})} /></Fld>
          <button title="Bỏ" onClick={() => setEl(i, {hero: hero.filter((_, j) => j !== k)})}><Ic n="X" /></button>
        </div>
      ))}
      <button onClick={() => setEl(i, {hero: [...hero, {i: 0, at: Math.min(2, Math.max(0.5, (el.end - el.start) / 2)), hold: 1.5}]})}><Ic n="Plus" /> Thêm lần phóng ảnh</button>
      <div className="row2">
        <label className="chk"><input type="checkbox" checked={el.behind !== false} onChange={(e) => setEl(i, {behind: e.target.checked ? undefined : false})} /> Nửa sau nằm sau người</label>
        <label className="chk"><input type="checkbox" checked={el.flyIn !== false} onChange={(e) => setEl(i, {flyIn: e.target.checked ? undefined : false})} /> Bay vào lúc đầu</label>
      </div>
    </div>
  );
}

/** THIẾT KẾ KHUNG màn hình 3D: ghi đè từng thông số của kiểu dựng sẵn (hoặc tự thiết kế từ đầu) */
function FrameDesign({el, set, setPS, setAll}: any) {
  const fr = el.frame || {};
  const ps = el.pageStyle || {};
  const [raw, setRaw] = useState('');
  const sub = (k: string, kk: string, v: any) => set(k, {...(fr[k] || {}), [kk]: v});
  const num = (label: string, val: any, on: (v: number) => void, step = 1, ph = 'theo kiểu') => (
    <Fld label={label}><input type="number" step={step} value={val ?? ''} placeholder={ph} onChange={(e) => on(e.target.value === '' ? undefined : +e.target.value)} /></Fld>
  );
  const col = (label: string, val: any, on: (v: string) => void) => (
    <Fld label={label}><div className="row" style={{gap: 4}}><input type="color" value={val || '#ffffff'} onChange={(e) => on(e.target.value)} />{val && <button onClick={() => on(undefined as any)} title="Theo kiểu"><Ic n="X" /></button>}</div></Fld>
  );
  return (
    <details className="card" style={{marginTop: 8}}>
      <summary className="ctitle">Thiết kế khung (ghi đè kiểu đang chọn)</summary>
      <div className="row2">{num('Độ cong (độ)', fr.curve, (v) => set('curve', v), 5)}{num('Bo góc (0–0.5)', fr.corner, (v) => set('corner', v), 0.01)}</div>
      <div className="row2">{num('Viền khung (px, 0 = không)', fr.bezel?.w, (v) => sub('bezel', 'w', v))}{num('Độ dày khung (px)', fr.bezel?.depth, (v) => sub('bezel', 'depth', v))}</div>
      <div className="row2">{col('Màu khung', fr.bezel?.color, (v) => sub('bezel', 'color', v))}{num('Kim loại (0–1)', fr.bezel?.metal, (v) => sub('bezel', 'metal', v), 0.1)}</div>
      <div className="row2">{col('Viền phát sáng', fr.glow?.color, (v) => set('glow', v ? {...(fr.glow || {}), color: v, width: fr.glow?.width ?? 3} : undefined))}{num('Nét phát sáng (px)', fr.glow?.width, (v) => sub('glow', 'width', v))}</div>
      <div className="row2">{col('Ống neon', fr.neon?.color, (v) => set('neon', v ? {...(fr.neon || {}), color: v} : undefined))}{col('Ống neon thứ 2', fr.neon?.color2, (v) => sub('neon', 'color2', v))}</div>
      <div className="row2">{col('Tấm nền', fr.plate?.color, (v) => sub('plate', 'color', v))}{num('Độ đặc tấm nền (0–1)', fr.plate?.opacity, (v) => sub('plate', 'opacity', v), 0.05)}</div>
      <div className="row2">{num('Vệt bóng kính (0–1)', fr.reflection, (v) => set('reflection', v), 0.1)}{num('Bóng đổ (0–1)', fr.shadow, (v) => set('shadow', v), 0.1)}</div>
      <div className="row2">
        <Fld label="Vạch trên màn"><Sel value={fr.scan ?? ''} onChange={(v: string) => set('scan', v || undefined)} opts={[['', 'Theo kiểu'], ['none', 'Không'], ['lines', 'Vạch quét'], ['led', 'Điểm LED'], ['grid', 'Lưới']]} /></Fld>
        <Fld label="Góc khung"><Sel value={fr.corners ?? ''} onChange={(v: string) => set('corners', v || undefined)} opts={[['', 'Theo kiểu'], ['none', 'Không'], ['bracket', 'Ngoặc góc HUD'], ['dot', 'Chấm góc']]} /></Fld>
      </div>
      <div className="row2">
        <Fld label="Chuyển trang"><Sel value={fr.transition ?? ''} onChange={(v: string) => set('transition', v || undefined)} opts={[['', 'Theo kiểu'], ['slide', 'Trượt ngang'], ['fade', 'Mờ dần'], ['flip', 'Lật dọc']]} /></Fld>
        {num('Vùng nội dung (0.8–1)', fr.inset, (v) => set('inset', v), 0.01)}
      </div>
      <div className="row" style={{gap: 10, flexWrap: 'wrap'}}>
        {([['notch', 'Tai thỏ'], ['buttons', 'Nút cạnh'], ['stand', 'Chân đế']] as [string, string][]).map(([k, l]) => (
          <label key={k} className="chk"><input type="checkbox" checked={!!fr[k]} onChange={(e) => set(k, e.target.checked || undefined)} /> {l}</label>
        ))}
        <label className="chk"><input type="checkbox" checked={!!fr.glow?.pulse} onChange={(e) => sub('glow', 'pulse', e.target.checked || undefined)} /> Viền thở sáng</label>
      </div>
      <div className="ctitle" style={{marginTop: 8}}>Kiểu trang chữ</div>
      <div className="row2">{col('Nền trang', typeof ps.bg === 'string' && ps.bg.startsWith('#') ? ps.bg : undefined, (v) => setPS('bg', v))}{col('Màu chữ', ps.ink, (v) => setPS('ink', v))}</div>
      <div className="row2">{col('Màu nhấn', ps.accent, (v) => setPS('accent', v))}
        <Fld label="Font"><Sel value={ps.font || ''} onChange={(v: string) => setPS('font', v || undefined)} opts={FONT_OPTS} /></Fld></div>
      <div className="row" style={{gap: 10}}>
        <label className="chk"><input type="checkbox" checked={ps.align === 'center'} onChange={(e) => setPS('align', e.target.checked ? 'center' : undefined)} /> Căn giữa</label>
        <label className="chk"><input type="checkbox" checked={!!ps.glow} onChange={(e) => setPS('glow', e.target.checked || undefined)} /> Chữ phát sáng (neon)</label>
        <label className="chk"><input type="checkbox" checked={ps.bg === 'none'} onChange={(e) => setPS('bg', e.target.checked ? 'none' : undefined)} /> Nền trong suốt</label>
      </div>
      <Fld label="Mã thiết kế khung (JSON — Claude ghi khi tự tạo kiểu)">
        <textarea rows={4} value={raw || JSON.stringify(fr)} onChange={(e) => setRaw(e.target.value)} onBlur={() => { try { if (raw) setAll(JSON.parse(raw)); setRaw(''); } catch { /* giữ chữ để sửa */ } }} />
      </Fld>
    </details>
  );
}

/** MÀN HÌNH 3D: các trang (ảnh / video / chữ), chuyển trang theo giờ hoặc theo cử chỉ vuốt tay */
function Screen3DBox({ctx, el, i}: any) {
  const {setEl} = ctx;
  const [busy, setBusy] = useState(false);
  const pages: any[] = el.pages || [];
  const media = (ctx.data.assets || []).filter((a: any) => a.kind === 'image' || a.kind === 'video');
  const setP = (k: number, v: any) => setEl(i, {pages: pages.map((x, j) => (j === k ? {...x, ...v} : x))}, 's3p' + k + i);
  const nH = Array.isArray(el.handPts) ? el.handPts.length : 0;
  const hand = async () => {
    setBusy(true);
    ctx.say('Đang dò bàn tay…');
    try {
      const r = await api(`/api/video/${ENC}/tay`, {plan: ctx.plan, i});
      setEl(i, {handPts: r.pts, swipes: r.swipes});
      ctx.say(`Thấy tay ở ${r.pts.length} mốc, ${r.swipes.length} lần vuốt — màn hình chuyển trang theo cử chỉ. Ctrl+Z để bỏ`);
    } catch (e: any) {
      ctx.say(e.message);
    }
    setBusy(false);
  };
  const mv = (k: number, d: number) => {
    const a = [...pages];
    const j = k + d;
    if (j < 0 || j >= a.length) return;
    [a[k], a[j]] = [a[j], a[k]];
    setEl(i, {pages: a});
  };
  return (
    <div className="card">
      <div className="ctitle"><Ic n="MonitorPlay" s={14} /> Các trang trên màn hình ({pages.length})</div>
      <p className="hint">Mỗi trang là 1 ảnh, 1 video hoặc 1 trang chữ. Không dò tay thì tự chuyển trang đều theo thời lượng khối.</p>
      {pages.map((pg, k) => (
        <div key={k} className="card" style={{padding: 8, marginBottom: 6}}>
          <div className="row2">
            <Fld label={'Trang ' + (k + 1)}>
              <Sel value={pg.src || ''} onChange={(v: string) => setP(k, v ? {src: v} : {src: undefined, title: pg.title || 'Tiêu đề'})} opts={[['', '✎ Trang chữ'], ...media.map((a: any) => [a.path, (a.kind === 'video' ? '🎬 ' : '🖼 ') + a.path.split('/').pop()])]} />
            </Fld>
            <div className="row" style={{gap: 4}}>
              <button onClick={() => mv(k, -1)} title="Lên"><Ic n="ArrowUp" /></button>
              <button onClick={() => mv(k, 1)} title="Xuống"><Ic n="ArrowDown" /></button>
              <button onClick={() => setEl(i, {pages: pages.filter((_, j) => j !== k)})} title="Bỏ"><Ic n="X" /></button>
            </div>
          </div>
          {!pg.src && (
            <>
              <Fld label="Tiêu đề"><input value={pg.title || ''} onChange={(e) => setP(k, {title: e.target.value})} /></Fld>
              <Fld label="Các dòng (Enter = dòng mới)"><textarea rows={3} value={pg.text || ''} onChange={(e) => setP(k, {text: e.target.value})} /></Fld>
              <Fld label="Dòng nhỏ cuối"><input value={pg.sub || ''} onChange={(e) => setP(k, {sub: e.target.value || undefined})} /></Fld>
            </>
          )}
          {pg.src && /\.(mp4|mov|m4v|webm|mkv)$/i.test(pg.src) && (
            <div className="row2">
              <Fld label="Lấy từ giây"><Num value={pg.from ?? 0} step={0.5} onChange={(v: number) => setP(k, {from: v})} /></Fld>
              <Fld label="Âm lượng (0 = tắt)"><Num value={pg.volume ?? 0} step={0.1} min={0} onChange={(v: number) => setP(k, {volume: v || undefined})} /></Fld>
            </div>
          )}
        </div>
      ))}
      <button onClick={() => setEl(i, {pages: [...pages, {title: 'Trang mới', text: ''}]})}><Ic n="Plus" /> Thêm trang</button>
      <FrameDesign el={el} set={(k: string, v: any) => setEl(i, {frame: {...(el.frame || {}), [k]: v}}, 'fr' + k + i)} setPS={(k: string, v: any) => setEl(i, {pageStyle: {...(el.pageStyle || {}), [k]: v}}, 'ps' + k + i)} setAll={(fr: any) => setEl(i, {frame: fr})} />
      <div className="ctitle" style={{marginTop: 8}}>Theo cử chỉ tay</div>
      <p className="hint">Dò bàn tay người nói: màn hình nghiêng theo tay, loé sáng chỗ ngón tay chạm, vuốt ngang để chuyển trang, bàn tay nằm đè lên kính (máy tự tách người khi xuất).</p>
      <div className="row" style={{gap: 6, flexWrap: 'wrap'}}>
        <button disabled={busy} onClick={hand}><Ic n="Hand" s={14} /> {busy ? 'Đang dò tay…' : nH ? 'Dò lại tay' : 'Dò cử chỉ tay'}</button>
        {nH > 0 && <button onClick={() => setEl(i, {handPts: undefined, swipes: undefined})}><Ic n="X" s={14} /> Bỏ theo tay</button>}
        {nH > 0 && <small className="hint" style={{margin: 0}}>{(el.swipes || []).length} lần vuốt</small>}
      </div>
      {nH > 0 && <label className="chk"><input type="checkbox" checked={el.handOver !== false} onChange={(e) => setEl(i, {handOver: e.target.checked ? undefined : false})} /> Bàn tay nằm đè lên kính</label>}
    </div>
  );
}

/** VẬT THỂ 3D trên mặt đất: ghim / nhà / bảng giá / mô hình .glb */
function Object3DBox({ctx, el, i}: any) {
  const {setEl} = ctx;
  const items: any[] = el.items && el.items.length ? el.items : [{kind: el.kind || 'pin', x: el.x ?? 540, y: el.y ?? 1150, size: el.size ?? 260}];
  const setIt = (k: number, v: any) => setEl(i, {items: items.map((x, j) => (j === k ? {...x, ...v} : x))}, 'o3d' + k + i);
  const glbs = (ctx.data.assets || []).filter((a: any) => /\.(glb|gltf)$/i.test(a.path));
  return (
    <div className="card">
      <div className="ctitle"><Ic n="MapPinned" s={14} /> Vật thể 3D ({items.length})</div>
      <p className="hint">X, Y = điểm vật chạm đất trên khung hình. Vật đang chuyển động trong clip → dùng "Bám vật thể" ở tab Cơ bản.</p>
      {items.map((it, k) => (
        <div key={k} className="card" style={{padding: 8, marginBottom: 6}}>
          <div className="row2">
            <Fld label={'Vật ' + (k + 1)}><Sel value={it.kind || 'pin'} onChange={(v: string) => setIt(k, {kind: v})} opts={L.O3D_KINDS} /></Fld>
            <Fld label="Cao (px)"><Num value={it.size ?? 260} step={10} onChange={(v: number) => setIt(k, {size: v})} /></Fld>
          </div>
          <div className="row2">
            <Fld label="X (px)"><Num value={it.x ?? 540} step={10} onChange={(v: number) => setIt(k, {x: v})} /></Fld>
            <Fld label="Y (px)"><Num value={it.y ?? 1150} step={10} onChange={(v: number) => setIt(k, {y: v})} /></Fld>
          </div>
          <div className="row2">
            <Fld label="Hiện sau (giây)"><Num value={it.at ?? 0.15 + k * 0.35} step={0.1} onChange={(v: number) => setIt(k, {at: v})} /></Fld>
            <Fld label="Màu"><input type="color" value={it.color || (it.kind === 'house' ? '#b5573b' : '#e2483a')} onChange={(e) => setIt(k, {color: e.target.value})} /></Fld>
          </div>
          {it.kind === 'tag' && (
            <div className="row2">
              <Fld label="Giá / chữ lớn"><input value={it.text || ''} onChange={(e) => setIt(k, {text: e.target.value})} /></Fld>
              <Fld label="Dòng phụ"><input value={it.sub || ''} onChange={(e) => setIt(k, {sub: e.target.value || undefined})} /></Fld>
            </div>
          )}
          {it.kind === 'model' && (
            <Fld label="File mô hình (.glb)"><Sel value={it.src || ''} onChange={(v: string) => setIt(k, {src: v || undefined})} opts={[['', glbs.length ? '— chọn —' : 'Chưa có file .glb trong dự án'], ...glbs.map((a: any) => [a.path, a.path.split('/').pop()])]} /></Fld>
          )}
          <div className="row2">
            <label className="chk"><input type="checkbox" checked={it.kind === 'pin' ? it.spin !== false : !!it.spin} onChange={(e) => setIt(k, {spin: e.target.checked})} /> Xoay</label>
            <button title="Bỏ vật này" onClick={() => setEl(i, {items: items.filter((_, j) => j !== k)})}><Ic n="X" /> Bỏ</button>
          </div>
        </div>
      ))}
      <button onClick={() => setEl(i, {items: [...items, {kind: 'tag', x: 540, y: 900, size: 220, text: '3,2 TỶ'}]})}><Ic n="Plus" /> Thêm vật</button>
    </div>
  );
}

/** BẢN ĐỒ VỆ TINH kể chuyện: danh sách vùng (tên / gộp tỉnh), viền phát sáng, tìm ranh giới bằng mạng máy */
function MapTourBox({ctx, el, i}: any) {
  const {setEl, say} = ctx;
  const [busy, setBusy] = useState(false);
  const regs: any[] = el.regions || [];
  const setR = (k: number, v: any) => setEl(i, {regions: regs.map((r, j) => (j === k ? {...r, ...v} : r))});
  const find = async () => {
    setBusy(true);
    try {
      const r = await api('/api/vung', {el});
      if (r.error) say(r.error);
      else {
        setEl(i, {regions: r.el.regions, glow: r.el.glow});
        say('Đã tìm ranh giới: ' + ((r.log || []).filter((x: string) => x.startsWith('[!]')).join(' · ') || 'đủ cả'));
      }
    } catch (e: any) {
      say(e.message);
    }
    setBusy(false);
  };
  const missing = regs.some((r) => r && !r.geo) || (el.glow && !el.glow.geo);
  return (
    <div className="card mapbox">
      <div className="ctitle"><Ic n="Satellite" s={14} /> Vùng trên bản đồ vệ tinh</div>
      <p className="hint">Mỗi vùng: tên hiện trên bản đồ + phần cần tìm (gộp nhiều tỉnh bằng dấu +, vd “Cao Bằng + Lạng Sơn”). Camera tự bay lần lượt tới từng vùng theo mốc giây.</p>
      <Fld label="Viền phát sáng (vd Việt Nam — trống = không)"><input value={el.glow?.name || ''} placeholder="Việt Nam" onChange={(e) => setEl(i, {glow: e.target.value ? {...(el.glow || {}), name: e.target.value, geo: el.glow?.name === e.target.value ? el.glow?.geo : undefined} : undefined})} /></Fld>
      {regs.map((r, k) => (
        <div key={k} className="mtreg">
          <div className="mprow">
            <span className="mpi">{k + 1}</span>
            <input value={r.name || ''} placeholder="Tên vùng (hiện trên bản đồ)" onChange={(e) => setR(k, {name: e.target.value, ...(r.parts ? {} : {geo: undefined})})} />
            <input type="color" value={r.color || (typeof r.value === 'number' ? '#888888' : '#2ecc71')} onChange={(e) => setR(k, {color: e.target.value})} title={r.color ? 'Màu tô' : typeof r.value === 'number' ? 'Đang tô tự động theo số liệu — chọn màu để tô riêng' : 'Màu tô'} />
            <button onClick={() => setEl(i, {regions: regs.filter((_, j) => j !== k)})} title="Bỏ"><Ic n="X" s={13} /></button>
          </div>
          <div className="mprow">
            <input value={(r.parts || []).join(' + ')} placeholder="Tìm theo: tên vùng (gộp: Cao Bằng + Lạng Sơn)" onChange={(e) => setR(k, {parts: e.target.value ? e.target.value.split('+').map((x) => x.trim()).filter(Boolean) : undefined, geo: undefined})} title="Phần cần tìm ranh giới, gộp nhiều tỉnh bằng dấu +" />
            <input className="lbl" type="number" step={0.1} value={r.at ?? ''} placeholder="giây" onChange={(e) => setR(k, {at: e.target.value === '' ? undefined : +e.target.value})} title="Mốc hiện (giây tính từ đầu khối) — trống = chia đều" />
            <span className={'mtok' + (r.geo ? ' on' : '')} title={r.geo ? 'Đã có ranh giới' : 'Chưa có ranh giới — bấm Tìm ranh giới'}>{r.geo ? '✓' : '…'}</span>
          </div>
          <div className="mprow">
            <input className="lbl" type="number" value={r.value ?? ''} placeholder="số liệu" onChange={(e) => setR(k, {value: e.target.value === '' ? undefined : +e.target.value})} title="Số liệu của vùng (bản đồ số liệu: màu / độ cao theo số)" />
            <input value={r.valueLabel || ''} placeholder="chữ dưới tên (vd 95 tr/m²)" onChange={(e) => setR(k, {valueLabel: e.target.value || undefined})} />
            <label className="chk" style={{margin: 0, whiteSpace: 'nowrap'}} title="Vùng nổi khối 3D"><input type="checkbox" checked={!!r.extrude} onChange={(e) => setR(k, {extrude: e.target.checked || undefined})} /> Nổi</label>
          </div>
        </div>
      ))}
      <div className="row">
        <button onClick={() => setEl(i, {regions: [...regs, {name: ''}]})}><Ic n="Plus" /> Thêm vùng</button>
        <button className="pri" disabled={busy} onClick={find}><Ic n="Search" /> {busy ? 'Đang tìm…' : missing ? 'Tìm ranh giới' : 'Đã có ranh giới'}</button>
      </div>
      <div className="row2">
        <Fld label="Nền"><Sel value={el.basemap || 'sat'} onChange={(v: string) => setEl(i, {basemap: v})} opts={[['sat', 'Ảnh vệ tinh'], ['dark', 'Bản đồ tối'], ['positron', 'Bản đồ sáng'], ['liberty', 'Bản đồ đầy đủ']]} /></Fld>
        <Fld label="Làm tối nền"><Num value={el.dim ?? 0.15} step={0.05} min={0} max={0.85} onChange={(v: number) => setEl(i, {dim: v}, 'mtd' + i)} /></Fld>
      </div>
      <Fld label="Khung"><Sel value={el.frame || 'full'} onChange={(v: string) => setEl(i, {frame: v})} opts={[['full', 'Toàn màn hình'], ['card', 'Thẻ bo góc giữa màn']]} /></Fld>
      {regs.some((r) => typeof r.value === 'number') && (
        <div className="geofx">
          <b style={{fontSize: 12}}>Bản đồ số liệu</b>
          <div className="row2">
            <Fld label="Màu số nhỏ" row><input type="color" value={el.scale?.from || '#fde68a'} onChange={(e) => setEl(i, {scale: {...(el.scale || {}), from: e.target.value}}, 'scf' + i)} /></Fld>
            <Fld label="Màu số lớn" row><input type="color" value={el.scale?.to || '#b91c1c'} onChange={(e) => setEl(i, {scale: {...(el.scale || {}), to: e.target.value}}, 'sct' + i)} /></Fld>
          </div>
          <div className="row2">
            <Fld label="Tiêu đề chú giải"><input value={el.legend?.title || ''} onChange={(e) => setEl(i, {legend: {...(el.legend || {}), title: e.target.value}})} /></Fld>
            <Fld label="Đơn vị"><input value={el.legend?.unit || ''} onChange={(e) => setEl(i, {legend: {...(el.legend || {}), unit: e.target.value}})} /></Fld>
          </div>
          <label className="chk"><input type="checkbox" checked={el.extrudeBy === 'value'} onChange={(e) => setEl(i, {extrudeBy: e.target.checked ? 'value' : undefined, ...(e.target.checked && el.pitch == null ? {pitch: 50} : {})})} /> Khối 3D cao theo số liệu</label>
          <p className="hint">Vùng để trống màu sẽ tô theo số (nhỏ → lớn). Nạp nhanh từ bảng: nhờ Claude chạy <code>bando --vung --csv</code>.</p>
        </div>
      )}
      <GeoFxBox ctx={ctx} el={el} i={i} tour />
    </div>
  );
}

/** hiệu ứng bản đồ kiểu GEOlayers dùng chung (khối Bản đồ + Bản đồ vệ tinh): địa hình 3D, quả địa cầu, màu bản đồ */
function GeoFxBox({ctx, el, i, tour}: any) {
  const {setEl} = ctx;
  const cl = el.colors || {};
  const setC = (k: string, v: string) => setEl(i, {colors: {...cl, [k]: v || undefined}}, 'mcol' + k + i);
  const tr = el.terrain;
  return (
    <div className="geofx">
      <label className="chk"><input type="checkbox" checked={!!tr} onChange={(e) => setEl(i, {terrain: e.target.checked ? 1.5 : undefined})} /> <b>Địa hình 3D</b> — núi đồi nổi khối (rõ nhất ở vùng núi)</label>
      {!!tr && <Fld label="Độ nổi địa hình"><Slide value={typeof tr === 'number' ? tr : 1.5} min={0.5} max={4} step={0.1} onChange={(v: number) => setEl(i, {terrain: v}, 'ter' + i)} /></Fld>}
      {!!tr && <label className="chk"><input type="checkbox" checked={el.hillshade !== false} onChange={(e) => setEl(i, {hillshade: e.target.checked ? undefined : false})} /> Đổ bóng địa hình (hillshade)</label>}
      {tour && <label className="chk"><input type="checkbox" checked={!!el.globe} onChange={(e) => setEl(i, {globe: e.target.checked || undefined})} /> <b>Mở đầu từ quả địa cầu</b> (zoom từ ngoài không gian xuống)</label>}
      {tour && (
        <div className="row2">
          <Fld label="Nghiêng camera (°)"><Slide value={el.pitch ?? 0} min={0} max={70} step={1} onChange={(v: number) => setEl(i, {pitch: v || undefined}, 'pit' + i)} /></Fld>
          <Fld label="Xoay (°)"><Slide value={el.bearing ?? 0} min={-90} max={90} step={1} onChange={(v: number) => setEl(i, {bearing: v || undefined}, 'brg' + i)} /></Fld>
        </div>
      )}
      <details>
        <summary>Màu bản đồ tự chọn{Object.keys(cl).length ? ` (${Object.keys(cl).length})` : ''}</summary>
        <div className="mcolors">
          {[['land', 'Đất / nền'], ['water', 'Nước'], ['park', 'Cây xanh'], ['road', 'Đường'], ['building', 'Toà nhà'], ['label', 'Chữ'], ['boundary', 'Ranh giới']].map(([k, lb]) => (
            <label key={k} title={lb}><input type="color" value={cl[k] || '#888888'} onChange={(e) => setC(k, e.target.value)} />{lb}{cl[k] && <button onClick={() => setC(k, '')}>×</button>}</label>
          ))}
        </div>
        <p className="hint">Để trống = giữ màu của nền bản đồ. {tour ? 'Nền ảnh vệ tinh không đổi màu được (chọn nền bản đồ tối / sáng).' : ''}</p>
      </details>
    </div>
  );
}

function MapBox({ctx, el, i}: any) {
  const {setEl, say} = ctx;
  const [q, setQ] = useState('');
  const [res, setRes] = useState<any[]>([]);
  const [busy, setBusy] = useState('');
  const places: any[] = el.places || [];
  const setPlaces = (ps: any[], extra: any = {}) => setEl(i, {places: ps, ...extra});
  const add = (p: any) => {
    setPlaces([...places, {name: p.name || 'Điểm mới', lng: +p.lng.toFixed(6), lat: +p.lat.toFixed(6)}], {paths: undefined});
    setRes([]);
    setQ('');
  };
  const search = async () => {
    const ll = parseLatLng(q);
    if (ll) return add({name: places.length ? 'Tiện ích' : 'Dự án', lng: ll[0], lat: ll[1]});
    if (!q.trim()) return;
    setBusy('search');
    try {
      const r = await api(`/api/geocode?q=${encodeURIComponent(q.trim())}`);
      setRes(r);
      if (!r.length) say('Không thấy địa điểm — thử tên khác, hoặc dán link Google Maps của chỗ đó');
    } catch (e: any) {
      say(e.message);
    }
    setBusy('');
  };
  const routes = async () => {
    if (places.length < 2) return say('Cần ít nhất 2 điểm: dự án + 1 tiện ích');
    setBusy('route');
    const paths: any[] = [];
    const ps = places.map((p) => ({...p}));
    try {
      for (let k = 1; k < places.length; k++) {
        const r = await api('/api/route', {from: [places[0].lng, places[0].lat], to: [places[k].lng, places[k].lat]});
        paths.push(r.coords);
        if (!ps[k].label) ps[k].label = `${r.minutes} phút`;
      }
      setEl(i, {paths, places: ps, lineMode: 'road'});
      say('Đã tính đường đi bằng ô tô + thời gian cho từng tiện ích');
    } catch (e: any) {
      say(e.message);
    }
    setBusy('');
  };
  const mv = (k: number, d: number) => {
    const ps = [...places];
    [ps[k], ps[k + d]] = [ps[k + d], ps[k]];
    setPlaces(ps, {paths: undefined});
  };
  return (
    <div className="card mapbox">
      <div className="ctitle"><Ic n="Map" s={14} /> Địa điểm (điểm đầu = dự án)</div>
      {places.map((p, k) => (
        <div key={k} className="mprow">
          <span className={'mpi' + (k === 0 ? ' main' : '')}>{k === 0 ? <Ic n="House" s={12} /> : k}</span>
          <input value={p.name} onChange={(e) => setPlaces(places.map((x, j) => (j === k ? {...x, name: e.target.value} : x)))} title="Tên hiện trên ghim" />
          {k > 0 && <input className="lbl" value={p.label || ''} placeholder="5 phút" onChange={(e) => setPlaces(places.map((x, j) => (j === k ? {...x, label: e.target.value || undefined} : x)))} title="Nhãn phụ (vd thời gian, khoảng cách)" />}
          <button disabled={k === 0} onClick={() => mv(k, -1)} title="Lên"><Ic n="ChevronUp" s={13} /></button>
          <button onClick={() => setPlaces(places.filter((_, j) => j !== k), {paths: undefined})} title="Bỏ"><Ic n="X" s={13} /></button>
        </div>
      ))}
      <div className="row">
        <input value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && search()} placeholder={places.length ? 'Thêm tiện ích: tên chỗ, hoặc dán link Google Maps' : 'Địa chỉ / tên dự án, hoặc dán link Google Maps'} />
        <button onClick={search} disabled={!!busy}><Ic n="Search" /></button>
      </div>
      {res.length > 0 && (
        <div className="mpres">
          {res.map((r, k) => (
            <button key={k} onClick={() => add(r)} title={r.full}><b>{r.name}</b><small>{r.full}</small></button>
          ))}
        </div>
      )}
      {places.length > 1 && (
        <button className="pri" disabled={!!busy} onClick={routes}><Ic n="Route" /> {busy === 'route' ? 'Đang tính…' : el.paths ? 'Tính lại đường đi & thời gian' : 'Tính đường đi & thời gian (ô tô)'}</button>
      )}
      <div className="row2">
        <Fld label="Kiểu đường"><Sel value={el.lineMode || 'road'} onChange={(v: string) => setEl(i, {lineMode: v})} opts={[['road', 'Theo đường thật'], ['arc', 'Đường cong'], ['line', 'Đường thẳng']]} /></Fld>
        <Fld label="Camera"><Sel value={el.camera || (el.d3 ? 'orbit' : 'zoomin')} onChange={(v: string) => setEl(i, {camera: v})} opts={[['zoomin', 'Zoom vào dự án'], ['globe', 'Từ quả địa cầu xuống'], ['orbit', 'Xoay quanh dự án (3D)'], ['fly', 'Bay theo đường'], ['static', 'Đứng yên']]} /></Fld>
      </div>
      <div className="row2">
        <Fld label="Phong cách màu"><Sel value={el.theme || 'goc'} onChange={(v: string) => setEl(i, {theme: v})} opts={[['toi', 'Tối — màu thương hiệu'], ['sang', 'Sáng tối giản'], ['goc', 'Gốc của bản đồ']]} /></Fld>
        <Fld label="Nền bản đồ"><Sel value={el.style || 'positron'} onChange={(v: string) => setEl(i, {style: v})} opts={[['positron', 'Positron (nhẹ)'], ['liberty', 'Liberty (đầy đủ)'], ['bright', 'Bright'], ['dark', 'Dark (tối)'], ['fiord', 'Fiord (xanh)'], ['tron', 'Trơn (không cần mạng)']]} /></Fld>
      </div>
      <div className="row2">
        <Fld label="Khung"><Sel value={el.frame || 'full'} onChange={(v: string) => setEl(i, {frame: v})} opts={[['full', 'Toàn màn hình'], ['card', 'Thẻ bo góc giữa màn']]} /></Fld>
        <Fld label="Màu đường" row><input type="color" value={el.color || ctx.props.theme?.gold1 || '#FFE9A0'} onChange={(e) => setEl(i, {color: e.target.value.toUpperCase()}, 'mapc' + i)} /></Fld>
      </div>
      <label className="chk"><input type="checkbox" checked={!!el.d3} onChange={(e) => setEl(i, {d3: e.target.checked || undefined, ...(e.target.checked && (!el.camera || el.camera === 'zoomin') ? {camera: 'orbit'} : {})})} /> <b>Bản đồ 3D</b> — dựng khối toà nhà, nghiêng 60°, khối dự án phát sáng mọc lên, cột 3D ở từng tiện ích</label>
      {el.d3 && (
        <div className="row2">
          <label className="chk"><input type="checkbox" checked={el.tower !== false} onChange={(e) => setEl(i, {tower: e.target.checked ? undefined : false})} /> Khối dự án nổi bật</label>
          {el.tower !== false && <Fld label="Cao khối dự án (m)"><Slide value={el.towerH ?? 180} min={40} max={500} step={10} onChange={(v: number) => setEl(i, {towerH: v === 180 ? undefined : v}, 'tw' + i)} /></Fld>}
        </div>
      )}
      <label className="chk"><input type="checkbox" checked={!!el.hideLabels} onChange={(e) => setEl(i, {hideLabels: e.target.checked || undefined})} /> Ẩn tên đường / chữ của bản đồ (gọn hơn)</label>
      <div className="row2">
        <Fld label="Nét đường"><Sel value={el.routeStyle || 'solid'} onChange={(v: string) => setEl(i, {routeStyle: v === 'solid' ? undefined : v})} opts={[['solid', 'Liền'], ['dash', 'Nét đứt'], ['glow', 'Phát sáng']]} /></Fld>
        <Fld label="Chạy dọc đường"><Sel value={el.mover || ''} onChange={(v: string) => setEl(i, {mover: v || undefined})} opts={[['', 'Không'], ['car', '🚗 Ô tô'], ['moto', '🏍 Xe máy'], ['bus', '🚌 Xe buýt'], ['walk', '🚶 Đi bộ'], ['plane', '✈ Máy bay'], ['ship', '🚢 Tàu'], ['train', '🚆 Tàu hoả']]} /></Fld>
      </div>
      <label className="chk"><input type="checkbox" checked={!!el.arrow} onChange={(e) => setEl(i, {arrow: e.target.checked || undefined})} /> Mũi tên ở đầu đường</label>
      <GeoFxBox ctx={ctx} el={el} i={i} />
      <p className="hint">Cần mạng khi xem trước và khi xuất (nền bản đồ từ OpenFreeMap / OpenStreetMap, miễn phí). Mỗi tiện ích có 1 nhịp: đường tự vẽ ra rồi ghim bật lên — kéo dài khối để chậm hơn.</p>
    </div>
  );
}

/* ---- khung hình (tỉ lệ) của video ---- */
function FormatBox({ctx}: any) {
  const {data, setData, commit, say} = ctx;
  const cur = data.format || '9:16';
  const change = async (f: string) => {
    if (f === cur) return;
    try {
      await api(`/api/video/${ENC}/khung`, {format: f, noPlan: true});
      const k = fmtOf(f).h / fmtOf(cur).h;
      commit((p: any) => L.rescaleY(p, k)); // dời y các khối theo tỉ lệ khung mới (chưa lưu — bấm Lưu)
      setData({...data, format: f});
      say(`Đã đổi khung sang ${FORMATS[f].label} — các khối đã dời theo tỉ lệ; xem lại vị trí chữ rồi bấm Lưu`);
    } catch (e: any) {
      say(e.message);
    }
  };
  return (
    <div className="card">
      <Fld label="Khung hình (tỉ lệ video)">
        <div className="fmtbtns">
          {Object.entries(FORMATS).map(([k, f]) => (
            <button key={k} className={cur === k ? 'on' : ''} onClick={() => change(k)} title={f.label}>
              <i style={{aspectRatio: `${f.w} / ${f.h}`}} />{k}
            </button>
          ))}
        </div>
      </Fld>
      <p className="hint">{FORMATS[cur].label}. Video gốc khác tỉ lệ khung: tự giữ trọn hình + nền mờ phía sau.{cur !== '9:16' ? ' Video ghép nhiều clip: bấm ① Chuẩn bị ở trang dự án để ghép lại đúng khung (nét hơn).' : ''}</p>
    </div>
  );
}

/* ---- tốc độ cả video ---- */
/** CHE MỜ biển số / mã QR / mã vạch (tự dò bằng scripts/che_mo.py) + vùng tự vẽ — tránh vi phạm chính sách TikTok */
const BLUR_KIND: Record<string, string> = {'bien-so': 'Biển số', qr: 'Mã QR', 'ma-vach': 'Mã vạch', tay: 'Vùng tự chọn'};
function BlurBox({ctx}: any) {
  const {plan, commit, dur0, t, seek, say, planRef} = ctx;
  const [busy, setBusy] = useState(false);
  const [open, setOpen] = useState<number | null>(null);
  const [scanFps, setScanFps] = useState(3);
  const blurs: any[] = plan.blurs || [];
  const setB = (k: number, v: any) => commit((p: any) => ({...p, blurs: (p.blurs || []).map((b: any, j: number) => (j === k ? {...b, ...v} : b))}));
  const detect = async () => {
    setBusy(true);
    say('Đang dò biển số / mã QR / mã vạch trong video (vài phút với video dài)…');
    try {
      await api(`/api/video/${ENC}/run`, {action: 'chemo', args: ['--khong-ghi', '--fps', String(scanFps)]});
      const poll = async () => {
        const j = await api('/api/job');
        if (j.running) return setTimeout(poll, 2000);
        try {
          const r = await (await fetch(fileUrl('_work/che-mo.json') + '&t=' + Date.now())).json();
          const old: any[] = planRef.current.blurs || [];
          const keep = old.filter((b: any) => b.kind === 'tay' || b.sua);
          const offs = new Set(old.filter((b: any) => b.off && b.kind !== 'tay').map((b: any) => b.id));
          const cnt: Record<string, number> = {};
          const nw = (r.tracks || []).map((tr: any) => {
            cnt[tr.kind] = (cnt[tr.kind] || 0) + 1;
            const id = ({'bien-so': 'p', qr: 'q', 'ma-vach': 'b'} as any)[tr.kind] + cnt[tr.kind];
            return {id, kind: tr.kind, mode: 'blur', track: tr.track, ...(offs.has(id) ? {off: true} : {})};
          });
          commit((p: any) => ({...p, blurs: [...keep, ...nw]}));
          say(nw.length ? `Tìm thấy ${nw.length} vùng cần che — đã làm mờ (xem danh sách, tắt chỗ che nhầm, rồi Lưu)` : 'Không thấy biển số / mã QR nào');
        } catch {
          say('Dò xong nhưng không đọc được kết quả — thử lại');
        }
        setBusy(false);
      };
      setTimeout(poll, 2000);
    } catch (e: any) {
      say(e.message);
      setBusy(false);
    }
  };
  const addManual = () => {
    const s = L.r2(L.outToSrc(planRef.current, t, dur0));
    const W = CV.w, H = CV.h;
    const box = [Math.round(W * 0.3), Math.round(H * 0.45), Math.round(W * 0.4), Math.round(H * 0.08)];
    const n = (planRef.current.blurs || []).filter((b: any) => b.kind === 'tay').length + 1;
    commit((p: any) => ({...p, blurs: [...(p.blurs || []), {id: 't' + n, kind: 'tay', mode: 'blur', track: [[s, ...box], [L.r2(s + 3), ...box]]}]}));
    setOpen(blurs.length);
    say('Đã thêm vùng che 3 giây tại vạch đỏ — chỉnh vị trí / cỡ bên dưới; vật di chuyển thì dời vạch đỏ rồi chỉnh lại (tự thêm mốc)');
  };
  // vùng tự chọn: sửa hộp tại vạch đỏ = thêm / sửa mốc ở giây đó (vật di chuyển -> thêm nhiều mốc)
  const setBoxAt = (k: number, j: number, v: number) => {
    const b = blurs[k];
    const s = L.r2(L.outToSrc(planRef.current, t, dur0));
    const tr: number[][] = (b.track || []).map((q: number[]) => [...q]);
    const cur = (() => {
      const r = tr.find((q) => Math.abs(q[0] - s) < 0.05);
      if (r) return r;
      const before = [...tr].reverse().find((q) => q[0] <= s) || tr[0];
      const nq = [s, ...before.slice(1)];
      tr.push(nq);
      tr.sort((a, c) => a[0] - c[0]);
      return nq;
    })();
    cur[j] = Math.round(v);
    setB(k, {track: tr, sua: b.kind !== 'tay' ? true : undefined});
  };
  const outRange = (b: any) => {
    const tr = b.track || [];
    if (!tr.length) return '';
    const a = L.srcToOut(plan, tr[0][0], dur0), c = L.srcToOut(plan, tr[tr.length - 1][0], dur0);
    return a == null && c == null ? '(đoạn đã cắt)' : `${fmt(a ?? c)}–${fmt(c ?? a)}`;
  };
  return (
    <div className="card">
      <div className="ctitle"><Ic n="ScanEye" s={14} /> Che mờ biển số · mã QR</div>
      <p className="hint">Tự dò biển số xe, mã QR, mã vạch rồi làm mờ, bám theo khi vật di chuyển (tránh vi phạm chính sách TikTok). Khi xuất, nếu chưa dò lần nào thì máy tự dò.</p>
      <div className="row">
        <button className="pri" disabled={busy} onClick={detect}><Ic n="ScanSearch" /> {busy ? 'Đang dò…' : blurs.some((b) => b.kind !== 'tay') ? 'Dò lại' : 'Dò tự động'}</button>
        <button onClick={addManual}><Ic n="Plus" /> Thêm vùng che tại vạch đỏ</button>
      </div>
      <Fld label="Độ bám khi dò (vật di chuyển nhanh → chọn kỹ hơn, dò lâu hơn)">
        <Sel value={String(scanFps)} onChange={(v: string) => setScanFps(+v)} opts={[['3', 'Thường — 3 lần / giây'], ['6', 'Kỹ — 6 lần / giây'], ['10', 'Rất kỹ — 10 lần / giây']]} />
      </Fld>
      {blurs.map((b, k) => (
        <div key={k} className={'blurrow' + (b.off ? ' off' : '')}>
          <div className="row" style={{alignItems: 'center', gap: 6}}>
            <label className="chk" title="Bật / tắt che vùng này" style={{margin: 0}}><input type="checkbox" checked={!b.off} onChange={(e) => setB(k, {off: e.target.checked ? undefined : true})} /></label>
            <b style={{flex: 1, minWidth: 0, fontSize: 12, lineHeight: 1.25, cursor: 'pointer'}} onClick={() => setOpen(open === k ? null : k)} title="Bấm để chỉnh cỡ, độ mờ, biểu tượng, vị trí">{BLUR_KIND[b.kind] || b.kind}<small className="muted" style={{display: 'block', fontWeight: 400}}>{outRange(b)}</small></b>
            <select value={b.mode || 'blur'} onChange={(e) => setB(k, {mode: e.target.value})} title="Kiểu che">
              <option value="blur">Làm mờ</option>
              <option value="mosaic">Ô vuông</option>
              <option value="den">Khối màu</option>
              <option value="icon">Biểu tượng</option>
            </select>
            <button title="Xem chỗ này" onClick={() => { const a = L.srcToOut(plan, b.track[0][0], dur0); if (a != null) seek(a + 0.05); }}><Ic n="Eye" s={13} /></button>
            <button title={b.kind === 'tay' ? 'Xoá' : 'Xoá (dò lại sẽ hiện lại — muốn bỏ hẳn thì tắt ô bên trái)'} onClick={() => commit((p: any) => ({...p, blurs: (p.blurs || []).filter((_: any, j: number) => j !== k)}))}><Ic n="X" s={13} /></button>
          </div>
          {open === k && (() => {
            const s = L.outToSrc(plan, t, dur0);
            const tr: number[][] = b.track || [];
            const near = [...tr].reverse().find((q) => q[0] <= s + 0.05) || tr[0];
            return (
              <div className="blured">
                <Fld label="Cỡ vùng che (so với vật dò được)">
                  <Slide value={Math.round((b.grow ?? 1) * 100)} min={80} max={250} step={5} onChange={(v: number) => setB(k, {grow: v === 100 ? undefined : v / 100})} show={(v: number) => v + '%'} />
                </Fld>
                {(b.mode || 'blur') !== 'den' && (
                  <Fld label={(b.mode || 'blur') === 'mosaic' ? 'Độ to ô vuông' : 'Độ mờ'}>
                    <Slide value={Math.round((b.strength ?? 1) * 100)} min={30} max={300} step={10} onChange={(v: number) => setB(k, {strength: v === 100 ? undefined : v / 100})} show={(v: number) => v + '%'} />
                  </Fld>
                )}
                <Fld label="Bo góc">
                  <Slide value={Math.round((b.round ?? 0.22) * 100)} min={0} max={50} step={2} onChange={(v: number) => setB(k, {round: v === 22 ? undefined : v / 100})} show={(v: number) => (v >= 50 ? 'tròn' : v + '%')} />
                </Fld>
                {(b.mode === 'den' || b.mode === 'icon') && (
                  <Fld label={b.mode === 'den' ? 'Màu khối' : 'Màu phủ dưới biểu tượng (bỏ trống = chỉ làm mờ)'}>
                    <ColorPick value={b.color} theme={ctx.props?.theme} onChange={(c: string | undefined) => setB(k, {color: c})} />
                  </Fld>
                )}
                {b.mode === 'icon' && (
                  <Fld label="Biểu tượng (emoji hoặc tên icon)">
                    <div className="row" style={{flexWrap: 'wrap', gap: 4}}>
                      {['🔒', '😎', '🙈', '⭐', '❌', '✋', '🚫', 'Lock', 'EyeOff', 'ShieldCheck'].map((x) => (
                        <button key={x} className={(b.icon || '🔒') === x ? 'on' : ''} onClick={() => setB(k, {icon: x})} style={{minWidth: 34}}>
                          {/^[A-Z]/.test(x) ? <Ic n={x} s={14} /> : x}
                        </button>
                      ))}
                    </div>
                    <Txt value={b.icon || ''} onChange={(v: string) => setB(k, {icon: v.trim() || undefined})} />
                  </Fld>
                )}
                <p className="hint">Hộp tại vạch đỏ ({fmt(t)}) — sửa số = thêm mốc ở giây này ({tr.length} mốc). Vật di chuyển: dời vạch đỏ tới chỗ khác rồi sửa tiếp.</p>
                <div className="row2">
                  {['X', 'Y', 'Rộng', 'Cao'].map((lb, j) => (
                    <Fld key={lb} label={lb}><Num value={Math.round(near?.[j + 1] || 0)} step={10} onChange={(v: number) => setBoxAt(k, j + 1, v)} /></Fld>
                  ))}
                </div>
                {b.kind === 'tay' && (
                  <Fld label="Kết thúc ở giây (video xuất)"><Num value={L.r2(L.srcToOut(plan, tr[tr.length - 1][0], dur0) ?? 0)} step={0.5} onChange={(v: number) => {
                    const ns = L.outToSrc(planRef.current, v, dur0);
                    const nt = tr.filter((q) => q[0] < ns - 0.05);
                    const last = tr[tr.length - 1];
                    setB(k, {track: [...(nt.length ? nt : [tr[0]]), [L.r2(ns), ...last.slice(1)]]});
                  }} /></Fld>
                )}
              </div>
            );
          })()}
        </div>
      ))}
    </div>
  );
}

function SpeedBox({ctx}: any) {
  const {plan, setP, dur0} = ctx;
  return (
    <div className="card">
      <Fld label="Tốc độ cả video">
        <Sel value={String(+plan.speed || 1)} onChange={(v: string) => setP({speed: +v === 1 ? undefined : +v})} opts={L.RATES} />
      </Fld>
      {L.hasSpeed(plan) && (
        <p className="hint">
          Video xuất ra dài <b>{fmt(L.spedDur(plan, dur0))}</b>. Đổi tốc độ riêng từng đoạn: chọn đoạn video trên timeline.
          {Object.keys(plan.segSpeed || {}).length > 0 && (
            <> <button className="link" onClick={() => setP({segSpeed: undefined})}>Bỏ tốc độ riêng các đoạn</button></>
          )}
        </p>
      )}
    </div>
  );
}

/* ---- hiệu ứng vào / ra ---- */
const ANIM_ICON: Record<string, string> = {
  '': 'Ban', none: 'Ban', pop: 'Sparkle', bounce: 'ArrowDownUp', fade: 'Sunrise', up: 'ArrowUp', down: 'ArrowDown', left: 'ArrowLeft', right: 'ArrowRight',
  blur: 'Droplets', zoomOut: 'Minimize2', zoom: 'Maximize2', wipe: 'PanelLeftOpen', type: 'Keyboard', words: 'Text', spin: 'RotateCw', drop: 'ArrowDownToLine', flip: 'FlipHorizontal2',
  stagger: 'AlignHorizontalSpaceAround', zoomout: 'Minimize2', flash: 'Sun', diag: 'Slash', split: 'Columns2', circle: 'Circle', whip: 'Wind', slide: 'MoveHorizontal', cut: 'Scissors', wave: 'Waves', flip3d: 'Rotate3d', maskUp: 'ArrowUpFromLine', rise: 'CloudFog', typeCursor: 'TextCursor', glitch: 'Zap', scramble: 'Shuffle',
};
function FxBox({ctx, el, i}: any) {
  const {setEl, previewRange, props} = ctx;
  const [which, setWhich] = useState<'in' | 'out'>('in');
  const nat = nativeAnim(el, props.style);
  const broll = el.type === 'broll';
  const [kIn, kOut] = broll ? ['transition', 'exit'] : nat ? ['anim', 'out'] : ['fxIn', 'fxOut'];
  const opts = broll ? (which === 'in' ? L.BROLL_IN : L.BROLL_OUT) : which === 'in' ? (nat ? L.TEXT_ANIMS : L.FX_IN) : nat ? L.TEXT_OUTS : L.FX_OUT;
  const key = which === 'in' ? kIn : kOut, dk = which === 'in' ? 'inDur' : 'outDur';
  const d = el.end - el.start;
  const pick = (v: string) => {
    setEl(i, {[key]: v || undefined});
    if (which === 'in') previewRange(el.start - 0.2, Math.min(el.end, el.start + (el.inDur || 0.4) + 0.7));
    else previewRange(Math.max(el.start, el.end - (el.outDur || 0.3) - 0.7), el.end + 0.15);
  };
  return (
    <>
      <div className="seg3">
        <button className={which === 'in' ? 'on' : ''} onClick={() => setWhich('in')}>Vào</button>
        <button className={which === 'out' ? 'on' : ''} onClick={() => setWhich('out')}>Ra</button>
      </div>
      <div className="ccgrid">
        {opts.map(([k, l]) => (
          <button key={k || 'def'} className={'cccard' + ((el[key] ?? '') === k ? ' on' : '')} onClick={() => pick(k)} title={l}>
            <div className="demo sm"><Ic n={ANIM_ICON[k] || 'Sparkles'} s={20} /></div>
            <small>{l}</small>
          </button>
        ))}
      </div>
{!broll && (
            <Fld label={which === 'in' ? 'Thời gian hiện' : 'Thời gian ẩn'}>
        <Slide value={Math.round((el[dk] ?? 0) * 10)} min={0} max={20} onChange={(x: number) => setEl(i, {[dk]: x ? x / 10 : undefined}, dk + i)} show={(x: number) => (x ? (x / 10).toFixed(1) + 's' : 'mặc định')} />
      </Fld>
      )}
      <div className="row">
        <button onClick={() => previewRange(el.start - 0.3, Math.min(el.end, el.start + (el.inDur || 0.4) + 0.8))}><Ic n="Play" /> Xem lúc hiện</button>
        <button onClick={() => previewRange(Math.max(el.start, el.end - (el.outDur || 0.3) - 0.8), el.end + 0.2)} disabled={d < 0.3}><Ic n="Play" /> Xem lúc ẩn</button>
      </div>
      {broll && (
        <>
          <h4>Bộ chuyển cảnh có sẵn (vào + ra + tiếng)</h4>
          <div className="ccgrid">
            {PR.TRANS_PRESETS.map((x) => (
              <button key={x.id} className={'cccard' + (el.transition === x.v.transition && el.exit === x.v.exit ? ' on' : '')} onClick={() => {
                setEl(i, {...x.v});
                previewRange(el.start - 0.3, Math.min(el.end, el.start + 1.2));
              }}>
                <div className="demo sm"><Ic n={ANIM_ICON[x.v.transition] || 'Sparkles'} s={18} /></div>
                <small>{x.name}</small>
              </button>
            ))}
          </div>
        </>
      )}
      {!broll && (
        <>
          <h4>Chuyển động nhanh (tự đặt khung hình chính)</h4>
          <div className="ccgrid">
            {PR.MOTION_PRESETS.map((m) => (
              <button key={m.id} className="cccard" onClick={() => {
                const b = ctx.canvasApi?.current?.measure?.()?.[String(i)];
                const org = b ? [Math.round(b.x + b.w / 2), Math.round(b.y + b.h / 2)] : el.org;
                setEl(i, {kf: m.kf(L.r2(el.end - el.start)).map((k: any) => ({...k, t: L.r2(k.t)})), org});
                previewRange(el.start - 0.2, el.end + 0.1);
              }}>
                <div className="demo sm"><Ic n="Route" s={18} /></div>
                <small>{m.name}</small>
              </button>
            ))}
          </div>
          {Array.isArray(el.kf) && el.kf.length > 0 && <button onClick={() => setEl(i, {kf: undefined})}><Ic n="X" /> Bỏ chuyển động</button>}
        </>
      )}
      <Fld label="Đường cong chuyển động (easing)">
        <Sel value={el.ease || ''} onChange={(x: string) => setEl(i, {ease: x || undefined})} opts={L.EASES} />
      </Fld>
      <label className="chk"><input type="checkbox" checked={!!el.mblur} onChange={(e) => setEl(i, {mblur: e.target.checked || undefined})} /> Nhòe chuyển động (motion blur khi bay nhanh)</label>
      <p className="hint">Bấm một kiểu là xem thử ngay trên trình phát. Các kiểu ✦ là chữ động từng ký tự / từng từ (kiểu After Effects).</p>
    </>
  );
}

/* ---- vị trí · cỡ · xoay (kéo trực tiếp trên khung hình) ---- */
function XfBox({ctx, el, i}: any) {
  const {commit, planRef, canvasApi, t, seek} = ctx;
  const rel = Math.max(0, Math.min(el.end - el.start, t - el.start));
  const inside = t >= el.start - 0.001 && t <= el.end + 0.001;
  const v = kfAt(el, rel);
  const kf: any[] = hasKf(el) ? [...el.kf].sort((a: any, b: any) => a.t - b.t) : [];
  const onKf = kf.find((k) => Math.abs(k.t - rel) < 0.04);
  const orgOf = (): [number, number] => {
    if (el.org) return el.org;
    const b = canvasApi.current.measure?.()?.[String(i)];
    if (b) return [Math.round(b.x + b.w / 2 - v.dx), Math.round(b.y + b.h / 2 - v.dy)];
    return [540, (el.y ?? L.DEFAULT_Y[el.type] ?? 600) + 80];
  };
  const set = (patch: any, key: string) => commit(patchEls(planRef.current, [i], {...patch, org: orgOf()}), key + i);
  const grp = el.group ? planRef.current.elements.filter((e: any) => e?.group === el.group).length : 0;
  const setKfs = (list: any[]) => commit((p: any) => ({...p, elements: p.elements.map((x: any, q: number) => (q === i ? (list.length ? {...x, kf: list, org: x.org || orgOf()} : (({kf, ...r}) => r)(x)) : x))}));
  const addKf = () => {
    if (!inside) return ctx.say('Kéo vạch đỏ vào trong khoảng khối hiện rồi thêm keyframe');
    const n = upsertKf({...el, org: el.org || orgOf()}, {}, t);
    commit((p: any) => ({...p, elements: p.elements.map((x: any, q: number) => (q === i ? n : x))}));
    ctx.say(kf.length ? 'Đã thêm keyframe — đổi vị trí / cỡ / góc / độ mờ ở các mốc khác để khối chuyển động' : 'Đã thêm keyframe đầu tiên — dời vạch đỏ tới mốc khác rồi kéo / phóng / xoay khối');
  };
  const near = (dir: number) => {
    const xs = kf.map((k) => k.t).filter((x) => (dir > 0 ? x > rel + 0.04 : x < rel - 0.04));
    if (xs.length) seek(el.start + (dir > 0 ? Math.min(...xs) : Math.max(...xs)));
  };
  return (
    <div className="card">
      <div className="ctitle">
        <Ic n="Move" s={14} /> Vị trí · cỡ · góc
        <div className="grow" />
        {(el.dx || el.dy || el.sc || el.rot || el.op != null || kf.length > 0) && (
          <button className="link" onClick={() => commit(resetXf(planRef.current, [i]))}>Đặt lại</button>
        )}
      </div>
      <div className="row2">
        <Fld label="Phóng to / thu nhỏ">
          <Slide value={Math.round(v.sc * 100)} min={10} max={400} step={5} onChange={(x: number) => set({sc: x / 100}, 'sc')} show={(x: number) => x + '%'} />
        </Fld>
        <Fld label="Xoay">
          <Slide value={Math.round(v.rot)} min={-180} max={180} onChange={(x: number) => set({rot: x}, 'rot')} show={(x: number) => x + '°'} />
        </Fld>
      </div>
      <div className="row2">
        <Fld label="Dời ngang (px)">
          <Num value={Math.round(v.dx)} step={1} onChange={(x: number) => set({dx: Math.round(x)}, 'dx')} />
        </Fld>
        <Fld label="Dời dọc (px)">
          <Num value={Math.round(v.dy)} step={1} onChange={(x: number) => set({dy: Math.round(x)}, 'dy')} />
        </Fld>
      </div>
      <Fld label="Độ hiện (mờ ↔ rõ)">
        <Slide value={Math.round(v.op * 100)} min={0} max={100} step={5} onChange={(x: number) => set({op: x / 100}, 'op')} show={(x: number) => x + '%'} />
      </Fld>
      <div className="kfbar">
        <button className={'kfbtn' + (onKf ? ' on' : '')} onClick={onKf ? () => setKfs(kf.filter((k) => k !== onKf)) : addKf} title={onKf ? 'Bỏ keyframe ở vạch đỏ' : 'Thêm keyframe ở vạch đỏ'}>
          <Ic n="Diamond" s={14} /> {onKf ? 'Bỏ keyframe này' : 'Thêm keyframe'}
        </button>
        {kf.length > 0 && (
          <>
            <button title="Keyframe trước" onClick={() => near(-1)}><Ic n="ChevronLeft" /></button>
            <button title="Keyframe sau" onClick={() => near(1)}><Ic n="ChevronRight" /></button>
            <button className="link" onClick={() => setKfs([])}>Xoá hết</button>
          </>
        )}
      </div>
      {kf.length > 0 ? (
        <p className="hint">
          {kf.length} keyframe ({kf.map((k) => k.t.toFixed(1) + 's').join(', ')} tính từ lúc khối hiện). Ở vạch đỏ, kéo / phóng / xoay / đổi độ hiện là tự ghi keyframe — giữa các mốc khối chạy mượt.
        </p>
      ) : (
        <p className="hint">
          Dời: {Math.round(el.dx || 0)}, {Math.round(el.dy || 0)} px · kéo khối trên khung hình để di chuyển, kéo góc để phóng, nút tròn để xoay. <b>Keyframe</b>: thêm ở 2 mốc rồi đổi vị trí / cỡ → khối tự chuyển động (vd chữ bay vào, ảnh phóng dần).
        </p>
      )}
      <label className="chk">
        <input type="checkbox" checked={el.follow === 'face'} onChange={async (e) => {
          if (e.target.checked && !ctx.data.faces) {
            ctx.say('Đang dò vị trí mặt trong video (vài chục giây)…');
            await api(`/api/video/${ENC}/run`, {action: 'mat', args: []});
            const poll = async () => {
              const j = await api('/api/job');
              if (j.running) return setTimeout(poll, 1500);
              await ctx.reloadAssets();
              ctx.say('Đã dò mặt — bật lại "Bám theo mặt người"');
            };
            return setTimeout(poll, 1500);
          }
          ctx.setEl(i, {follow: e.target.checked ? 'face' : undefined});
        }} /> Bám theo mặt người (khối chạy theo khi người di chuyển)
      </label>
      <TrackBox ctx={ctx} i={i} el={el} />
      {grp > 1 && <p className="hint">Thuộc 1 nhóm {grp} khối (bấm đúp trên khung hình để chọn riêng khối này).</p>}
      <ArrangeBar ctx={ctx} compact />
    </div>
  );
}

/* ---- chọn nhiều khối ---- */
function MultiPanel({ctx}: any) {
  const {selected, planRef, commit, delSel, setSel} = ctx;
  const els = selected.map((i: number) => planRef.current.elements[i]);
  const setAll = (fn: (e: any) => any) => commit((p: any) => ({...p, elements: p.elements.map((e: any, k: number) => (selected.includes(k) ? fn({...e}) : e))}));
  const fxAll = (which: 'in' | 'out', v: string) =>
    setAll((e) => {
      const nat = nativeAnim(e, ctx.props.style);
      const k = which === 'in' ? (nat ? 'anim' : 'fxIn') : nat ? 'out' : 'fxOut';
      if (v) e[k] = v;
      else delete e[k];
      return e;
    });
  return (
    <aside className="right">
      <h3>
        <Ic n="BoxSelect" /> Đã chọn {selected.length} khối
        <div className="grow" />
        <button className="danger" title="Xoá tất cả (Delete)" onClick={delSel}>
          <Ic n="Trash2" />
        </button>
      </h3>
      <div className="mlist">
        {els.map((e: any, j: number) => (
          <button key={j} onClick={() => setSel({kind: 'el', i: selected[j]})} title="Chỉ chọn khối này">
            <span className="sw" style={{background: TYPE_COLOR[e.type]}}>
              <Ic n={TYPE_ICON[e.type] || 'Square'} s={12} />
            </span>
            {elLabel(e)}
            {e.group && <Ic n="Link" s={12} />}
          </button>
        ))}
      </div>
      <BehindBox ctx={ctx} el={planRef.current.elements[selected[0]]} i={selected[0]} />
      <div className="card">
        <div className="ctitle">
          <Ic n="LayoutGrid" s={14} /> Căn chỉnh · nhóm
        </div>
        <ArrangeBar ctx={ctx} />
        <p className="hint">Căn theo khung bao chung của các khối đang chọn (chọn 1 khối/nhóm thì căn theo khung hình). Khối phải đang hiện ở vạch đỏ.</p>
      </div>
      <div className="card">
        <div className="ctitle">
          <Ic n="Sparkles" s={14} /> Hiệu ứng cho tất cả
        </div>
        <div className="row2">
          <Fld label="Khi hiện">
            <Sel value="" onChange={(v: string) => fxAll('in', v)} opts={[['', '— chọn —'], ...L.FX_IN.slice(1)]} />
          </Fld>
          <Fld label="Khi ẩn">
            <Sel value="" onChange={(v: string) => fxAll('out', v)} opts={[['', '— chọn —'], ...L.FX_OUT.slice(1)]} />
          </Fld>
        </div>
        <button onClick={() => setAll((e) => { ['anim', 'out', 'fxIn', 'fxOut', 'inDur', 'outDur'].forEach((k) => delete e[k]); return e; })}>
          <Ic n="RotateCcw" /> Về hiệu ứng mặc định
        </button>
      </div>
    </aside>
  );
}

/* mục gập được ở cột phải (nhớ trạng thái mở trong phiên) */
const ACC_OPEN: Record<string, boolean> = {};
function Acc({id, title, sum, dflt, children}: any) {
  const [open, setOpen] = useState<boolean>(ACC_OPEN[id] ?? !!dflt);
  return (
    <div className={'acc' + (open ? ' on' : '')}>
      <button className="acch" onClick={() => { ACC_OPEN[id] = !open; setOpen(!open); }}>
        <Ic n={open ? 'ChevronDown' : 'ChevronRight'} s={14} /><b>{title}</b><span className="accs">{sum}</span>
      </button>
      {open && <div className="accb">{children}</div>}
    </div>
  );
}

function Inspector({ctx}: any) {
  const [itab, setItab] = useState('base');
  const {sel, plan, setEl, t, total, seek, delSel, dupSel, data, dur0, commit, setSel} = ctx;
  if (!sel) {
    const fmtL = (FORMATS as any)[data.format || '9:16']?.label || data.format || '9:16';
    const nb = (plan.blurs || []).length, sp = +plan.speed || 1, nseg = L.segsOf(plan, dur0).length;
    return (
      <aside className="right">
        <h3>Video</h3>
        <div className="sumline"><span><b>{plan.elements.length}</b> khối</span><span><b>{fmt(total)}</b></span><span><b>{nseg}</b> đoạn</span></div>
        <Acc id="fmt" title="Khung hình" sum={fmtL} dflt><FormatBox ctx={ctx} /></Acc>
        <Acc id="speed" title="Tốc độ" sum={sp === 1 ? '1× (thường)' : `${sp}×`}><SpeedBox ctx={ctx} /></Acc>
        <Acc id="blur" title="Che mờ biển số · mã QR" sum={nb ? `${nb} vùng` : 'chưa có'}><BlurBox ctx={ctx} /></Acc>
        <p className="hint" style={{marginTop: 14}}>
          Bấm một khối trên timeline hoặc thẳng trên khung hình để sửa. Kéo khối để dời, kéo 2 mép để cắt. Shift + bấm = chọn nhiều, Ctrl+G = gộp nhóm.
        </p>
      </aside>
    );
  }
  if (ctx.selected.length > 1) return <MultiPanel ctx={ctx} />;
  if (sel.kind === 'seg') {
    const segs = L.segsOf(plan, dur0);
    const st = L.segStarts(segs);
    const [a, b] = segs[sel.i] || [0, 0];
    const stabs: [string, string][] = [['base', 'Video'], ['speed', 'Tốc độ'], ...(sel.i < segs.length - 1 ? [['trans', 'Chuyển cảnh'] as [string, string]] : [])];
    const tb = stabs.some((x) => x[0] === itab) ? itab : 'base';
    return (
      <aside className="right cc">
        <div className="cchead">
          <span className="sw" style={{background: '#2b6f7a'}}><Ic n="Film" s={14} /></span>
          <b>Đoạn video {sel.i + 1}/{segs.length}</b>
          <div className="grow" />
          <button className="danger" title="Xoá đoạn (Delete)" onClick={delSel} disabled={segs.length <= 1}><Ic n="Trash2" /></button>
        </div>
        <div className="cctabbar">
          {stabs.map(([k, l]) => (
            <button key={k} className={tb === k ? 'on' : ''} onClick={() => setItab(k)}>{l}</button>
          ))}
        </div>
        <div className="ccpane">
        {tb === 'base' && <>
        <Fld label="Bắt đầu (giây trong video gốc)">
          <Num value={a} onChange={(v: number) => commit(L.trimSeg(plan, dur0, sel.i, 'l', v - a))} />
        </Fld>
        <Fld label="Kết thúc (giây trong video gốc)">
          <Num value={b} onChange={(v: number) => commit(L.trimSeg(plan, dur0, sel.i, 'r', v - b))} />
        </Fld>
        <p className="hint">
          Trên video xuất: {fmt(st[sel.i])} → {fmt(st[sel.i] + b - a)} ({(b - a).toFixed(1)}s)
          {(data.clips || []).length > 1 && <><br />Lấy từ: <b>{((data.clips || []).find((c: any) => a >= c.start - 0.05 && a < c.end) || {}).file}</b></>}
        </p>
        </>}
        {tb === 'trans' && sel.i < segs.length - 1 && (() => {
          const key = L.jKey(b, segs[sel.i + 1][0]);
          const now = joinType(segs as any, sel.i, plan.transition || 'auto', plan.joinFx, plan.clipBounds || data.clips);
          return (
            <Fld label={`Chuyển sang đoạn sau (đang dùng: ${(L.JOIN_FX.find((x) => x[0] === now) || ['', now])[1]})`}>
              <Sel
                value={plan.joinFx?.[key] || 'auto'}
                onChange={(v: string) => {
                  const jf = {...(plan.joinFx || {})};
                  if (v === 'auto') delete jf[key];
                  else jf[key] = v;
                  ctx.setP({joinFx: Object.keys(jf).length ? jf : undefined});
                }}
                opts={[['auto', `Theo mặc định (${(L.JOIN_FX.find((x) => x[0] === (plan.transition || 'auto')) || ['', ''])[1]})`], ...L.JOIN_FX.slice(1)]}
              />
            </Fld>
          );
        })()}
        {tb === 'trans' && sel.i < segs.length - 1 && <JoinSfxBox ctx={ctx} q={sel.i} />}
        {tb === 'trans' && <p className="hint">Hoặc chọn kiểu ở tab <b>Chuyển cảnh</b> bên trái (có hình minh hoạ).</p>}
        {tb === 'speed' && <>
        <Fld label={`Tốc độ đoạn này${(+plan.speed || 1) !== 1 ? ` (nhân thêm tốc độ cả video ${plan.speed}×)` : ''}`}>
          <Sel
            value={String(L.segRate(plan, a))}
            onChange={(v: string) => {
              const ss = {...(plan.segSpeed || {})};
              Object.keys(ss).forEach((k) => Math.abs(+k - a) < 0.006 && delete ss[k]);
              if (+v !== 1) ss[L.segKey(a)] = +v;
              ctx.setP({segSpeed: Object.keys(ss).length ? ss : undefined});
            }}
            opts={L.RATES}
          />
        </Fld>
        <div className="spdq">
          {([['0.25', '🐢 Slow-mo sâu', 'mci'], ['0.5', '🐢 Slow-mo', 'blend'], ['1.5', '⏩ Tua 1,5×', ''], ['2', '⏩ Tua 2×', ''], ['4', '⏱ Timelapse 4×', ''], ['8', '⏱ 8×', ''], ['16', '⏱ 16×', ''], ['1', '↺ Thường', '']] as [string, string, string][]).map(([v, l, sm]) => (
            <button key={v} className={String(L.segRate(plan, a)) === v ? 'on' : ''} onClick={() => {
              const ss = {...(plan.segSpeed || {})};
              Object.keys(ss).forEach((k) => Math.abs(+k - a) < 0.006 && delete ss[k]);
              if (+v !== 1) ss[L.segKey(a)] = +v;
              let np: any = {...plan, segSpeed: Object.keys(ss).length ? ss : undefined};
              np = L.setSegOpt(np, 'segSmooth', a, sm);
              if (+v === 1) np = L.setSegOpt(L.setSegOpt(np, 'segAudio', a, ''), 'segSmooth', a, '');
              ctx.commit(np);
            }}>{l}</button>
          ))}
        </div>
        {L.rateOf(plan, a) !== 1 && (
          <p className="hint">Đoạn này phát {L.rateOf(plan, a)}× → dài {((b - a) / L.rateOf(plan, a)).toFixed(1)}s trên video xuất. Xem trước đã phát theo tốc độ{L.rateOf(plan, a) > 10 ? ' (tối đa 10× khi xem trước, bản xuất đúng ' + L.rateOf(plan, a) + '×)' : ''}; chữ/hiệu ứng trong đoạn cũng nhanh/chậm theo.</p>
        )}
        <div className="row2">
          <Fld label="Tiếng gốc đoạn này">
            <Sel value={L.segOpt(plan, 'segAudio', a)} onChange={(v: string) => ctx.commit(L.setSegOpt(plan, 'segAudio', a, v))}
              opts={[['', `Tự động (${L.segMutedP({...plan, segAudio: undefined}, a) ? 'đang tắt' : 'giữ'})`], ['keep', 'Giữ tiếng'], ['mute', 'Tắt tiếng']]} />
          </Fld>
          <Fld label="Làm mượt khi chậm">
            <Sel value={L.segOpt(plan, 'segSmooth', a)} onChange={(v: string) => ctx.commit(L.setSegOpt(plan, 'segSmooth', a, v))}
              opts={[['', 'Tự động (trộn khung)'], ['mci', 'Mượt nhất (xuất lâu hơn)'], ['blend', 'Trộn khung (nhẹ)'], ['off', 'Không']]} />
          </Fld>
        </div>
        <p className="hint">Tự động: chậm hơn 0,75× (slow-motion) hoặc nhanh hơn 2,5× (timelapse) thì tắt tiếng gốc cho khỏi méo — nhạc nền / voice vẫn giữ. Làm mượt chỉ thấy ở bản xuất.</p>
        <h4>Âm thanh đoạn này</h4>
        <Fld label="Âm lượng tiếng gốc">
          <Slide value={Math.round(+(L.segOpt(plan, 'segVol', a) || 1) * 100)} min={0} max={200} step={5}
            onChange={(v: number) => ctx.commit(L.setSegOpt(plan, 'segVol', a, v === 100 ? undefined : v / 100), 'sgv' + a)} show={(v: number) => (v ? v + '%' : 'tắt')} />
        </Fld>
        <div className="row2">
          <Fld label="To dần ở đầu (giây)">
            <Num value={+(L.segOpt(plan, 'segFadeIn', a) || 0)} onChange={(v: number) => ctx.commit(L.setSegOpt(plan, 'segFadeIn', a, v > 0 ? Math.min(v, b - a) : undefined))} />
          </Fld>
          <Fld label="Nhỏ dần ở cuối (giây)">
            <Num value={+(L.segOpt(plan, 'segFadeOut', a) || 0)} onChange={(v: number) => ctx.commit(L.setSegOpt(plan, 'segFadeOut', a, v > 0 ? Math.min(v, b - a) : undefined))} />
          </Fld>
        </div>
        <h4>Đường cong tốc độ</h4>
        <div className="ccgrid">
          {L.CURVE_LIST.map(([k, l, ic]) => (
            <button key={k || 'none'} className={'cccard' + (L.curveOf(plan, a) === k ? ' on' : '')} onClick={() => {
              const m = {...(plan.segCurve || {})};
              Object.keys(m).forEach((x) => Math.abs(+x - a) < 0.006 && delete m[x]);
              if (k) m[L.segKey(a)] = k;
              ctx.setP({segCurve: Object.keys(m).length ? m : undefined});
              if (k) ctx.previewRange(st[sel.i], st[sel.i] + b - a);
            }}>
              <div className="demo sm"><Ic n={ic} s={20} /></div>
              <small>{l}</small>
            </button>
          ))}
        </div>
        <SpeedBox ctx={ctx} />
        </>}
        {tb === 'base' && <SegXfBox ctx={ctx} a={a} />}
        {tb === 'base' && segs.length > 1 && (
          <div className="row" style={{marginBottom: 8}}>
            <button disabled={sel.i === 0} onClick={() => { commit(L.swapSegs(plan, dur0, sel.i - 1)); setSel({kind: 'seg', i: sel.i - 1}); }}>
              <Ic n="ArrowLeft" /> Đưa lên trước
            </button>
            <button disabled={sel.i >= segs.length - 1} onClick={() => { commit(L.swapSegs(plan, dur0, sel.i)); setSel({kind: 'seg', i: sel.i + 1}); }}>
              Đưa ra sau <Ic n="ArrowRight" />
            </button>
          </div>
        )}
        </div>
      </aside>
    );
  }
  if (sel.kind === 'sfx') return <SfxPanel ctx={ctx} i={sel.i} />;
  if (sel.kind === 'jsfx') return <JoinSfxPanel ctx={ctx} q={(sel as any).q} />;
  if (sel.kind === 'music') {
    return (
      <aside className="right">
        <h3>
          <Ic n="Music" /> Nhạc nền
        </h3>
        <p className="hint">Chỉnh ở tab Âm thanh bên trái.</p>
        <button className="danger" onClick={delSel}>
          <Ic n="Trash2" /> Bỏ nhạc nền
        </button>
      </aside>
    );
  }
  if (sel.kind === 'cap') {
    const pages = plan.captions;
    if (!Array.isArray(pages) || !pages[sel.i]) return <aside className="right"><p className="hint">Chọn câu phụ đề.</p></aside>;
    const pg = pages[sel.i];
    const s = pg[0].start, e = pg[pg.length - 1].end;
    const setPage = (np: any, key?: string) => commit((p: any) => ({...p, captions: p.captions.map((x: any, k: number) => (k === sel.i ? np : x))}), key);
    const retext = (txt: string) => {
      const ws = txt.split(/\s+/).filter(Boolean);
      if (!ws.length) return;
      const d = (e - s) / ws.length;
      setPage(ws.map((w, k) => ({w, start: L.r2(s + k * d), end: L.r2(s + (k + 1) * d)})), 'cap' + sel.i);
    };
    const retime = (ns: number, ne: number) => {
      if (ne - ns < 0.2) return;
      const k = (ne - ns) / Math.max(0.01, e - s);
      setPage(pg.map((w: any) => ({...w, start: L.r2(ns + (w.start - s) * k), end: L.r2(ns + (w.end - s) * k)})));
    };
    return (
      <aside className="right">
        <h3>
          <Ic n="Captions" /> Câu phụ đề
        </h3>
        <Fld label="Chữ (cách nhau bằng dấu cách; mỗi chữ sáng lên lần lượt)">
          <textarea rows={2} defaultValue={pg.map((w: any) => w.w).join(' ')} key={sel.i + ':' + s} onChange={(ev) => retext(ev.target.value)} />
        </Fld>
        <div className="row2">
          <Fld label="Bắt đầu">
            <Num value={s} onChange={(v: number) => retime(v, v + (e - s))} />
          </Fld>
          <Fld label="Kết thúc">
            <Num value={e} onChange={(v: number) => retime(s, v)} />
          </Fld>
        </div>
        <button className="danger" onClick={delSel}>
          <Ic n="Trash2" /> Xoá câu này
        </button>
      </aside>
    );
  }
  const el = plan.elements[sel.i];
  if (!el) return <aside className="right" />;
  if (el.type === 'sfx') return <SfxPanel ctx={ctx} i={sel.i} />;
  const i = sel.i;
  const fields = FIELDS[el.type] || [];
  const sfxOpts = [['', 'Không'], ...data.sfx.map((s: string) => [s, s]), ...data.assets.filter((a: any) => a.kind === 'audio').map((a: any) => [a.path, a.path.replace(/^assets\//, '')])];
  const field0 = (f: any) => {
    const [k, label, kind, a1, a2] = f;
    const v = el[k];
    const set = (val: any, key = k + i) => setEl(i, {[k]: val}, key);
    switch (kind) {
      case 'text': return <Fld key={k} label={label}><Txt value={v} onChange={set} /></Fld>;
      case 'json': return <Fld key={k} label={label}><JsonTxt value={v} onChange={(x: any) => set(x, undefined)} /></Fld>;
      case 'canh': {
        const ls: string[] = [...((data as any).canhList || [])];
        if (!(data as any).canhList && v) ls.push(v); // app cũ chưa gửi danh sách cảnh -> giữ cảnh đang dùng, không báo thiếu
        return (
          <Fld key={k} label={label}>
            <select value={v || ''} onChange={(e) => set(e.target.value, undefined)} className={v && !ls.includes(v) ? 'warn' : ''}>
              {v && !ls.includes(v) && <option value={v}>⚠ thiếu: {v}</option>}
              {ls.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
          </Fld>
        );
      }
      case 'area': return <Fld key={k} label={label}><Txt area value={v} onChange={(x: string) => (k === 'text' && el.hl ? setEl(i, {text: x, hl: L.remapHl(el.text || '', x, el.hl)}, k + i) : set(x))} /></Fld>;
      case 'grad': {
        const g: string[] = Array.isArray(v) ? v : [];
        const setG = (q: number, c: string) => { const n = [g[0] || '#FF3BCF', g[1] || '#3BD3FF']; n[q] = c; set(n, undefined); };
        return (
          <Fld key={k} label={label}>
            <div className="row" style={{gap: 6, alignItems: 'center'}}>
              <input type="color" value={g[0] || '#FF3BCF'} onChange={(e) => setG(0, e.target.value)} />
              <span>→</span>
              <input type="color" value={g[1] || '#3BD3FF'} onChange={(e) => setG(1, e.target.value)} />
              {g.length ? <button onClick={() => set(undefined, undefined)}>Bỏ</button> : <button onClick={() => set(['#FF3BCF', '#3BD3FF'], undefined)}>Bật</button>}
            </div>
          </Fld>
        );
      }
      case 'side': {
        // một bên của cảnh so sánh: dòng đầu = tên, (dòng "= giá trị" tuỳ chọn), các dòng sau = ý (bắt đầu bằng "-" = nhược điểm)
        const o = v || {};
        const txt = [o.name || '', ...(o.value ? ['= ' + o.value] : []), ...(o.items || []).map((x: any) => (typeof x === 'string' ? x : x.text))].join('\n');
        const parse = (x: string) => {
          const ls = x.split('\n');
          const name = (ls.shift() || '').trim();
          const vl = ls.find((q) => q.trim().startsWith('='));
          return {name, value: vl ? vl.trim().slice(1).trim() : undefined, items: ls.filter((q) => q.trim() && q !== vl).map((q) => q.trim())};
        };
        return el.kind === 'compare' ? <Fld key={k} label={label}><Txt area value={txt} onChange={(x: string) => set(parse(x))} /></Fld> : null;
      }
      case 'rows': {
        // dòng của cảnh dựng sẵn: "[Icon] Nhãn: giá trị" mỗi dòng (icon tuỳ chọn); cảnh so sánh dạng bảng: "Nhãn: A / B"
        const am = el.kind === 'amenities', cmp = el.kind === 'compare';
        const toTxt = (r: any) => (typeof r === 'string' ? r : `${r.icon ? '[' + r.icon + '] ' : ''}${r.label ?? r.text ?? ''}${cmp ? `: ${r.a ?? ''} / ${r.b ?? ''}` : (r.value ?? r.dist) != null ? ': ' + (r.value ?? r.dist) : ''}`);
        const txt = Array.isArray(v) ? v.map(toTxt).join('\n') : String(v || '').split(/\s*\|\s*/).join('\n');
        const parse = (x: string) =>
          x.split('\n').map((ln) => ln.trim()).filter(Boolean).map((ln) => {
            const m = ln.match(/^\[([^\]]+)\]\s*(.*)$/);
            const icon = m ? m[1].trim() : undefined;
            const rest = m ? m[2] : ln;
            const j = rest.indexOf(':');
            const lab = (j > 0 ? rest.slice(0, j) : rest).trim(), val = j > 0 ? rest.slice(j + 1).trim() : undefined;
            if (cmp) { const [a, b] = (val || '').split('/').map((q) => q.trim()); return {label: lab, a, b}; }
            return am ? {icon, text: lab, dist: val} : {icon, label: lab, value: val};
          });
        return <Fld key={k} label={label}><Txt area value={txt} onChange={(x: string) => set(parse(x))} /></Fld>;
      }
      case 'num': return <Fld key={k} label={label}><Num value={v ?? 0} onChange={(x: number) => set(Math.max(0, x), undefined)} /></Fld>;
      case 'trim': return isAV(el.src) ? <Fld key={k} label={label}><TrimBar el={el} i={i} ctx={ctx} /></Fld> : null;
      case 'num1': return <Fld key={k} label={label}><Num step={1} value={v ?? 1} onChange={(x: number) => set(Math.max(1, Math.round(x)), undefined)} /></Fld>;
      case 'sel': return <Fld key={k} label={label}><Sel value={v ?? a1[0][0]} onChange={(x: string) => set(x === '' ? undefined : x, undefined)} opts={a1} /></Fld>;
      case 'font': return <Fld key={k} label={label}><Sel value={v || ''} onChange={(x: string) => set(x || undefined, undefined)} opts={FONT_OPTS} /></Fld>;
      case 'chk': return <label key={k} className="chk"><input type="checkbox" checked={!!v} onChange={(e) => set(e.target.checked, undefined)} /> {label}</label>;
      case 'hl': return <Fld key={k} label={label}><Txt value={Array.isArray(v) ? v.join(', ') : v || ''} onChange={(x: string) => set(x.trim() ? x.split(',').map((y) => y.trim()).filter(Boolean) : undefined)} /></Fld>;
      case 'sticker':
        return (
          <Fld key={k} label={label}>
            <Txt value={v || ''} onChange={set} />
            <div className="icons">
              {EMOJIS.map((n) => (
                <button key={n} className={v === n ? 'on' : ''} onClick={() => set(n, undefined)} style={{fontSize: 18}}>
                  {n}
                </button>
              ))}
              {['ArrowDown', 'ArrowUp', 'ArrowRight', 'MoveDown', 'Hand', 'Heart', 'Star', 'Flame', 'Check', 'X', 'CircleAlert', 'Sparkles'].map((n) => (
                <button key={n} className={v === n ? 'on' : ''} title={n} onClick={() => set(n, undefined)}>
                  <Ic n={n} />
                </button>
              ))}
            </div>
          </Fld>
        );
      case 'range': return <Fld key={k} label={label}><Slide value={v ?? f[5] ?? 80} min={a1} max={a2} onChange={set} /></Fld>;
      case 'color': return <Fld key={k} label={label}><ColorPick value={v} theme={ctx.props?.theme} onChange={(c: string | undefined) => set(c, undefined)} /></Fld>;
      case 'y': return <Fld key={k} label={label}><Slide value={v ?? Math.round((L.DEFAULT_Y[el.type] ?? 600) * CV.h / 1920)} min={CV.h < 1920 ? 0 : 60} max={CV.h < 1920 ? CV.h - 40 : 1560} step={CV.h < 1920 ? 5 : 10} onChange={set} /></Fld>;
      case 'scale': return <Fld key={k} label={label}><Slide value={Math.round((v ?? 1.2) * 100)} min={105} max={200} step={5} onChange={(x: number) => set(x / 100)} show={(x: number) => x + '%'} /></Fld>;
      case 'frac': return <Fld key={k} label={label}><Slide value={Math.round((v ?? (k === 'x' ? 0.5 : 0.4)) * 100)} min={0} max={100} onChange={(x: number) => set(x / 100)} show={(x: number) => x + '%'} /></Fld>;
      case 'vol': return <Fld key={k} label={label}><Slide value={Math.round((v ?? 0) * 100)} min={0} max={100} step={5} onChange={(x: number) => set(x / 100)} show={(x: number) => (x ? x + '%' : 'tắt')} /></Fld>;
      case 'mfrac': return el.mask ? <Fld key={k} label={label}><Slide value={Math.round((v ?? 0.5) * 100)} min={0} max={100} onChange={(x: number) => set(x / 100)} show={(x: number) => x + '%'} /></Fld> : null;
      case 'msize': return el.mask && !String(el.mask).startsWith('split') ? <Fld key={k} label={label}><Slide value={Math.round((v ?? 1) * 100)} min={30} max={160} step={5} onChange={(x: number) => set(x / 100)} show={(x: number) => x + '%'} /></Fld> : null;
      case 'rate': return <Fld key={k} label={label}><Sel value={String(v ?? 1)} onChange={(x: string) => set(+x === 1 ? undefined : +x, undefined)} opts={L.RATES} /></Fld>;
      case 'arate': return (
        <Fld key={k} label={label}>
          <Sel value={String(v ?? 1)} onChange={(x: string) => {
            // đổi tốc độ -> độ dài khối đổi theo (cùng đoạn nhạc phát nhanh / chậm hơn)
            const r0 = el.rate && el.rate > 0 ? el.rate : 1, r1 = +x || 1;
            setEl(i, {rate: r1 === 1 ? undefined : r1, end: L.r2(el.start + ((el.end - el.start) * r0) / r1)});
          }} opts={L.ARATES} />
        </Fld>
      );
      case 'vol2': return <Fld key={k} label={label}><Slide value={Math.round((v ?? 1) * 100)} min={0} max={200} step={5} onChange={(x: number) => set(x / 100)} show={(x: number) => x + '%'} /></Fld>;
      case 'asset': return <Fld key={k} label={label}><AssetPick ctx={ctx} value={v} kind={el.type === 'audio' ? 'audio' : 'visual'} onChange={(x: string) => set(x, undefined)} /></Fld>;
      case 'icon':
        return (
          <Fld key={k} label={label}>
            <div className="icons">
              {ICON_LIST.map((n) => (
                <button key={n} className={v === n ? 'on' : ''} title={n} onClick={() => set(n, undefined)}>
                  <Ic n={n} />
                </button>
              ))}
            </div>
          </Fld>
        );
      case 'items': {
        const items = el.items || [];
        const setItems = (it: any, key?: string) => setEl(i, {items: it}, key);
        return (
          <Fld key={k} label={label}>
            <div className="items">
              {items.map((it: any, j: number) => (
                <div className="row" key={j}>
                  <input value={it.text} onChange={(e) => setItems(items.map((x: any, q: number) => (q === j ? {...x, text: e.target.value} : x)), 'it' + i + j)} />
                  <Num value={it.at} onChange={(x: number) => setItems(items.map((y: any, q: number) => (q === j ? {...y, at: x} : y)))} />
                  <button title="Hiện lúc vạch đỏ" onClick={() => setItems(items.map((y: any, q: number) => (q === j ? {...y, at: L.r2(t)} : y)))}>
                    <Ic n="Crosshair" />
                  </button>
                  <button title="Xoá dòng" onClick={() => setItems(items.filter((_: any, q: number) => q !== j))}>
                    <Ic n="X" />
                  </button>
                </div>
              ))}
              <button onClick={() => setItems([...items, {text: 'Ý mới', at: L.r2(Math.max(el.start, Math.min(el.end - 0.3, t)))}])}>
                <Ic n="Plus" /> Thêm dòng
              </button>
            </div>
          </Fld>
        );
      }
    }
    return null;
  };
  // mỗi trường có nút ↺ về mặc định (khi đã đổi khỏi mặc định)
  const field = (f: any) => {
    const node = field0(f);
    if (!node) return null;
    const k = f[0];
    const can = el[k] !== undefined && !NO_RESET.has(k) && f[2] !== 'asset';
    return (
      <div className="fwrap" key={k}>
        {node}
        {can && <button className="freset" title="Về mặc định (theo phong cách)" onClick={() => setEl(i, {[k]: undefined})}>↺</button>}
      </div>
    );
  };
  const T = el.type;
  const baseName = T === 'sticker' ? 'Nhãn dán' : T === 'broll' || T === 'pip' ? 'Video' : T === 'audio' ? 'Âm thanh' : T === 'zoom' || T === 'fx' ? 'Hiệu ứng' : T === 'map' || T === 'mapTour' ? 'Bản đồ' : T === 'orbit' ? 'Video' : T === 'canhAI' || T === 'blenderFx' ? 'Cảnh' : ['hieuUng', 'luoiLoang', 'mapBds', 'theNha'].includes(T) ? 'Nội dung' : 'Văn bản';
  const tabs: [string, string][] = [['base', baseName]];
  if (T === 'broll' || T === 'pip') tabs.push(['mask', 'Mặt nạ']);
  if (!['audio', 'zoom', 'fx'].includes(T)) tabs.push(['anim', 'Hoạt ảnh']);
  if (T === 'broll' || T === 'pip') tabs.push(['speed', 'Tốc độ']);
  if (T !== 'audio' && T !== 'dayBadge') tabs.push(['sound', 'Âm thanh']);
  const tb = tabs.some((x) => x[0] === itab) ? itab : 'base';
  const fAnim = (f: any) => T === 'broll' && (f[0] === 'transition' || f[0] === 'exit');
  const fSpeed = (f: any) => f[2] === 'rate';
  const fSound = (f: any) => f[0] === 'volume' && T !== 'audio';
  const fMask = (f: any) => String(f[0]).startsWith('mask');
  return (
    <aside className="right cc">
      <div className="cchead">
        <span className="sw" style={{background: TYPE_COLOR[el.type]}}>
          <Ic n={TYPE_ICON[el.type] || 'Square'} s={14} />
        </span>
        <b>{TYPE_NAME[el.type] || el.type}</b>
        <div className="grow" />
        <StyleClip ctx={ctx} el={el} i={i} />
        <button title="Nhân bản (Ctrl+D)" onClick={dupSel}>
          <Ic n="Copy" />
        </button>
        <button className="danger" title="Xoá (Delete)" onClick={delSel}>
          <Ic n="Trash2" />
        </button>
      </div>
      <div className="cctabbar">
        {tabs.map(([k, l]) => (
          <button key={k} className={tb === k ? 'on' : ''} onClick={() => setItab(k)}>{l}</button>
        ))}
      </div>
      <div className="ccpane">
        {tb === 'base' && (
          <>
            <div className="row2">
              <Fld label="Bắt đầu (s)">
                <div className="row">
                  <Num value={el.start} onChange={(v: number) => setEl(i, {start: L.r2(Math.max(0, Math.min(v, el.end - 0.2)))})} />
                  <button title="= vạch đỏ" onClick={() => setEl(i, {start: L.r2(Math.min(t, el.end - 0.2))})}>
                    <Ic n="Crosshair" />
                  </button>
                </div>
              </Fld>
              <Fld label="Kết thúc (s)">
                <div className="row">
                  <Num value={el.end} onChange={(v: number) => setEl(i, {end: L.r2(Math.min(L.baseDur(plan, dur0) + 600, Math.max(v, el.start + 0.2)))})} />
                  <button title="= vạch đỏ" onClick={() => setEl(i, {end: L.r2(Math.max(t, el.start + 0.2))})}>
                    <Ic n="Crosshair" />
                  </button>
                </div>
              </Fld>
            </div>
            {el.type === 'zoom' && <p className="hint">💡 Bấm lên khung xem trước để chọn điểm zoom (vd vào mặt người nói).</p>}
            <FieldSections fields={fields.filter((f) => !fAnim(f) && !fSpeed(f) && !fSound(f) && !fMask(f))} field={field} />
            {T === 'map' && <MapBox ctx={ctx} el={el} i={i} />}
            {T === 'orbit' && <OrbitBox ctx={ctx} el={el} i={i} />}
            {T === 'photo3d' && <Photo3DBox ctx={ctx} el={el} i={i} />}
            {T === 'object3d' && <Object3DBox ctx={ctx} el={el} i={i} />}
            {T === 'screen3d' && <Screen3DBox ctx={ctx} el={el} i={i} />}
            {T === 'mapTour' && <MapTourBox ctx={ctx} el={el} i={i} />}
            {(T === 'broll' || T === 'pip' || T === 'card3d') && <MediaXfBox ctx={ctx} el={el} i={i} />}
            {!['audio', 'zoom', 'fx'].includes(T) && <XfBox ctx={ctx} el={el} i={i} />}
            {!['audio', 'zoom', 'fx'].includes(T) && <BehindBox ctx={ctx} el={el} i={i} />}
            {T === 'fx' && <p className="hint">Hiệu ứng áp lên cả khung hình trong khoảng thời gian của khối (như track Hiệu ứng của CapCut). Chọn kiểu khác ở tab Hiệu ứng bên trái.</p>}
          </>
        )}
        {tb === 'mask' && (
          <>
            <div className="ccgrid">
              {L.MASKS.map(([k, l]) => (
                <button key={k || 'none'} className={'cccard' + ((el.mask || '') === k ? ' on' : '')} onClick={() => setEl(i, {mask: k || undefined})}>
                  <div className="demo sm"><span className={'mskdemo m-' + (k || 'none')} /></div>
                  <small>{l}</small>
                </button>
              ))}
            </div>
            {fields.filter((f) => fMask(f) && f[0] !== 'mask').map(field)}
          </>
        )}
        {tb === 'anim' && (
          <>
            {T === 'broll' && <p className="hint">Hiệu ứng chuyển cảnh khi ảnh/video trám hiện ra và biến mất.</p>}
            <FxBox ctx={ctx} el={el} i={i} />
          </>
        )}
        {tb === 'speed' && (
          <>
            {fields.filter(fSpeed).map(field)}
            <p className="hint">Tốc độ phát của riêng video trám / khung nổi này (ảnh tĩnh không đổi). Tốc độ cả video chính: chọn đoạn video trên timeline → tab Tốc độ.</p>
          </>
        )}
        {tb === 'sound' && (
          <>
            {fields.filter(fSound).map(field)}
            {el.text && (
              <button onClick={() => ttsInsert(ctx, String(el.text), '', 1, el.start)}><Ic n="AudioLines" /> Đọc chữ này bằng giọng AI</button>
            )}
            <Fld label="Tiếng hiệu ứng khi hiện">
              <SfxSel ctx={ctx} value={el.sfx || ''} onChange={(v: string) => { setEl(i, {sfx: v || undefined}); playSfx(v); }} />
            </Fld>
            {el.sfx && (
              <Fld label="Kêu lệch so với lúc hiện (giây · âm = kêu trước)">
                <div className="row">
                  <Num value={el.sfxOff ?? 0} step={0.05} onChange={(v: number) => setEl(i, {sfxOff: L.r2(Math.max(-el.start, v)) || undefined})} />
                  <button title="Kêu đúng vạch đỏ" onClick={() => setEl(i, {sfxOff: L.r2(Math.max(-el.start, t - el.start)) || undefined})}>
                    <Ic n="Crosshair" />
                  </button>
                </div>
              </Fld>
            )}
            {el.sfx && (
              <Fld label="Âm lượng hiệu ứng">
                <Slide value={Math.round((el.sfxVolume ?? plan.sfxVolume ?? 0.35) * 100)} min={0} max={100} step={5} onChange={(x: number) => setEl(i, {sfxVolume: x / 100}, 'sfxv' + i)} show={(x: number) => x + '%'} />
              </Fld>
            )}
          </>
        )}
      </div>
    </aside>
  );
}

/* ================= timeline ================= */
/* điểm dựng: mép khối, điểm nối đoạn video, mốc đánh dấu */
function editPoints(plan: any, dur0: number, total: number): number[] {
  const segs = L.segsOf(plan, dur0), st = L.segStarts(segs);
  const pts = [0, total, ...st, ...(plan.markers || []).map((m: any) => m.t)];
  (plan.elements || []).forEach((e: any) => e && !e.hidden && pts.push(e.start, e.end));
  return [...new Set(pts.map((x) => L.r2(x)))].sort((a, b) => a - b);
}
/* sao / dán khối (giữ khoảng cách giữa các khối; dán được sang dự án khác) */
/* sao nhiều mục ở nhiều hàng: khối, câu phụ đề sửa tay, tiếng hiệu ứng (tiếng gắn khối mà không sao khối -> dán thành khối tiếng riêng) */
function copyEls(plan: any, idx: number[], capIds: number[] = [], sfxIds: number[] = [], segIds: number[] = [], dur0 = 1): number {
  const els = idx.map((i) => plan.elements[i]).filter(Boolean);
  const caps = Array.isArray(plan.captions) ? capIds.map((q) => plan.captions[q]).filter((pg: any) => pg && pg.length) : [];
  const lone = sfxIds.filter((q) => !idx.includes(q)).map((q) => plan.elements[q]).filter((e: any) => e && e.sfx)
    .map((e: any) => {
      const at = e.type === 'sfx' ? e.start : e.start + (e.sfxOff || 0);
      return e.type === 'sfx' ? e : {type: 'sfx', start: at, end: at + 0.6, sfx: e.sfx, ...(e.sfxVolume != null ? {sfxVolume: e.sfxVolume} : {})};
    });
  const all = [...els, ...lone];
  // đoạn video: [a, b] theo video gốc + vị trí trên video xuất (để dán cả nhóm giữ đúng tương quan)
  const sg = L.segsOf(plan, dur0), sst = L.segStarts(sg);
  const segs = [...segIds].filter((q) => sg[q]).sort((x, y) => x - y).map((q) => ({a: sg[q][0], b: sg[q][1], os: sst[q], rate: L.segRate(plan, sg[q][0])}));
  const starts = [...all.map((e: any) => e.start), ...caps.map((pg: any) => pg[0].start), ...segs.map((x) => x.os)];
  if (!starts.length) return 0;
  const t0 = Math.min(...starts);
  const data = all.map((e: any) => {
    const c = JSON.parse(JSON.stringify(e));
    delete c._i;
    delete c.trackPts;
    c.start = L.r2(e.start - t0);
    c.end = L.r2(e.end - t0);
    if (Array.isArray(c.items)) c.items = c.items.map((it: any) => (it && typeof it.at === 'number' ? {...it, at: L.r2(it.at - t0)} : it));
    return c;
  });
  const cdata = caps.map((pg: any) => pg.map((w: any) => ({...w, start: L.r2(w.start - t0), end: L.r2(w.end - t0)})));
  const sdata = segs.map((x) => ({a: x.a, b: x.b, os: L.r2(x.os - t0), ...(x.rate !== 1 ? {rate: x.rate} : {})}));
  try { localStorage.setItem('elClip', JSON.stringify({v: 2, els: data, caps: cdata, segs: sdata, dur: dur0})); } catch {}
  return data.length + cdata.length + sdata.length;
}
function pasteEls(plan: any, t: number, total: number, dur0 = 1): {plan: any; idx: number[]; caps: number[]; segs: number[]} | null {
  let raw: any = [];
  try { raw = JSON.parse(localStorage.getItem('elClip') || '[]'); } catch {}
  const data: any[] = Array.isArray(raw) ? raw : raw.els || [];
  const cdata: any[] = Array.isArray(raw) ? [] : raw.caps || [];
  // đoạn video chỉ dán trong cùng dự án (cùng video gốc) — dự án khác bỏ qua phần đoạn video
  const sdata: any[] = Array.isArray(raw) || Math.abs((raw.dur || 0) - dur0) > 0.05 ? [] : (raw.segs || []).filter((x: any) => x.b <= dur0 + 0.01);
  if (!data.length && !cdata.length && !sdata.length) return null;
  let out = plan, segIdx: number[] = [], lim = total;
  if (sdata.length) {
    const r = L.insertSegs(plan, dur0, t, sdata);
    out = r.plan;
    segIdx = r.idx;
    lim = total + r.added;
  }
  const base = (out.elements || []).length;
  const add = data.map((c: any) => {
    const e = {...c, start: L.r2(Math.min(lim - 0.2, c.start + t)), end: L.r2(Math.min(lim + 600, c.end + t))};
    if (Array.isArray(e.items)) e.items = e.items.map((it: any) => (it && typeof it.at === 'number' ? {...it, at: L.r2(it.at + t)} : it));
    if (e.group) e.group = e.group + '-' + Math.round(t * 100);
    return e;
  }).filter((e: any) => e.end > e.start);
  out = {...out, elements: [...out.elements, ...add]};
  let capIdx: number[] = [];
  if (cdata.length && Array.isArray(out.captions)) {
    const newPgs = cdata.map((pg: any) => pg.map((w: any) => ({...w, start: L.r2(w.start + t), end: L.r2(w.end + t)}))).filter((pg: any) => pg[0].start < lim);
    const allPg = [...out.captions, ...newPgs].sort((a: any, b: any) => a[0].start - b[0].start);
    capIdx = newPgs.map((pg: any) => allPg.indexOf(pg));
    out = {...out, captions: allPg};
  }
  return {plan: out, idx: add.map((_: any, q: number) => base + q), caps: capIdx, segs: segIdx};
}
function KbHelp({onClose}: any) {
  const G: [string, [string, string][]][] = [
    ['Phát & di chuyển', [['Space', 'Phát / dừng'], ['← →', 'Lùi / tới 1 khung (Shift: 1 giây)'], ['↑ ↓', 'Nhảy tới điểm dựng trước / sau'], ['F', 'Xem toàn màn hình (Esc để thoát)'], ['M', 'Đánh dấu mốc tại vạch đỏ']]],
    ['Chỉnh sửa', [['S', 'Tách đoạn video tại vạch đỏ'], ['Delete', 'Xoá khối / đoạn đang chọn'], ['Ctrl/⌘ D', 'Nhân bản'], ['Ctrl/⌘ C · V', 'Sao / dán khối, phụ đề, tiếng, đoạn video (dán tại vạch đỏ; đoạn video chèn vào hàng Video)'], ['Ctrl/⌘ Z · Shift Z', 'Hoàn tác / làm lại'], ['Ctrl/⌘ S', 'Lưu'], [', .', 'Dời khối đang chọn 0,1 giây']]],
    ['Chọn & sắp xếp', [['Ctrl/⌘ A', 'Chọn mọi khối'], ['Shift/⌘ + bấm', 'Chọn thêm — khối, đoạn video, câu phụ đề, tiếng hiệu ứng (nhiều hàng cùng lúc)'], ['Kéo khung ở chỗ trống', 'Quét chọn nhiều mục ở nhiều hàng'], ['Ctrl/⌘ G · Shift G', 'Gộp nhóm / bỏ nhóm'], ['Ctrl/⌘ ] · [', 'Lên / xuống 1 lớp (Shift: trên / dưới cùng)'], ['Alt + mũi tên', 'Dời khối trên khung hình 2px (Shift: 20px)'], ['Alt khi kéo', 'Tạm tắt hút vào mốc'], ['Ctrl/⌘ + cuộn', 'Phóng to / thu nhỏ timeline']]],
  ];
  return (
    <div className="kbhelp" onClick={onClose}>
      <div className="box" onClick={(e) => e.stopPropagation()}>
        <div className="row" style={{alignItems: 'center'}}><b style={{flex: 1, fontSize: 16}}>⌨ Phím tắt</b><button onClick={onClose}><Ic n="X" /></button></div>
        {G.map(([g, rows]) => (
          <div key={g}>
            <h4>{g}</h4>
            <table><tbody>{rows.map(([k, d]) => <tr key={k}><td style={{width: 190}}>{k.split(' · ').map((x) => <kbd key={x}>{x}</kbd>)}</td><td>{d}</td></tr>)}</tbody></table>
          </div>
        ))}
      </div>
    </div>
  );
}
/** chặn lỗi hiển thị từng phần (khung hình / bảng thuộc tính / timeline): tự bỏ chọn rồi vẽ lại thay vì trắng / đen cả trình chỉnh sửa */
class Safe extends React.Component<{name: string; onReset: () => void; children: React.ReactNode}, {err: string; n: number; t: number}> {
  state = {err: '', n: 0, t: 0};
  static getDerivedStateFromError(e: any) {
    return {err: String(e?.message || e)};
  }
  componentDidCatch(e: any) {
    console.error('[editor] lỗi ở', this.props.name, e);
    const now = Date.now();
    const again = now - this.state.t < 1500;
    this.setState({n: again ? this.state.n + 1 : 1, t: now});
    if (!again || this.state.n < 2) {
      this.props.onReset();
      setTimeout(() => this.setState({err: ''}), 0);
    }
  }
  render() {
    if (!this.state.err) return this.props.children;
    return (
      <div style={{padding: 14, color: '#fca5a5', fontSize: 13}}>
        ⚠ Lỗi hiển thị ({this.props.name}). <button onClick={() => { this.props.onReset(); this.setState({err: '', n: 0}); }}>Khôi phục</button>
        <div style={{opacity: 0.6, marginTop: 6}}>{this.state.err.slice(0, 160)}</div>
      </div>
    );
  }
}

function Timeline({ctx, onResize}: any) {
  const {plan, props, data, total, dur0, t, seek, sel, setSel, live, commitFrom} = ctx;
  const [snapOn, setSnapOn] = useState(true);
  const [help, setHelp] = useState(false);
  const scrubT0 = useRef<number | null>(null);
  const [scrubOn, setScrubOn] = useState(() => localStorage.getItem('scrub') !== '0');
  const wrap = useRef<HTMLDivElement>(null);
  const [pps, setPps] = useState(0);
  const HEAD = 92;
  const lastTotal = useRef(total);
  useEffect(() => {
    // vừa mở, hoặc độ dài video đổi nhiều (cắt/ghép đoạn) -> co giãn lại cho vừa khung
    const changed = Math.abs(total - lastTotal.current) / Math.max(1, lastTotal.current) > 0.25;
    if ((!pps || changed) && wrap.current) setPps(Math.max(8, Math.min(300, (wrap.current.clientWidth - HEAD - 30) / Math.max(1, total))));
    lastTotal.current = total;
  }, [pps, total]);
  const k = pps || 20;
  const padT = Math.max(6, total * 0.12); // chừa chỗ sau cuối để kéo khối ra quá cuối video
  const W = (total + padT) * k + 60;

  const segs = L.segsOf(plan, dur0);
  const st = L.segStarts(segs);
  const els = plan.elements.map((e: any, i: number) => ({...e, i}));
  const fill = els.filter((e: any) => L.VISUAL.has(e.type));
  const gfx = els.filter((e: any) => !L.VISUAL.has(e.type) && e.type !== 'audio' && e.type !== 'zoom' && e.type !== 'sfx');
  const sfxName = (s: string) => ((data.sfxLib || []).find((x: any) => x.name === s)?.desc || s.replace(/^.*\//, '')).replace(/\s*[(,].*$/, '');
  const sfxEv = sfxEvents(props).map((ev, n) => ({...ev, start: ev.t, end: ev.t + Math.min(150, 24 + sfxName(ev.s).length * 6.2) / k, n}));
  /* kéo tiếng hiệu ứng: dời sfxOff (hoặc cả khối "sfx" đứng riêng) */
  const dragSfx = (ev: React.PointerEvent, it: any) => {
    if (ev.button !== 0) return;
    ev.preventDefault();
    ev.stopPropagation();
    if (it.kind === 'el' && (ev.shiftKey || ev.metaKey || ev.ctrlKey)) return togglePick(plan.elements[it.i]?.type === 'sfx' ? 'el' : 'sfx', it.i);
    if (it.kind === 'join') return setSel({kind: 'jsfx', q: it.q});
    if (it.kind === 'item') return setSel({kind: 'el', i: it.i});
    const pk = it.kind === 'el' && (plan.elements[it.i]?.type === 'sfx' ? ctx.selected.includes(it.i) : ctx.xsel.sfx.includes(it.i));
    if (pk && ctx.nMulti > 1) return groupDrag(ev, it.t);
    setSel({kind: 'sfx', i: it.i});
    playSfx(it.s, 0.6);
    const before = plan, x0 = ev.clientX, e0 = plan.elements[it.i];
    const snap = snapper(snapPts(), false);
    let moved = false;
    const mv = (e: PointerEvent) => {
      const dt = (e.clientX - x0) / k;
      if (!moved && Math.abs(e.clientX - x0) < 3) return;
      moved = true;
      const nt = Math.max(0, Math.min(total - 0.05, e.altKey ? it.t + dt : snap(it.t + dt)));
      const ne = e0.type === 'sfx' ? {...e0, start: L.r2(nt), end: L.r2(nt + (e0.end - e0.start))} : {...e0, sfxOff: L.r2(nt - e0.start) || undefined};
      if (ne.sfxOff === undefined) delete ne.sfxOff;
      live({...before, elements: before.elements.map((x: any, q: number) => (q === it.i ? ne : x))});
    };
    const up = () => {
      window.removeEventListener('pointermove', mv);
      window.removeEventListener('pointerup', up);
      if (moved) commitFrom(before, ctx.planRef.current);
    };
    window.addEventListener('pointermove', mv);
    window.addEventListener('pointerup', up);
  };
  const zms = els.filter((e: any) => e.type === 'zoom' || e.type === 'fx' || e.type === 'presenter');
  const clips = data.clips || [];
  const takeOf = (a: number) => {
    const c = clips.find((x: any) => a >= x.start - 0.05 && a < x.end);
    return c && clips.length > 1 ? (c.file || '').replace(/^.*\//, '').replace(/\.[^.]+$/, '') + ' · ' : '';
  };
  const aud = els.filter((e: any) => e.type === 'audio');
  /* LỚP: mỗi hàng = 1 lớp (hàng trên đè hàng dưới). Hàng "Người" = ranh giới: dưới nó là sau người */
  const capZ = L.capZOf(plan);
  const lyr = els.filter((e: any) => L.isLayerEl(e));
  const layerZs: number[] = ([...new Set(lyr.map((e: any) => L.zOfE(e) as number))] as number[]).sort((a, b) => b - a);
  const stackZs: number[] = [...new Set([...layerZs, ...(props.captions ? [capZ] : [])])];
  const zTop = Math.max(0, ...stackZs);
  const manual = Array.isArray(plan.captions);
  const pages: any[] = (props.captions || []).map((pg: any, i: number) => ({start: pg[0].start, end: pg[pg.length - 1].end, text: pg.map((w: any) => w.w).join(' '), i}));
  const have = new Set(data.assets.map((a: any) => a.path));

  /* hút vào mốc gần (giữ Alt để tắt) */
  const snapPts = (skip?: any) => {
    const pts = [0, total, t, ...st, ...st.map((s, q) => s + segs[q][1] - segs[q][0]), ...(plan.beats || []), ...(plan.markers || []).map((m: any) => m.t)];
    els.forEach((e: any) => e !== skip && e.i !== skip?.i && pts.push(e.start, e.end));
    pages.forEach((p) => pts.push(p.start));
    return pts;
  };
  const snapper = (pts: number[], alt0: boolean) => (x: number) => {
    const alt = alt0 || !snapOn;
    if (alt) return x;
    let best = x, bd = 8 / k;
    for (const p of pts) if (Math.abs(p - x) < bd) {
      bd = Math.abs(p - x);
      best = p;
    }
    return best;
  };

  /* CHỌN NHIỀU Ở NHIỀU HÀNG: khối đồ hoạ (picks) + đoạn video / câu phụ đề sửa tay / tiếng hiệu ứng gắn khối (xsel) */
  const X0 = () => ({seg: [...ctx.xsel.seg], cap: [...ctx.xsel.cap], sfx: [...ctx.xsel.sfx]});
  const applyPicks = (p: number[], x: {seg: number[]; cap: number[]; sfx: number[]}, prefer?: [string, number]) => {
    ctx.setPicks(p);
    ctx.setXsel(x);
    const last = (a: number[]) => a[a.length - 1];
    ctx.setSelRaw(
      p.length ? {kind: 'el', i: prefer && prefer[0] === 'el' && p.includes(prefer[1]) ? prefer[1] : last(p)}
        : x.cap.length ? {kind: 'cap', i: last(x.cap)} : x.seg.length ? {kind: 'seg', i: last(x.seg)} : x.sfx.length ? {kind: 'sfx', i: last(x.sfx)} : null,
    );
    return p.length + x.seg.length + x.cap.length + x.sfx.length;
  };
  const togglePick = (kind: 'el' | 'cap' | 'seg' | 'sfx', i: number) => {
    const x = X0();
    let p = [...ctx.selected];
    // gộp mục đang chọn đơn lẻ (đoạn video / câu phụ đề / tiếng) vào nhóm trước khi thêm
    if (sel?.kind === 'seg' && !x.seg.includes(sel.i)) x.seg.push(sel.i);
    if (sel?.kind === 'cap' && manual && !x.cap.includes(sel.i)) x.cap.push(sel.i);
    if (sel?.kind === 'sfx') {
      if (plan.elements[sel.i]?.type === 'sfx') { if (!p.includes(sel.i)) p.push(sel.i); }
      else if (!x.sfx.includes(sel.i)) x.sfx.push(sel.i);
    }
    const tg = (a: number[]) => (a.includes(i) ? a.filter((v) => v !== i) : [...a, i]);
    if (kind === 'el') p = tg(p);
    else x[kind] = tg(x[kind]);
    const n = applyPicks(p, x, [kind, i]);
    if (n > 1) ctx.say(`Đã chọn ${n} mục — kéo 1 mục để dời cả nhóm · Delete xoá · Ctrl+C sao`);
  };
  const moveGroup = (before: any, d: number, ids: number[], capIds: number[], sfxIds: number[]) => ({
    ...before,
    elements: before.elements.map((x: any, q: number) => {
      if (ids.includes(q)) {
        const ne = {...x, start: L.r2(x.start + d), end: L.r2(x.end + d)};
        if (x.items) ne.items = x.items.map((it: any) => (it && typeof it.at === 'number' ? {...it, at: L.r2(it.at + d)} : it));
        return ne;
      }
      if (sfxIds.includes(q)) {
        const ne = {...x, sfxOff: L.r2((x.sfxOff || 0) + d) || undefined};
        if (ne.sfxOff === undefined) delete ne.sfxOff;
        return ne;
      }
      return x;
    }),
    ...(capIds.length && Array.isArray(before.captions)
      ? {captions: before.captions.map((pg: any, q: number) => (capIds.includes(q) ? pg.map((w: any) => ({...w, start: L.r2(w.start + d), end: L.r2(w.end + d)})) : pg))}
      : {}),
  });
  /* kéo cả nhóm chọn ở nhiều hàng (khối + phụ đề + tiếng) — đoạn video ở hàng Video không dời (hàng chính liền mạch) */
  const groupDrag = (ev: React.PointerEvent, anchorT: number) => {
    const before = ctx.plan, x0 = ev.clientX;
    const ids = [...ctx.selected], capIds = Array.isArray(before.captions) ? [...ctx.xsel.cap] : [], sfxIds = ctx.xsel.sfx.filter((q: number) => !ids.includes(q));
    const lim = L.baseDur(before, dur0) + 600;
    const spans: number[][] = [
      ...ids.map((q) => [before.elements[q].start, before.elements[q].end]),
      ...capIds.map((q) => before.captions[q]).filter((pg: any) => pg && pg.length).map((pg: any) => [pg[0].start, pg[pg.length - 1].end]),
      ...sfxIds.map((q: number) => before.elements[q]).filter(Boolean).map((e: any) => [e.start + (e.sfxOff || 0), e.start + (e.sfxOff || 0) + 0.1]),
    ];
    if (!spans.length) return;
    const lo = Math.min(...spans.map((x) => x[0])), hi = Math.max(...spans.map((x) => x[1]));
    const pts = snapPts();
    let latest = before, moved = false;
    const mv = (e: PointerEvent) => {
      if (!moved && Math.abs(e.clientX - x0) < 3) return;
      moved = true;
      const sn = snapper(pts, e.altKey);
      let d = sn(anchorT + (e.clientX - x0) / k) - anchorT;
      d = Math.max(-lo, Math.min(lim - hi, d));
      latest = moveGroup(before, L.r2(d), ids, capIds, sfxIds);
      live(latest);
    };
    const up = () => {
      window.removeEventListener('pointermove', mv);
      window.removeEventListener('pointerup', up);
      if (moved && latest !== before) {
        commitFrom(before, latest);
        if (ctx.xsel.seg.length) ctx.say('Đã dời nhóm — đoạn video không dời theo (hàng Video liền mạch; kéo riêng đoạn để đổi thứ tự)');
      }
    };
    window.addEventListener('pointermove', mv);
    window.addEventListener('pointerup', up);
  };
  const drag = (ev: React.PointerEvent, kind: string, idx: number, mode: 'move' | 'l' | 'r') => {
    if (kind === 'el' && mode !== 'move') loadDur(ctx.plan.elements[idx]?.src);
    if (ev.button !== 0 && !(ev.button === 2 && ev.ctrlKey)) return; // Mac: Ctrl + bấm có thể báo là chuột phải
    ev.preventDefault();
    ev.stopPropagation();
    if ((kind === 'el' || kind === 'cap' || kind === 'seg') && (ev.shiftKey || ev.metaKey || ev.ctrlKey)) {
      // Shift / ⌘ + bấm: thêm / bớt vào nhóm đang chọn — được cả đoạn video, câu phụ đề, tiếng hiệu ứng
      if (kind === 'cap' && !manual) return ctx.say('Phụ đề đang tự động — bấm đúp hàng phụ đề để chuyển sang sửa tay rồi mới chọn từng câu');
      togglePick(kind as any, idx);
      return;
    }
    if (kind === 'el' && plan.elements[idx]?.locked) {
      setSel({kind, i: idx});
      ctx.say('Lớp đang khoá 🔒 — bấm ổ khoá ở đầu lớp để mở');
      return;
    }
    // nhóm có cả phụ đề / tiếng / đoạn video -> kéo theo kiểu nhóm nhiều hàng
    const inPick = kind === 'el' ? ctx.selected.includes(idx) : kind === 'cap' ? ctx.xsel.cap.includes(idx) : false;
    if (mode === 'move' && inPick && ctx.nMulti > ctx.selected.length && ctx.nMulti > 1) {
      if (kind === 'el') ctx.setSelRaw({kind: 'el', i: idx});
      return groupDrag(ev, kind === 'el' ? plan.elements[idx].start : plan.captions[idx][0].start);
    }
    const multi = kind === 'el' && mode === 'move' && ctx.selected.length > 1 && ctx.selected.includes(idx);
    if (multi) ctx.setSelRaw({kind: 'el', i: idx}); // giữ nguyên các khối đang chọn -> kéo cả nhóm
    else setSel(kind === 'music' ? {kind: 'music'} : {kind, i: idx});
    if (kind === 'seg' && mode === 'move') {
      // kéo đoạn video sang chỗ khác để đổi thứ tự (bấm không kéo = chọn)
      const blk = ev.currentTarget as HTMLElement;
      const box = blk.parentElement!.getBoundingClientRect();
      const x0 = ev.clientX;
      let movedS = false;
      const mv = (e: PointerEvent) => {
        if (Math.abs(e.clientX - x0) > 6) movedS = true;
        if (movedS) Object.assign(blk.style, {transform: `translateX(${e.clientX - x0}px)`, zIndex: '6', opacity: '.85'});
      };
      const up = (e: PointerEvent) => {
        window.removeEventListener('pointermove', mv);
        window.removeEventListener('pointerup', up);
        Object.assign(blk.style, {transform: '', zIndex: '', opacity: ''});
        if (!movedS) {
          if (t < st[idx] || t >= st[idx] + segs[idx][1] - segs[idx][0]) seek(st[idx] + 0.05);
          return;
        }
        const tu = (e.clientX - box.left) / k;
        let j = segs.findIndex((g: number[], q: number) => tu >= st[q] && tu < st[q] + g[1] - g[0]);
        if (j < 0) j = tu < 0 ? 0 : segs.length - 1;
        if (j === idx) return;
        let pl = ctx.plan, c = idx;
        while (c < j) pl = L.swapSegs(pl, dur0, c++);
        while (c > j) pl = L.swapSegs(pl, dur0, --c);
        ctx.commit(pl);
        setSel({kind: 'seg', i: j});
        ctx.say('Đã đổi thứ tự đoạn — đồ hoạ trong đoạn đi theo');
      };
      window.addEventListener('pointermove', mv);
      window.addEventListener('pointerup', up);
      return;
    }
    if (kind === 'music' || (kind === 'cap' && !manual)) {
      if (kind === 'cap') seek(pages[idx].start + 0.05);
      return;
    }
    // bấm chọn mà vạch đỏ đang ở ngoài khối -> nhảy tới khối để xem ngay
    const tgt = kind === 'el' ? els[idx] : kind === 'cap' ? pages[idx] : null;
    if (tgt && mode === 'move' && !multi && (t < tgt.start || t >= tgt.end)) seek(tgt.start + Math.min(0.6, (tgt.end - tgt.start) / 2));
    const ids: number[] = multi ? [...ctx.selected] : [idx];
    const before = ctx.plan;
    // kéo quá cuối video được: video tự kéo dài (đứng hình khung cuối), tối đa 10 phút
    const lim = L.baseDur(before, dur0) + 600;
    const ex0 = L.extraOf(before, dur0);
    const x0 = ev.clientX, y0 = ev.clientY;
    let latest = before, moved = false;
    let ztg: {z: number; row: HTMLElement; ins: boolean} | null = null;
    const pts = snapPts(kind === 'el' ? els[idx] : null);
    const layerDrop = kind === 'el' && mode === 'move' && L.isLayerEl(before.elements[idx]);
    const clearDrop = () => document.querySelectorAll('.trk.droptgt, .trk.dropins').forEach((r) => r.classList.remove('droptgt', 'dropins'));
    /* kéo lên / xuống giữa các hàng lớp: thả vào hàng = vào lớp đó; thả sát mép trên hàng = tạo lớp mới ở giữa */
    const findDrop = (cx: number, cy: number) => {
      const r = document.elementsFromPoint(cx, cy).map((x) => (x as HTMLElement).closest?.('.trk') as HTMLElement | null).find((x) => x && x.dataset.lk);
      if (!r) return null;
      const lk = r.dataset.lk, z = +(r.dataset.z || 0);
      if (lk === 'new') return {z: zTop + 1, row: r, ins: false};
      if (lk === 'person') {
        const bv = layerZs.filter((v) => v < 0);
        return {z: bv.length ? Math.max(...bv) / 2 : -10, row: r, ins: false};
      }
      const box = r.getBoundingClientRect();
      if (cy - box.top < 7) {
        const up = stackZs.filter((v) => v > z && (z < 0 ? v < 0 : true)).sort((a, b) => a - b)[0];
        return {z: up !== undefined ? (z + up) / 2 : z < 0 ? z / 2 : z + 1, row: r, ins: true};
      }
      return {z, row: r, ins: false};
    };
    const onMove = (e: PointerEvent) => {
      const vy = layerDrop && Math.abs(e.clientY - y0) > 12;
      if (!moved && Math.abs(e.clientX - x0) < 3 && !vy) return;
      moved = true;
      if (layerDrop) {
        clearDrop();
        ztg = vy ? findDrop(e.clientX, e.clientY) : null;
        if (ztg && ztg.z === L.zOfE(before.elements[idx])) ztg = null;
        if (ztg) ztg.row.classList.add(ztg.ins ? 'dropins' : 'droptgt');
      }
      const dt = (e.clientX - x0) / k;
      const sn = snapper(pts, e.altKey);
      if (kind === 'el') {
        const o = before.elements[idx];
        let s = o.start, en = o.end;
        if (mode === 'move') {
          const len = en - s;
          // kéo nhiều khối: giới hạn để không khối nào ra ngoài video
          const lo = Math.min(...ids.map((q) => before.elements[q].start)), hi = Math.max(...ids.map((q) => before.elements[q].end));
          let ns = Math.max(s - lo, Math.min(lim - hi + s, s + dt));
          const a = sn(ns), b = sn(ns + len) - len;
          ns = Math.abs(a - ns) <= Math.abs(b - ns) ? a : b;
          ns = Math.max(s - lo, Math.min(lim - hi + s, ns));
          const d = ns - s;
          latest = {
            ...before,
            elements: before.elements.map((x: any, q: number) => {
              if (!ids.includes(q)) return x;
              const ne = {...x, start: L.r2(x.start + d), end: L.r2(x.end + d)};
              if (x.items) ne.items = x.items.map((it: any) => ({...it, at: L.r2(it.at + d)}));
              return ne;
            }),
          };
        } else {
          const tr = trimable(o), rt = o.rate && o.rate > 0 ? o.rate : 1, f0 = o.from || 0, D = tr ? MDUR.get(o.src) || 0 : 0;
          if (mode === 'l') {
            s = Math.max(0, Math.min(en - 0.2, sn(s + dt)));
            if (tr && !o.loop) s = Math.max(s, o.start - f0 / rt);   // video trám: mép trái = cắt bớt đầu đoạn lấy, không lùi quá giây 0 của file
          } else {
            en = Math.min(lim, Math.max(s + 0.2, sn(en + dt)));
            if (tr && !o.loop && D > 0) en = Math.min(en, o.start + (D - f0) / rt);   // không kéo quá hết file
          }
          const ne: any = {...o, start: L.r2(s), end: L.r2(en)};
          if (tr && mode === 'l') { const nf = L.r2(Math.max(0, f0 + (s - o.start) * rt)); if (nf > 0.005) ne.from = nf; else delete ne.from; }
          latest = {...before, elements: before.elements.map((x: any, q: number) => (q === idx ? ne : x))};
        }
      } else if (kind === 'cap') {
        const pg = before.captions[idx];
        const s0 = pg[0].start, e0 = pg[pg.length - 1].end;
        let ns = s0, ne = e0;
        if (mode === 'move') {
          ns = Math.max(0, Math.min(total - (e0 - s0), sn(s0 + dt)));
          ne = ns + (e0 - s0);
        } else if (mode === 'l') ns = Math.min(e0 - 0.2, Math.max(0, sn(s0 + dt)));
        else ne = Math.max(s0 + 0.2, Math.min(total, sn(e0 + dt)));
        const f = (ne - ns) / Math.max(0.01, e0 - s0);
        const np = pg.map((w: any) => ({...w, start: L.r2(ns + (w.start - s0) * f), end: L.r2(ns + (w.end - s0) * f)}));
        latest = {...before, captions: before.captions.map((x: any, q: number) => (q === idx ? np : x))};
      } else if (kind === 'seg') {
        latest = L.trimSeg(before, dur0, idx, mode as any, dt);
      }
      live(latest);
    };
    const onUp = () => {
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      if (layerDrop) {
        clearDrop();
        if (ztg) {
          latest = L.setZ(latest, ids, ztg.z);
          ctx.say(ztg.z < 0 ? 'Đã đặt khối SAU người' : ztg.ins ? 'Đã tạo lớp mới cho khối' : 'Đã chuyển khối sang lớp khác');
        }
      }
      if (moved && latest !== before) {
        commitFrom(before, latest);
        const ex1 = L.extraOf(latest, dur0);
        if (ex1 > ex0 + 0.05) ctx.say(`Video kéo dài thêm ${ex1.toFixed(1)}s sau cuối — phần thêm đứng hình khung cuối (kéo khối về lại là tự thu ngắn)`);
        else if (ex1 < ex0 - 0.05 && ex1 <= 0.05) ctx.say('Đã bỏ phần kéo dài — video về đúng độ dài gốc');
      }
    };
    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
  };
  /* phần KÉO DÀI sau cuối video chính (đứng hình): kéo mép phải để đổi, bấm đúp để bỏ (nếu không khối nào cần) */
  const base = L.baseDur(plan, dur0);
  const need = Math.max(0, ...plan.elements.filter((e: any) => e && !e.hidden).map((e: any) => +e.end || 0)) - base;
  const dragTail = (ev: React.PointerEvent) => {
    if (ev.button !== 0) return;
    ev.preventDefault();
    ev.stopPropagation();
    const before = ctx.plan, x0 = ev.clientX, ex0 = L.extraOf(before, dur0);
    let latest = before;
    const mv = (e: PointerEvent) => {
      const v = Math.max(0, Math.min(600, ex0 + (e.clientX - x0) / k));
      latest = {...before, tail: v > 0.05 ? L.r2(v) : undefined};
      if (!latest.tail) delete latest.tail;
      live(latest);
    };
    const up = () => {
      window.removeEventListener('pointermove', mv);
      window.removeEventListener('pointerup', up);
      if (latest !== before) commitFrom(before, latest);
    };
    window.addEventListener('pointermove', mv);
    window.addEventListener('pointerup', up);
  };

  /* nhấn giữ chuột ở chỗ trống rồi kéo = quét chọn nhiều khối (giữ Shift / Ctrl / ⌘ để thêm vào chọn cũ);
     bấm không kéo = nhảy vạch đỏ tới đó + bỏ chọn */
  const [mq, setMq] = useState<{x: number; y: number; w: number; h: number} | null>(null);
  const marquee = (ev: React.PointerEvent) => {
    if (ev.button !== 0 && !(ev.button === 2 && ev.ctrlKey)) return;
    const inner = wrap.current?.querySelector('.tlin') as HTMLElement | null;
    if (!inner) return seekAt(ev);
    const tcBox = (ev.currentTarget as HTMLElement).getBoundingClientRect();
    const x0 = ev.clientX, y0 = ev.clientY;
    const add = ev.shiftKey || ev.ctrlKey || ev.metaKey;
    const base: number[] = add ? [...ctx.selected] : [];
    const xbase = add ? X0() : {seg: [] as number[], cap: [] as number[], sfx: [] as number[]};
    let moved = false;
    const mv = (e: PointerEvent) => {
      if (!moved && Math.hypot(e.clientX - x0, e.clientY - y0) < 5) return;
      moved = true;
      const l = Math.min(x0, e.clientX), r = Math.max(x0, e.clientX), tp = Math.min(y0, e.clientY), bt = Math.max(y0, e.clientY);
      const ib2 = inner.getBoundingClientRect();
      setMq({x: l - ib2.left, y: tp - ib2.top, w: r - l, h: bt - tp});
      const hit: number[] = [], hc: number[] = [], hs: number[] = [], hx: number[] = [];
      const over = (b: Element) => {
        const q = b.getBoundingClientRect();
        return q.left < r && q.right > l && q.top < bt && q.bottom > tp;
      };
      inner.querySelectorAll('.blk[data-k]').forEach((b) => {
        if (!over(b)) return;
        const kd = (b as HTMLElement).dataset.k, i = +(b as HTMLElement).dataset.i!;
        if (kd === 'el') hit.push(i);
        else if (kd === 'cap' && manual) hc.push(i);
        else if (kd === 'seg') hs.push(i);
      });
      inner.querySelectorAll('.blk.sfxm[data-sx="el"]').forEach((b) => {
        if (!over(b)) return;
        const i = +(b as HTMLElement).dataset.i!;
        if (plan.elements[i]?.type === 'sfx') hit.push(i);
        else hx.push(i);
      });
      const uq = (a: number[], b: number[]) => [...new Set([...a, ...b])];
      applyPicks(uq(base, hit), {seg: uq(xbase.seg, hs), cap: uq(xbase.cap, hc), sfx: uq(xbase.sfx, hx)});
    };
    const up = (e: PointerEvent) => {
      window.removeEventListener('pointermove', mv);
      window.removeEventListener('pointerup', up);
      setMq(null);
      if (!moved) {
        if (!add) setSel(null);
        seek(Math.max(0, Math.min(total, (e.clientX - tcBox.left) / k)));
      } else {
        const n = (inner.querySelectorAll('.blk.sel') || []).length;
        if (n > 1) ctx.say(`Đã chọn ${n} mục — kéo 1 mục để dời cả nhóm · Delete xoá · Ctrl+C sao`);
      }
    };
    window.addEventListener('pointermove', mv);
    window.addEventListener('pointerup', up);
  };
  const seekAt = (ev: React.PointerEvent) => {
    const box = (ev.currentTarget as HTMLElement).getBoundingClientRect();
    const go = (cx: number) => seek(Math.max(0, Math.min(total, (cx - box.left) / k)));
    go(ev.clientX);
    const mv = (e: PointerEvent) => go(e.clientX);
    const up = () => {
      window.removeEventListener('pointermove', mv);
      window.removeEventListener('pointerup', up);
    };
    window.addEventListener('pointermove', mv);
    window.addEventListener('pointerup', up);
  };

  /* tự cuộn theo vạch đỏ khi phát */
  useEffect(() => {
    const w = wrap.current;
    if (!w) return;
    const x = HEAD + t * k;
    if (x < w.scrollLeft + HEAD || x > w.scrollLeft + w.clientWidth - 40) w.scrollLeft = Math.max(0, x - HEAD - 40);
  }, [Math.floor(t * 2), k]);

  const step = k > 120 ? 0.5 : k > 50 ? 1 : k > 20 ? 2 : k > 8 ? 5 : 10;
  const ticks: number[] = [];
  for (let x = 0; x <= total + padT + 0.001; x += step) ticks.push(x);

  const isSel = (kind: string, i: number) =>
    kind === 'el' ? ctx.selected.includes(i) : (kind === 'cap' && ctx.xsel.cap.includes(i)) || (kind === 'seg' && ctx.xsel.seg.includes(i)) || (sel && sel.kind === kind && (sel as any).i === i);
  const block = (kind: string, it: any, lane: number, color: string, text: React.ReactNode, opts: any = {}) => {
    const editable = opts.editable !== false;
    return (
      <div
        key={kind + (it.i ?? 0)}
        className={'blk' + (isSel(kind, it.i) ? ' sel' : '') + (opts.cls ? ' ' + opts.cls : '') + (kind === 'el' && it.locked ? ' lock' : '') + (kind === 'el' && it.src && (it.end - it.start) * k > 70 ? ' hasthumb' : '')}
        style={{left: it.start * k, width: Math.max(4, (it.end - it.start) * k), top: 4 + lane * 26, background: color, ...(opts.style || {})}}
        data-k={kind}
        data-i={it.i}
        onPointerDown={(e) => drag(e, kind, it.i, 'move')}
        onContextMenu={(e) => e.preventDefault()}
        onDoubleClick={opts.dbl}
        title={opts.title}
      >
        {editable && !(kind === 'el' && it.locked) && <div className="h l" onPointerDown={(e) => drag(e, kind, it.i, 'l')} />}
        {kind === 'el' && it.src && (it.end - it.start) * k > 70 && <i className="thumb" style={{backgroundImage: `url(/api/video/${ENC}/clip-thumb?f=${encodeURIComponent(it.src)})`}} />}
        <span>{kind === 'el' && it.locked ? '🔒 ' : ''}{text}</span>
        {isSel(kind, it.i) && (it.end - it.start) * k > 90 && <em className="dur">{(it.end - it.start).toFixed(1)}s</em>}
        {kind === 'el' && Array.isArray(it.kf) && it.kf.map((q: any, n: number) => <i key={n} className="kfd" style={{left: q.t * k - 4}} />)}
        {editable && !(kind === 'el' && it.locked) && <div className="h r" onPointerDown={(e) => drag(e, kind, it.i, 'r')} />}
      </div>
    );
  };
  /* khoá cả lớp: khối không kéo / sửa nhầm được trên timeline & khung hình (bắt nhịp nhạc cũng bỏ qua) */
  const lock = (items: any[]) => {
    const on = items.length > 0 && items.every((e: any) => e.locked);
    return (
      <button className={'tkb' + (on ? ' off' : '')} title={on ? 'Mở khoá lớp này' : 'Khoá lớp này (không kéo / sửa nhầm)'} onPointerDown={(e) => e.stopPropagation()}
        onClick={() => ctx.commit((p: any) => ({...p, elements: p.elements.map((x: any, q: number) => (items.some((it: any) => it.i === q) ? (on ? (({locked, ...r}) => r)(x) : {...x, locked: true}) : x))}))}>
        <Ic n={on ? 'Lock' : 'LockOpen'} s={12} />
      </button>
    );
  };
  /* ẩn / hiện cả lớp (giống con mắt ở đầu track CapCut) — khối ẩn không hiện khi xem trước lẫn khi xuất */
  const eye = (items: any[]) => {
    const hid = items.length > 0 && items.every((e: any) => e.hidden);
    return (
      <button className={'tkb' + (hid ? ' off' : '')} title={hid ? 'Hiện lớp này' : 'Ẩn lớp này'} onPointerDown={(e) => e.stopPropagation()}
        onClick={() => ctx.commit((p: any) => ({...p, elements: p.elements.map((x: any, q: number) => (items.some((it: any) => it.i === q) ? (hid ? (({hidden, ...r}) => r)(x) : {...x, hidden: true}) : x))}))}>
        <Ic n={hid ? 'EyeOff' : 'Eye'} s={13} />
      </button>
    );
  };
  // nhãn khối trên timeline: biểu tượng loại (luôn thấy, kể cả khối hẹp) + tên; khối đủ rộng mới thêm "Loại ·"
  const lbl = (e: any, text: string) => {
    const w = (e.end - e.start) * k;
    return (
      <>
        {TYPE_ICON[e.type] && <Ic n={TYPE_ICON[e.type]} s={11} />}
        {e.sfx ? '♪ ' : ''}
        {w > 150 && TYPE_NAME[e.type] ? <small className="tlt">{TYPE_NAME[e.type]} · </small> : null}
        {text}
      </>
    );
  };
  const layerBlock = (e: any, ln: number) =>
    L.VISUAL.has(e.type)
      ? block('el', e, ln, TYPE_COLOR[e.type], lbl(e, elLabel(e) || '(chưa chọn file)'), {cls: !have.has(e.src) ? 'miss' : '', title: `${TYPE_NAME[e.type] || e.type}: ${elLabel(e) || ''}`})
      : block('el', e, ln, TYPE_COLOR[e.type], lbl(e, elLabel(e)), {title: `${TYPE_NAME[e.type] || e.type}: ${elLabel(e) || ''}`});
  const row = (key: string, name: React.ReactNode, icon: string, items: any[], render: (it: any, lane: number) => any, extra?: any, attrs: any = {}) => {
    const ln = L.lanes(items);
    const n = Math.max(1, ...ln.map((x) => x + 1));
    const {cls, ...rest} = attrs;
    return (
      <div className={'trk' + (cls ? ' ' + cls : '')} key={key} style={{height: n * 26 + 8}} {...rest}>
        <div className="th">
          <Ic n={icon} s={14} /> {name}
        </div>
        <div
          className="tc"
          onPointerDown={marquee}
          onContextMenu={(e) => e.preventDefault()}
          onDragOver={(e) => {
            e.preventDefault();
            (e.currentTarget as HTMLElement).classList.add('dragin');
          }}
          onDragLeave={(e) => (e.currentTarget as HTMLElement).classList.remove('dragin')}
          onDrop={(e) => {
            (e.currentTarget as HTMLElement).classList.remove('dragin');
            const box = (e.currentTarget as HTMLElement).getBoundingClientRect();
            ctx.dropFiles(e, Math.max(0, Math.min(total, (e.clientX - box.left) / k)), key);
          }}
        >
          {items.map((it, q) => render(it, ln[q]))}
          {extra}
        </div>
      </div>
    );
  };

  return (
    <div className="tl">
      {help && <KbHelp onClose={() => setHelp(false)} />}
      <div className="tlgrip" onPointerDown={onResize} title="Kéo để đổi chiều cao timeline" />
      <div className="tlbar">
        <button className="ib" title="Chọn (V)"><Ic n="MousePointer2" /></button>
        <i className="sep" />
        <button className="ib" onClick={ctx.doUndo} title="Hoàn tác (Ctrl+Z)"><Ic n="Undo2" /></button>
        <button className="ib" onClick={ctx.doRedo} title="Làm lại (Ctrl+Shift+Z)"><Ic n="Redo2" /></button>
        <i className="sep" />
        <button className="ib" onClick={ctx.split} title="Tách tại vạch đỏ (S) — tách thanh đang chọn (chọn nhiều thanh thì tách tất cả); không chọn gì thì tách video chính"><Ic n="Scissors" /></button>
        <button className="ib" onClick={ctx.delSel} disabled={!sel} title="Xoá (Delete)"><Ic n="Trash2" /></button>
        <button className="ib" onClick={ctx.dupSel} disabled={sel?.kind !== 'el'} title="Nhân bản (Ctrl+D)"><Ic n="Copy" /></button>
        <button className="ib" onClick={() => freezeAt(ctx)} title="Đóng băng hình tại vạch đỏ (2 giây)"><Ic n="Snowflake" /></button>
        <button className="ib" onClick={() => autoTrim(ctx)} title="Tự cắt khoảng lặng > 0,6s và từ đệm (à, ừm…) — chỉnh mức ở tab Điều chỉnh → Cắt"><Ic n="ScissorsLineDashed" /></button>
        <button className="ib" onClick={() => ctx.addEl('text', {text: 'Chữ mới'})} title="Thêm chữ tại vạch đỏ"><Ic n="Type" /></button>
        <button className="ib" onClick={() => { const i = ctx.addEl('sfx', {}, t); setSel({kind: 'sfx', i}); }} title="Thêm tiếng hiệu ứng tại vạch đỏ"><Ic n="AudioWaveform" /></button>
        <i className="sep" />
        <button className="ib" onClick={() => { const pts = editPoints(plan, dur0, total); const nx = [...pts].reverse().find((x) => x < t - 0.02); if (nx !== undefined) seek(nx); }} title="Tới điểm dựng trước (↑)"><Ic n="ChevronsLeft" /></button>
        <button className="ib" onClick={() => { const pts = editPoints(plan, dur0, total); const nx = pts.find((x) => x > t + 0.02); if (nx !== undefined) seek(nx); }} title="Tới điểm dựng sau (↓)"><Ic n="ChevronsRight" /></button>
        <button className="ib" onClick={() => {
          const ms: any[] = plan.markers || [];
          const hit = ms.findIndex((x: any) => Math.abs(x.t - t) < 0.15);
          ctx.commit((p: any) => ({...p, markers: hit >= 0 ? ms.filter((_: any, q: number) => q !== hit) : [...ms, {t: L.r2(t)}].sort((a: any, b: any) => a.t - b.t)}));
        }} title="Đánh dấu mốc tại vạch đỏ (M) — bấm đúp mốc trên thước để ghi chú cho Claude"><Ic n="Flag" /></button>
        <div className="grow" />
        <button className={'ib' + (scrubOn ? ' on' : '')} onClick={() => setScrubOn((v) => (localStorage.setItem('scrub', v ? '0' : '1'), !v))} title={scrubOn ? 'Đang bật: rê chuột trên thước thời gian để xem nhanh (bấm để tắt)' : 'Bật xem nhanh khi rê chuột trên thước thời gian'}><Ic n="ScanEye" /></button>
        <button className="ib" onClick={() => setHelp(true)} title="Phím tắt"><Ic n="Keyboard" /></button>
        <button className={'ib' + (snapOn ? ' on' : '')} onClick={() => setSnapOn(!snapOn)} title={snapOn ? 'Đang bật hút vào mốc (bấm để tắt)' : 'Đang tắt hút (bấm để bật)'}><Ic n="Magnet" /></button>
        <i className="sep" />
        <button className="ib" onClick={() => setPps((p) => Math.max(6, (p || k) * 0.8))} title="Thu nhỏ"><Ic n="ZoomOut" /></button>
        <input type="range" min={6} max={300} value={k} onChange={(e) => setPps(+e.target.value)} />
        <button className="ib" onClick={() => setPps((p) => Math.min(300, (p || k) * 1.25))} title="Phóng to"><Ic n="ZoomIn" /></button>
        <button className="ib" onClick={() => wrap.current && setPps(Math.max(6, (wrap.current.clientWidth - HEAD - 30) / Math.max(1, total)))} title="Vừa khung"><Ic n="Maximize" /></button>
      </div>
      <div className="tlwrap" ref={wrap} onWheel={(e) => {
        if (e.ctrlKey || e.metaKey) {
          e.preventDefault();
          setPps((p) => Math.max(6, Math.min(300, (p || k) * (e.deltaY < 0 ? 1.15 : 0.87))));
        }
      }}>
        <div className="tlin" style={{width: W + HEAD}}>
          <div className="ruler">
            <div className="th" />
            <div className="tc" onPointerDown={(e) => { scrubT0.current = null; seekAt(e); }}
              onMouseMove={(e) => {
                // rê chuột trên thước = xem nhanh khung hình ở đó (rời chuột thì vạch đỏ về chỗ cũ)
                if (!scrubOn || e.buttons || ctx.playing) return;
                if (scrubT0.current == null) scrubT0.current = t;
                const box = (e.currentTarget as HTMLElement).getBoundingClientRect();
                seek(Math.max(0, Math.min(total, (e.clientX - box.left) / k)));
              }}
              onMouseLeave={() => { if (scrubT0.current != null) { seek(scrubT0.current); scrubT0.current = null; } }}>
              {ticks.map((x) => (
                <div key={x} className="tick" style={{left: x * k}}>
                  <span>{fmt(x).replace(/^00:/, '')}</span>
                </div>
              ))}
              {(plan.beats || []).map((x: number, n: number) => <i key={'b' + n} className="beat" style={{left: x * k}} />)}
              {(plan.markers || []).map((m: any, n: number) => (
                <div key={'m' + n} className="mk" style={{left: m.t * k}} title={(m.label ? m.label + ' — ' : '') + 'bấm: tới mốc · bấm đúp: ghi chú · chuột phải: xoá'}
                  onPointerDown={(e) => { e.stopPropagation(); seek(m.t); }}
                  onDoubleClick={async (e) => {
                    e.stopPropagation();
                    const v = await askText('Ghi chú cho mốc này (vd "chèn ảnh mặt bằng", "cắt bớt đoạn này") — Claude đọc được khi sửa:', m.label || '');
                    if (v === null) return;
                    ctx.commit((p: any) => ({...p, markers: (p.markers || []).map((x: any, q: number) => (q === n ? {...x, label: v.trim() || undefined} : x))}));
                  }}
                  onContextMenu={(e) => { e.preventDefault(); ctx.commit((p: any) => ({...p, markers: (p.markers || []).filter((_: any, q: number) => q !== n)})); }}>
                  <b>{m.label || '◆'}</b>
                </div>
              ))}
            </div>
          </div>
          {row('new', '', 'Plus', [], () => null, <div className="newlyr">＋ Kéo khối lên đây = tạo lớp mới trên cùng</div>, {'data-lk': 'new', cls: 'thin'})}
          {(() => {
            const rows: any[] = [];
            const capRow = () => row('cap', 'Phụ đề', 'Captions', pages, (p, ln) =>
            block('cap', p, ln, manual ? '#475569' : '#3f3f46', p.text, {
              editable: manual,
              cls: manual ? '' : 'auto',
              title: manual ? 'Kéo để dời, bấm để sửa chữ' : 'Phụ đề tự động — bấm đúp để chuyển sang sửa tay',
              dbl: manual ? undefined : () => confirm('Chuyển phụ đề sang chế độ sửa tay từng câu?') && ctx.commit((pl: any) => ({...pl, captions: L.autoPages(pl, data)})),
            }), undefined, {'data-lk': 'cap', 'data-z': capZ, cls: 'caprow'},
          );
            let capDone = !props.captions;
            let n = 0;
            const front = layerZs.filter((z) => z > 0), back = layerZs.filter((z) => z < 0);
            const nTot = front.length;
            for (const z of front) {
              if (!capDone && capZ > z) {
                rows.push(capRow());
                capDone = true;
              }
              n++;
              const items = lyr.filter((e: any) => L.zOfE(e) === z);
              const allFill = items.every((e: any) => L.VISUAL.has(e.type));
              rows.push(row('z' + z, <><span title={`Lớp ${nTot - n + 1} (số càng lớn càng nằm trên) · z=${z}`}>Lớp {nTot - n + 1}</span>{eye(items)}{lock(items)}</>, allFill ? 'Images' : 'Layers', items, (e, ln) => layerBlock(e, ln), undefined, {'data-lk': 'layer', 'data-z': z, cls: items.every((e: any) => e.hidden) ? 'hid' : ''}));
            }
            if (!capDone) rows.push(capRow());
            rows.push(
              <div className="trk person" key="person" data-lk="person" style={{height: 26}}>
                <div className="th"><Ic n="UserRound" s={14} /> Người</div>
                <div className="tc"><div className="personbar">Người nói (đã tách nền) — kéo khối xuống dưới dòng này để đặt SAU người</div></div>
              </div>,
            );
            back.forEach((z, q) => {
              const items = lyr.filter((e: any) => L.zOfE(e) === z);
              rows.push(row('z' + z, <><span title={`Sau người · z=${z}`}>Sau {q + 1}</span>{eye(items)}{lock(items)}</>, 'Layers', items, (e, ln) => layerBlock(e, ln), undefined, {'data-lk': 'layer', 'data-z': z, cls: 'behind' + (items.every((e: any) => e.hidden) ? ' hid' : '')}));
            });
            return rows;
          })()}
          {row('seg', <>Video <button className={'tkb' + (plan.videoVolume === 0 ? ' off' : '')} title={plan.videoVolume === 0 ? 'Bật tiếng gốc' : 'Tắt tiếng gốc'} onPointerDown={(e) => e.stopPropagation()} onClick={() => ctx.setP({videoVolume: plan.videoVolume === 0 ? undefined : 0})}><Ic n={plan.videoVolume === 0 ? 'VolumeX' : 'Volume2'} s={13} /></button></>, 'Film', segs.map(([a, b]: number[], q: number) => ({start: st[q], end: st[q] + b - a, i: q, a, b})), (it, ln) =>
            block('seg', it, ln, '#1f3a40', `${L.curveOf(plan, it.a) ? '〰 ' : ''}${L.rateOf(plan, it.a) !== 1 ? '⏩' + L.rateOf(plan, it.a) + '× · ' : ''}${takeOf(it.a)}${it.a.toFixed(1)}–${it.b.toFixed(1)}s`, {
              title: 'Kéo 2 mép để cắt bớt, chọn rồi Delete để xoá đoạn',
              style: {
                backgroundImage: `url(/api/video/${ENC}/strip), url(/api/video/${ENC}/wave)`,
                backgroundSize: `${dur0 * k}px 38px, ${dur0 * k}px 16px`,
                backgroundPosition: `${-it.a * k}px 0, ${-it.a * k}px 100%`,
                backgroundRepeat: 'repeat-y, no-repeat',
              },
            }),
            segs.slice(0, -1).map((g: number[], q: number) => {
              const ty = joinType(segs as any, q, plan.transition || 'auto', plan.joinFx, plan.clipBounds || data.clips);
              const x = (st[q] + g[1] - g[0]) * k;
              return (
                <div key={'j' + q} className={'join j-' + ty} style={{left: x}} title={`Điểm nối ${q + 1}: ${(L.JOIN_FX.find((z) => z[0] === ty) || ['', ty])[1]} — bấm để đổi`}
                  onPointerDown={(e) => { e.stopPropagation(); setSel({kind: 'seg', i: q}); }}>
                  {({zoom: 'Z', fade: 'M', cut: '', flash: '⚡', whip: '»', slide: '→', up: '↑', zoomin: '◎', blur: '~'} as any)[ty]}
                </div>
              );
            }).concat(total > base + 0.05 ? [
              <div key="tail" className="blk tailblk" style={{left: base * k, width: Math.max(6, (total - base) * k), top: 4}}
                title={`Video kéo dài ${(total - base).toFixed(1)}s sau cuối, đứng hình khung cuối${need > 0.05 ? ` (cần ít nhất ${need.toFixed(1)}s cho các khối đang nằm quá cuối)` : ''} — kéo mép phải để đổi, bấm đúp để bỏ`}
                onPointerDown={(e) => { e.stopPropagation(); seek(base + Math.min(0.5, (total - base) / 2)); }}
                onDoubleClick={() => { ctx.setP({tail: undefined}); ctx.say(need > 0.05 ? `Còn ${need.toFixed(1)}s kéo dài vì có khối nằm quá cuối video` : 'Đã bỏ phần kéo dài'); }}>
                <span>⏸ Đứng hình · {(total - base).toFixed(1)}s</span>
                <div className="h r" onPointerDown={dragTail} />
              </div>,
            ] : [
              <button key="tailadd" className="tailadd" style={{left: base * k + 4}} title="Kéo dài video thêm (đứng hình khung cuối) — vd để chèn voice / màn kết dài hơn video"
                onPointerDown={(e) => e.stopPropagation()} onClick={() => { ctx.setP({tail: 2}); ctx.say('Đã kéo dài video thêm 2s (đứng hình khung cuối) — kéo mép phải khối "Đứng hình" để đổi'); }}>⇥</button>,
            ]),
            {cls: 'main'},
          )}
          {row('zoom', 'Hiệu ứng', 'Wand', zms, (e, ln) => block('el', e, ln, TYPE_COLOR[e.type], (e.sfx ? '♪ ' : '') + (e.type === 'fx' ? '✦ ' + ((L.FRAME_FX.find((x) => x[0] === e.style) || ['', e.style])[1]) : e.type === 'presenter' ? elLabel(e) : 'Zoom · ' + elLabel(e))))}
          {row('sfx', 'SFX', 'AudioWaveform', sfxEv, (it, ln) => {
            const on = (it.kind === 'el' && sel?.kind === 'sfx' && (sel as any).i === it.i) || (it.kind === 'join' && sel?.kind === 'jsfx' && (sel as any).q === it.q) ||
              (it.kind === 'el' && (ctx.xsel.sfx.includes(it.i) || (plan.elements[it.i]?.type === 'sfx' && ctx.selected.includes(it.i))));
            const e = it.i != null ? plan.elements[it.i] : null;
            return (
              <div key={'sx' + it.n} className={'blk sfxm k-' + it.kind + (on ? ' sel' : '')} style={{left: it.start * k, width: (it.end - it.start) * k, top: 4 + ln * 26}} data-sx={it.kind} data-i={it.i}
                onPointerDown={(ev) => dragSfx(ev, it)}
                title={it.kind === 'join' ? `Tiếng ở điểm nối ${it.q + 1}: ${sfxName(it.s)} — bấm để đổi / tắt` : it.kind === 'item' ? 'Tiếng "ding" của dòng checklist — bấm để chọn checklist' : `${sfxName(it.s)}${e && e.type !== 'sfx' ? ' · của ' + (TYPE_NAME[e.type] || e.type) + ': ' + elLabel(e) : ''} — kéo để dời, bấm để đổi / xoá`}>
                <span>{it.kind === 'join' ? '⇄ ' : '♪ '}{sfxName(it.s)}</span>
              </div>
            );
          }, <button className="tladd" title="Thêm tiếng hiệu ứng tại vạch đỏ" onPointerDown={(e) => e.stopPropagation()} onClick={() => { const i = ctx.addEl('sfx', {}, t); setSel({kind: 'sfx', i}); }} style={{left: t * k + 6}}>+</button>)}
          {row(
            'aud',
            'Âm thanh',
            'Music',
            [...aud, ...(plan.music?.src ? [{start: 0, end: total, i: -1, music: true}] : [])],
            (e, ln) =>
              e.music
                ? (
                  <div key="music" className={'blk music' + (sel?.kind === 'music' ? ' sel' : '')} style={{left: 0, width: total * k, top: 4 + ln * 26}} onPointerDown={(ev) => drag(ev, 'music', 0, 'move')}>
                    <span>♫ Nhạc nền: {plan.music.src.split('/').pop()} · {Math.round((plan.music.volume ?? 0.15) * 100)}%</span>
                  </div>
                )
                : block('el', e, ln, TYPE_COLOR.audio, (e.bgm ? '♫ Nhạc: ' : '♪ ') + (elLabel(e) || '(chưa chọn file)') + (e.rate && e.rate !== 1 ? ` · ${e.rate}×` : ''), {cls: !have.has(e.src) ? 'miss' : ''}),
          )}
          <div className="ph" style={{left: HEAD + t * k}} />
          {mq && <div className="mq" style={{left: mq.x, top: mq.y, width: mq.w, height: mq.h}} />}
        </div>
      </div>
    </div>
  );
}

createRoot(document.getElementById('root')!).render(<App />);
