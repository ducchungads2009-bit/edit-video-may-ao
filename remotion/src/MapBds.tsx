/* Khối BẢN ĐỒ BĐS KỂ CHUYỆN (`mapBds`) — kiểu video "nhà phố trên bản đồ vệ tinh" + "radar / bán kính":
   nền ảnh vệ tinh nét cao (Esri World Imagery) làm tối nhẹ, camera bay từ toàn thành phố xuống phường, tô ranh giới phường +
   chữ tên phường to nghiêng, ghim có THẺ ẢNH căn nhà, đường đi phát sáng tới từng địa điểm (thẻ ảnh + bảng tên), làm sáng trục
   đường kèm bảng tên đường, RADAR quét quanh dự án, VÒNG BÁN KÍNH 1 / 3 / 5 km có nhãn.
   element: {type: 'mapBds',
     places: [{name, lng, lat, img?, sub?, label?}]   điểm đầu = căn nhà / dự án (img = ảnh nhà), sau = địa điểm (img, sub dòng nhỏ, label "8 phút")
     paths?: [[lng, lat]...][]                       đường bộ tới từng địa điểm (ban_do.py --bds tự tính)
     area?: {name, geo, color?, label?: false, rotate?}  ranh giới phường / khu (geo GeoJSON Polygon|MultiPolygon)
     roads?: [{name, geo}]                            trục đường cần làm sáng (geo LineString|MultiLineString)
     radar?: true | {km?, turns?}                     radar quét (km = bán kính, mặc định = vòng đầu × 1,4 hoặc 1,5 km)
     rings?: [1, 3, 5]                                vòng bán kính (km); centerLabel?: "TÂM DỰ ÁN"
     order?: ['area','pin','routes','roads','radar','rings']   thứ tự các đoạn (bỏ bớt = không chiếu); thời lượng tự chia theo khối
     basemap?: 'esri' | 'eox' | 'toi', dim?: 0..1 (làm tối nền, mặc định 0.3), color? (màu nhấn đường đi)} */
import React, {useEffect, useRef, useState} from 'react';
import {AbsoluteFill, Img, continueRender, delayRender, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import * as mlNS from 'maplibre-gl';
import {FR} from './frame';
import {mediaSrc} from './Media';
import {merc, unmerc, sliceLine} from './MapBlock';
import {screenAngle} from './mapfx';
const maplibregl: any = (mlNS as any).Map ? mlNS : ((mlNS as any).default?.Map ? (mlNS as any).default : ((globalThis as any).maplibregl || mlNS));

type LL = [number, number];
type Place = {name: string; lng: number; lat: number; img?: string; sub?: string; label?: string};
type Geo = {type: string; coordinates: any};
export type MapBdsEl = {
  places?: Place[];
  paths?: (LL[] | null)[];
  area?: {name?: string; geo?: Geo; color?: string; label?: boolean; rotate?: number};
  roads?: {name?: string; geo?: Geo}[];
  radar?: boolean | {km?: number; turns?: number};
  rings?: number[];
  centerLabel?: string;
  order?: string[];
  basemap?: string;
  dim?: number;
  color?: string;
};

const ESRI = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}';
const EOX = 'https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg';
const HEAD = '"Montserrat", "Be Vietnam Pro", sans-serif';
const BODY = '"Be Vietnam Pro", sans-serif';
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const io = (x: number) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const outBack = (x: number) => (x <= 0 ? 0 : x >= 1 ? 1 : 1 + 2.4 * Math.pow(x - 1, 3) + 1.4 * Math.pow(x - 1, 2));
const outCubic = (x: number) => 1 - Math.pow(1 - Math.max(0, Math.min(1, x)), 3);
const pr = (t: number, a: number, d: number) => Math.max(0, Math.min(1, d > 0 ? (t - a) / d : t >= a ? 1 : 0));
const mpp = (lat: number, z: number) => (40075016.686 * Math.cos((lat * Math.PI) / 180)) / (512 * Math.pow(2, z));

const rings0 = (g?: Geo): LL[][] => (!g ? [] : g.type === 'Polygon' ? [g.coordinates[0]] : g.type === 'MultiPolygon' ? g.coordinates.map((p: any) => p[0]) : []);
const lines0 = (g?: Geo): LL[][] => (!g ? [] : g.type === 'LineString' ? [g.coordinates] : g.type === 'MultiLineString' ? g.coordinates : g.type === 'Polygon' ? [g.coordinates[0]] : []);
const bboxOf = (pts: LL[]) => {
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  return [[Math.min(...xs), Math.min(...ys)], [Math.max(...xs), Math.max(...ys)]] as [LL, LL];
};

type Cam = {c: LL; z: number; p: number; b: number};
type Seg = {k: string; i?: number; a: number; d: number};

export const MapBds: React.FC<{e: MapBdsEl; dur: number}> = ({e, dur}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = f / fps, T = dur / fps;
  const box = useRef<HTMLDivElement>(null);
  const [map, setMap] = useState<any>(null);
  const [cams, setCams] = useState<Record<string, Cam> | null>(null);
  const [fail, setFail] = useState('');
  const [, tick] = useState(0);
  const W = FR.w, H = FR.h;
  const places = (e.places || []).filter((p) => isFinite(p.lng) && isFinite(p.lat));
  const home = places[0];
  const pois = places.slice(1);
  const ACC = e.color || '#FFF2A8';
  const areaRings = rings0(e.area?.geo);
  const roads = (e.roads || []).filter((r) => lines0(r.geo).length);
  const ringsKm = (e.rings || []).filter((x) => x > 0).sort((a, b) => a - b);
  const radarKm = typeof e.radar === 'object' && e.radar.km ? e.radar.km : ringsKm.length ? ringsKm[0] * 1.4 : 1.5;

  /* ---- dòng thời gian: chia khối thành các đoạn theo trọng số ---- */
  const want = (e.order && e.order.length ? e.order : ['area', 'pin', 'routes', 'roads', 'radar', 'rings']).filter((k) =>
    k === 'area' ? areaRings.length : k === 'routes' ? pois.length : k === 'roads' ? roads.length : k === 'radar' ? !!e.radar : k === 'rings' ? ringsKm.length : k === 'pin');
  const raw: {k: string; i?: number; w: number}[] = [{k: 'intro', w: 1.5}];
  for (const k of want) {
    if (k === 'routes') pois.forEach((_, i) => raw.push({k: 'route', i, w: 2.1}));
    else raw.push({k, w: k === 'area' ? 2.1 : k === 'pin' ? 1.7 : k === 'roads' ? 2.2 : k === 'radar' ? 2.4 : 2.6});
  }
  raw.push({k: 'hold', w: 0.5});
  const wsum = raw.reduce((s, x) => s + x.w, 0);
  const segs: Seg[] = [];
  let acc = 0;
  for (const r of raw) {
    const d = (r.w / wsum) * T;
    segs.push({k: r.k, i: r.i, a: acc, d});
    acc += d;
  }
  const seg = (k: string, i?: number) => segs.find((s) => s.k === k && (i === undefined || s.i === i));
  const since = (k: string, i?: number) => {
    const s = seg(k, i);
    return s ? t - s.a : -1;
  };
  const cur = segs.find((s) => t >= s.a && t < s.a + s.d) || segs[segs.length - 1];
  const late = (since('radar') >= 0 ? 1 : 0) || (since('rings') >= 0 ? 1 : 0); // đoạn radar / bán kính: làm mờ mọi thứ khác
  const lateK = Math.min(pr(since('radar'), 0, 0.6) + pr(since('rings'), 0, 0.6), 1) * late;
  const routeOf = (i: number): LL[] => {
    const r = e.paths?.[i];
    return r && r.length > 1 ? r : [[home.lng, home.lat], [pois[i].lng, pois[i].lat]];
  };
  const key = JSON.stringify([places.map((p) => [p.lng, p.lat]), e.basemap, e.dim, !!e.area?.geo, roads.length, ringsKm, radarKm]);

  /* ---- tạo bản đồ + tính sẵn camera cho từng đoạn ---- */
  useEffect(() => {
    if (!box.current || !home) return;
    const h = delayRender('Tải bản đồ BĐS', {timeoutInMilliseconds: 90000});
    let done = false;
    const finish = () => {
      if (!done) {
        done = true;
        continueRender(h);
      }
    };
    const bm = e.basemap || 'esri';
    const dim = e.dim ?? 0.3;
    const style: any =
      bm === 'toi'
        ? 'https://tiles.openfreemap.org/styles/dark'
        : {version: 8, sources: {sat: {type: 'raster', tiles: [bm === 'eox' ? EOX : ESRI], tileSize: 256, maxzoom: bm === 'eox' ? 14 : 19}},
            layers: [{id: 'nen', type: 'background', paint: {'background-color': '#0a0f18'}},
              {id: 'sat', type: 'raster', source: 'sat', paint: {'raster-fade-duration': 0, 'raster-brightness-max': 1 - dim, 'raster-saturation': -0.25, 'raster-contrast': 0.1}}]};
    const m = new maplibregl.Map({container: box.current, style, center: [home.lng, home.lat], zoom: 12, interactive: false, maxPitch: 65, fadeDuration: 0,
      attributionControl: false, preserveDrawingBuffer: true, pixelRatio: 1} as any);
    m.on('error', (ev: any) => {
      if (!m.isStyleLoaded()) {
        setFail('Không tải được ảnh vệ tinh (cần mạng): ' + (ev?.error?.message || ''));
        finish();
      }
    });
    m.on('load', () => {
      const empty = {type: 'FeatureCollection', features: []};
      if (areaRings.length) {
        m.addSource('area', {type: 'geojson', data: {type: 'Feature', properties: {}, geometry: e.area!.geo}});
        m.addLayer({id: 'areaF', type: 'fill', source: 'area', paint: {'fill-color': e.area?.color || '#B9772F', 'fill-opacity': 0}});
        m.addSource('areaL', {type: 'geojson', data: empty});
        m.addLayer({id: 'areaL', type: 'line', source: 'areaL', layout: {'line-cap': 'round', 'line-join': 'round'}, paint: {'line-color': '#FFE9A8', 'line-width': 5, 'line-dasharray': [0.1, 1.8]}});
      }
      roads.forEach((_, i) => {
        m.addSource('rd' + i, {type: 'geojson', data: empty});
        m.addLayer({id: 'rd' + i + 'o', type: 'line', source: 'rd' + i, layout: {'line-cap': 'round', 'line-join': 'round'}, paint: {'line-color': '#000000', 'line-width': 18, 'line-opacity': 0.35, 'line-blur': 6}});
        m.addLayer({id: 'rd' + i, type: 'line', source: 'rd' + i, layout: {'line-cap': 'round', 'line-join': 'round'}, paint: {'line-color': '#F7E6B0', 'line-width': 10}});
      });
      pois.forEach((_, i) => {
        m.addSource('r' + i, {type: 'geojson', data: empty});
        m.addLayer({id: 'r' + i + 'g', type: 'line', source: 'r' + i, layout: {'line-cap': 'round', 'line-join': 'round'}, paint: {'line-color': ACC, 'line-width': 26, 'line-opacity': 0.4, 'line-blur': 14}});
        m.addLayer({id: 'r' + i, type: 'line', source: 'r' + i, layout: {'line-cap': 'round', 'line-join': 'round'}, paint: {'line-color': '#FFFDF0', 'line-width': 8}});
      });
      // camera từng đoạn
      const fitB = (pts: LL[], pad = 0.2, maxZ = 16.5): Cam => {
        const b = bboxOf(pts);
        const cam: any = m.cameraForBounds(b, {padding: {top: H * (pad + 0.1), bottom: H * (pad + 0.06), left: W * pad, right: W * pad}, maxZoom: maxZ});
        const c = cam?.center;
        return {c: c ? [c.lng ?? c[0], c.lat ?? c[1]] : [home.lng, home.lat], z: cam?.zoom ?? 14, p: 0, b: 0};
      };
      const hc: LL = [home.lng, home.lat];
      const C: Record<string, Cam> = {};
      const areaCam = areaRings.length ? fitB(areaRings.flat() as LL[], 0.16, 16) : {c: hc, z: 14.6, p: 0, b: 0};
      C.area = {...areaCam, p: 28, b: -10};
      C.intro0 = {c: areaCam.c, z: Math.max(9.5, areaCam.z - 3.6), p: 0, b: 0};
      C.pin = {c: hc, z: Math.min(17, areaCam.z + 1.1), p: 38, b: -6};
      pois.forEach((_, i) => (C['route' + i] = {...fitB([hc, [pois[i].lng, pois[i].lat], ...routeOf(i)], 0.17, 16.2), p: 32, b: -4}));
      if (roads.length) {
        const near = roads.flatMap((r) => lines0(r.geo).flat() as LL[]).filter((p) => Math.hypot((p[0] - hc[0]) * 109, (p[1] - hc[1]) * 111) < 1.6);
        C.roads = {...fitB([hc, ...(near.length ? near : [hc])], 0.12, 16.4), p: 40, b: 6};
      }
      const zKm = (km: number) => Math.log2((W * 0.36 * 40075016.686 * Math.cos((home.lat * Math.PI) / 180)) / (512 * km * 1000));
      C.radar = {c: hc, z: zKm(radarKm), p: 0, b: 0};
      C.rings = {c: hc, z: zKm((ringsKm[ringsKm.length - 1] || 1) * 1.15), p: 0, b: 0};
      setCams(C);
      setMap(m);
      let ok = 0;
      const poll = () => {
        if (done) return;
        ok = m.areTilesLoaded && m.areTilesLoaded() ? ok + 1 : 0;
        if (ok >= 2) finish();
        else setTimeout(poll, 200);
      };
      setTimeout(poll, 400);
      setTimeout(finish, 25000);
    });
    return () => {
      finish();
      try {
        m.remove();
      } catch {}
      setMap(null);
      setCams(null);
    };
  }, [key]); // eslint-disable-line react-hooks/exhaustive-deps

  /* ---- camera tại t: đi từ camera đoạn trước sang đoạn hiện tại, rồi trôi nhẹ ---- */
  const camAt = (): Cam | null => {
    if (!cams) return null;
    const keyOf = (s: Seg) => (s.k === 'intro' ? 'intro0' : s.k === 'route' ? 'route' + s.i : s.k === 'hold' ? '' : s.k);
    const list = segs.map((s) => ({s, c: cams[keyOf(s)]}));
    let prev: Cam = cams.intro0, target: Cam = cams.intro0, s0 = segs[0];
    for (const x of list) {
      if (x.s.a > t) break;
      if (x.c) {
        prev = target;
        target = x.c;
        s0 = x.s;
      }
    }
    if (s0.k === 'intro') {
      // mở đầu: lao từ toàn thành phố xuống khu
      const nxt = list.find((x) => x.s.a >= s0.a + s0.d && x.c)?.c || cams.area;
      const k = io(pr(t, 0, s0.d + 0.4));
      return mix(cams.intro0, nxt, k);
    }
    const tr = Math.min(1.1, s0.d * 0.55);
    const k = io(pr(t, s0.a, tr));
    const c = mix(prev, target, k);
    const drift = pr(t, s0.a, s0.d + 0.3);
    return {...c, z: c.z + 0.18 * drift, b: c.b + (target.p > 0 ? 3 * drift : 0)};
  };
  const mix = (a: Cam, b: Cam, k: number): Cam => {
    const A = merc(a.c), B = merc(b.c);
    // zoom thay đổi lớn: lùi ra giữa chừng (bay cong) cho đỡ chóng mặt
    const dz = Math.abs(b.z - a.z), dist = Math.hypot(B[0] - A[0], B[1] - A[1]);
    const bump = dz < 1.5 && dist > 0.004 ? Math.sin(Math.PI * k) * 0.6 : 0;
    return {c: unmerc([A[0] + (B[0] - A[0]) * k, A[1] + (B[1] - A[1]) * k]), z: a.z + (b.z - a.z) * k - bump, p: a.p + (b.p - a.p) * k, b: a.b + (b.b - a.b) * k};
  };

  /* ---- mỗi khung: đặt camera + cắt đường + đổi độ đậm lớp, chờ bản đồ vẽ xong ---- */
  useEffect(() => {
    if (!map || !cams) return;
    const h = delayRender('Vẽ khung bản đồ BĐS', {timeoutInMilliseconds: 60000});
    const c = camAt()!;
    map.jumpTo({center: c.c, zoom: c.z, pitch: c.p, bearing: c.b});
    if (areaRings.length) {
      const ka = since('area');
      const draw = io(pr(ka, 0.15, 1.3));
      const fillK = pr(ka, 0.5, 0.8) * (1 - 0.75 * lateK) * (1 - 0.5 * pr(since('route', 0), 0, 0.8));
      map.setPaintProperty('areaF', 'fill-opacity', 0.55 * fillK);
      map.setPaintProperty('areaL', 'line-opacity', ka < 0 ? 0 : 1 - 0.7 * lateK);
      (map.getSource('areaL') as any)?.setData({type: 'FeatureCollection', features: areaRings.map((r) => ({type: 'Feature', properties: {}, geometry: {type: 'LineString', coordinates: sliceLine(r, draw)}}))});
    }
    roads.forEach((r, i) => {
      const k = io(pr(since('roads'), 0.1 + i * 0.25, 1.1));
      (map.getSource('rd' + i) as any)?.setData({type: 'FeatureCollection', features: lines0(r.geo).map((ln) => ({type: 'Feature', properties: {}, geometry: {type: 'LineString', coordinates: sliceLine(ln, k)}}))});
      map.setPaintProperty('rd' + i, 'line-opacity', 1 - 0.75 * lateK);
    });
    pois.forEach((_, i) => {
      const s = seg('route', i);
      const k = s ? io(pr(t, s.a + Math.min(0.5, s.d * 0.25), s.d * 0.4)) : 0;
      (map.getSource('r' + i) as any)?.setData({type: 'Feature', properties: {}, geometry: {type: 'LineString', coordinates: sliceLine(routeOf(i), k)}});
      const fade = 1 - 0.8 * Math.max(lateK, pr(since('roads'), 0, 0.6));
      map.setPaintProperty('r' + i, 'line-opacity', fade);
      map.setPaintProperty('r' + i + 'g', 'line-opacity', 0.4 * fade);
    });
    map.triggerRepaint();
    let done = false;
    const fin = () => {
      if (done) return;
      done = true;
      tick((x) => x + 1);
      continueRender(h);
    };
    let ok = 0;
    const tp = () => {
      if (done) return;
      ok = map.areTilesLoaded && map.areTilesLoaded() ? ok + 1 : 0;
      if (ok >= 3) fin();
      else setTimeout(tp, 100);
    };
    setTimeout(tp, 250);
    const to = setTimeout(fin, 9000);
    return () => {
      clearTimeout(to);
      fin();
    };
  }, [map, cams, f]); // eslint-disable-line react-hooks/exhaustive-deps

  const proj = (ll: LL) => (map ? map.project(ll) : {x: 0, y: 0});
  const out = interpolate(f, [dur - 8, dur], [1, 0], clamp);
  const zNow = map ? map.getZoom() : 14;

  /* ---- lớp phủ HTML ---- */
  const overlays: React.ReactNode[] = [];
  if (map && cams) {
    // chữ tên phường to, nghiêng
    if (areaRings.length && e.area?.label !== false && e.area?.name) {
      const ka = since('area');
      const k = outBack(pr(ka, 0.45, 0.7));
      const vis = (1 - pr(since('pin'), 0.2, 0.6)) * (ka >= 0 ? 1 : 0);
      if (k > 0.01 && vis > 0.01) {
        const all = areaRings.flat() as LL[];
        const bb = bboxOf(all);
        const q0 = proj([(bb[0][0] + bb[1][0]) / 2, (bb[0][1] + bb[1][1]) / 2]);
        // tên dài: thu cỡ chữ cho vừa khung; giữ cả chữ trong khung (theo bề ngang sau khi xoay)
        const rot = e.area.rotate ?? -32;
        const nm = String(e.area.name);
        const fs = Math.min(150, (W * 0.9) / Math.max(1, nm.length * 0.8));
        const halfW = (nm.length * fs * 0.8 * Math.abs(Math.cos((rot * Math.PI) / 180))) / 2 + 30;
        const q = {x: Math.max(halfW, Math.min(W - halfW, q0.x)), y: Math.max(380, Math.min(H - 520, q0.y))};
        overlays.push(
          <div key="aname" style={{position: 'absolute', left: q.x, top: q.y, transform: `translate(-50%,-50%) perspective(900px) rotateX(38deg) rotateZ(${rot}deg) scale(${0.6 + 0.4 * k})`,
            opacity: Math.min(1, k) * vis, fontFamily: HEAD, fontWeight: 900, fontSize: fs, color: '#fff', whiteSpace: 'nowrap', letterSpacing: 2, lineHeight: 1.1,
            textShadow: '0 6px 0 rgba(120,70,20,.55), 0 14px 30px rgba(0,0,0,.55)', textTransform: 'uppercase'}}>
            {e.area.name}
          </div>,
        );
      }
    }
    // đường đi: đầu tuyến + thẻ địa điểm
    pois.forEach((p, i) => {
      const s = seg('route', i);
      if (!s) return;
      const ts = t - s.a;
      const drawStart = Math.min(0.5, s.d * 0.25), drawD = s.d * 0.4;
      const k = io(pr(t, s.a + drawStart, drawD));
      const fade = 1 - Math.max(lateK, pr(since('roads'), 0, 0.5)) - pr(since('route', i + 1), 0, 0.5) * 0.65;
      if (ts < 0 || fade <= 0.02) return;
      if (k > 0 && k < 1) {
        const tip = sliceLine(routeOf(i), k).slice(-1)[0];
        const q = proj(tip);
        overlays.push(<div key={'tip' + i} style={{position: 'absolute', left: q.x, top: q.y, width: 26, height: 26, marginLeft: -13, marginTop: -13, borderRadius: '50%', background: '#fff', boxShadow: `0 0 0 8px ${ACC}55, 0 0 30px 10px ${ACC}aa`}} />);
      }
      const kc = outBack(pr(t, s.a + drawStart + drawD - 0.15, 0.55));
      const pq = proj([p.lng, p.lat]);
      const onScreen = pq.x > -40 && pq.x < W + 40 && pq.y > 200 && pq.y < H + 40;
      if (kc > 0.01 && onScreen) overlays.push(<PoiCard key={'poi' + i} p={p} q={pq} k={kc} op={Math.max(0, fade - pr(since('route', i + 1), 0, 0.35) * 0.35)} W={W} />);
    });
    // bảng tên đường
    roads.forEach((r, i) => {
      const k = outBack(pr(since('roads'), 0.7 + i * 0.25, 0.5));
      if (k <= 0.01 || !r.name) return;
      const lns = lines0(r.geo);
      // đoạn dài nhất đang thấy trong khung -> đặt bảng ở giữa
      let best: [any, any] | null = null, bl = 0;
      for (const ln of lns)
        for (let j = 1; j < ln.length; j++) {
          const a = proj(ln[j - 1]), b = proj(ln[j]);
          const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
          if (mx < 80 || mx > W - 80 || my < 260 || my > H - 360) continue;
          const L = Math.hypot(b.x - a.x, b.y - a.y);
          if (L > bl) {
            bl = L;
            best = [a, b];
          }
        }
      if (!best) return;
      let ang = screenAngle(best[0], best[1]) - 90;
      if (ang > 90) ang -= 180;
      if (ang < -90) ang += 180;
      const mx = (best[0].x + best[1].x) / 2, my = (best[0].y + best[1].y) / 2;
      overlays.push(
        <div key={'rn' + i} style={{position: 'absolute', left: mx, top: my, transform: `translate(-50%,-50%) rotate(${ang}deg) scale(${k})`, opacity: 1 - lateK,
          background: 'linear-gradient(180deg,#2F6BD8,#1D45A3)', color: '#fff', fontFamily: HEAD, fontWeight: 800, fontSize: 30, padding: '8px 22px', borderRadius: 10,
          border: '3px solid rgba(255,255,255,.9)', whiteSpace: 'nowrap', boxShadow: '0 8px 20px rgba(0,0,0,.45)', textTransform: 'uppercase', letterSpacing: 1}}>
          {r.name}
        </div>,
      );
    });
    // radar + vòng bán kính (nhìn thẳng từ trên xuống: vòng tròn đúng tỉ lệ km)
    const hq = proj([home.lng, home.lat]);
    const pxKm = 1000 / mpp(home.lat, zNow);
    const kr = since('radar'), kg = since('rings');
    const radarOn = !!e.radar && kr >= 0 && (kg < 0 || kg < 0.6);
    if (radarOn) {
      const R = radarKm * pxKm * outCubic(pr(kr, 0.1, 0.6));
      const turns = typeof e.radar === 'object' && e.radar.turns ? e.radar.turns : 1.6;
      const sd = seg('radar')!.d;
      const ang = 360 * turns * pr(kr, 0.3, sd) - 90;
      const op = 1 - pr(kg, 0, 0.6);
      const pulse = (kr * 0.9) % 1;
      overlays.push(
        <div key="radar" style={{position: 'absolute', left: hq.x, top: hq.y, width: 0, height: 0, opacity: op}}>
          <div style={{position: 'absolute', left: -R, top: -R, width: 2 * R, height: 2 * R, borderRadius: '50%', background: 'rgba(45,212,191,.10)', border: '4px solid rgba(94,234,212,.95)', boxShadow: '0 0 30px rgba(45,212,191,.7), inset 0 0 40px rgba(45,212,191,.35)'}} />
          <div style={{position: 'absolute', left: -R, top: -R, width: 2 * R, height: 2 * R, borderRadius: '50%', background: `conic-gradient(from ${ang}deg, rgba(45,212,191,0) 0deg, rgba(45,212,191,.12) 40deg, rgba(94,234,212,.62) 78deg, rgba(45,212,191,0) 78.5deg)`}} />
          <div style={{position: 'absolute', left: -R * 2 * pulse, top: -R * 2 * pulse, width: 4 * R * pulse, height: 4 * R * pulse, borderRadius: '50%', border: '3px solid rgba(94,234,212,.8)', opacity: (1 - pulse) * 0.8}} />
          <div style={{position: 'absolute', left: -14, top: -14, width: 28, height: 28, borderRadius: '50%', background: '#CCFBF1', boxShadow: '0 0 0 8px rgba(45,212,191,.45), 0 0 34px 12px rgba(45,212,191,.85)'}} />
        </div>,
      );
    }
    if (ringsKm.length && kg >= 0) {
      const sd = seg('rings')!.d;
      const step = Math.min(0.55, (sd * 0.6) / ringsKm.length);
      overlays.push(
        <div key="rings" style={{position: 'absolute', left: hq.x, top: hq.y, width: 0, height: 0}}>
          {ringsKm.map((km, j) => {
            const k = outBack(pr(kg, 0.15 + j * step, 0.6));
            if (k <= 0.01) return null;
            const R = km * pxKm * k;
            const a = (-38 * Math.PI) / 180;
            const lk = outBack(pr(kg, 0.45 + j * step, 0.4));
            return (
              <React.Fragment key={j}>
                <div style={{position: 'absolute', left: -R, top: -R, width: 2 * R, height: 2 * R, borderRadius: '50%', boxSizing: 'border-box', border: '4px dashed rgba(255,214,90,.95)', background: `rgba(255,205,70,${0.16 - j * 0.035})`}} />
                {lk > 0.01 && (
                  <div style={{position: 'absolute', left: Math.cos(a) * km * pxKm, top: Math.sin(a) * km * pxKm, transform: `translate(-50%,-50%) scale(${lk})`, background: '#FFD45A', color: '#2A1E00', fontFamily: HEAD, fontWeight: 800, fontSize: 30, padding: '6px 16px', borderRadius: 999, whiteSpace: 'nowrap', boxShadow: '0 6px 16px rgba(0,0,0,.4)'}}>
                    {String(km).replace('.', ',')} km
                  </div>
                )}
              </React.Fragment>
            );
          })}
          <div style={{position: 'absolute', left: -13, top: -13, width: 26, height: 26, borderRadius: '50%', background: '#FFF6D0', boxShadow: '0 0 0 7px rgba(255,214,90,.5), 0 0 30px 10px rgba(255,214,90,.8)'}} />
          <div style={{position: 'absolute', left: 30, top: 18, fontFamily: HEAD, fontWeight: 800, fontSize: 30, color: '#fff', whiteSpace: 'nowrap', letterSpacing: 2, textShadow: '0 3px 10px rgba(0,0,0,.8)', opacity: pr(kg, 0.3, 0.4)}}>
            {e.centerLabel ?? 'TÂM DỰ ÁN'}
          </div>
        </div>,
      );
    }
    // ghim căn nhà (thẻ ảnh) — hiện từ đoạn pin, thu nhỏ khi sang radar / bán kính
    const kp = since('pin') >= 0 ? since('pin') : seg('pin') ? -1 : since('route', 0);
    if (kp >= 0) {
      const k = outBack(pr(kp, 0.1, 0.6)) * (1 - lateK);
      if (k > 0.01) overlays.push(<HomeCard key="home" p={home} q={hq} k={k} pulse={t} />);
    }
  }
  const credit = (e.basemap || 'esri') === 'esri' ? 'Ảnh vệ tinh: Esri, Maxar, Earthstar Geographics' : e.basemap === 'eox' ? 'Sentinel-2 cloudless (EOX, CC BY 4.0)' : '© OpenFreeMap © OpenStreetMap';
  void cur;
  return (
    <AbsoluteFill style={{opacity: out, background: '#0a0f18', overflow: 'hidden'}}>
      <div ref={box} style={{position: 'absolute', inset: 0, width: W, height: H}} />
      <AbsoluteFill style={{background: 'radial-gradient(ellipse 80% 65% at 50% 48%, rgba(0,0,0,0) 55%, rgba(0,0,0,.55) 100%)', pointerEvents: 'none'}} />
      {overlays}
      {fail && <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', color: '#fff', background: '#1f2937', fontSize: 36, padding: 60, textAlign: 'center', fontFamily: 'sans-serif'}}>🗺 {fail}</AbsoluteFill>}
      <div style={{position: 'absolute', right: 14, bottom: 10, fontSize: 17, color: 'rgba(255,255,255,.55)', fontFamily: 'sans-serif'}}>{credit} · © OpenStreetMap</div>
    </AbsoluteFill>
  );
};

/* thẻ ảnh căn nhà: khung kính bo góc + mũi nhọn chỉ xuống điểm + chấm sáng nhấp nháy */
const HomeCard: React.FC<{p: Place; q: {x: number; y: number}; k: number; pulse: number}> = ({p, q, k, pulse}) => {
  const ph = (pulse * 1.2) % 1;
  return (
    <div style={{position: 'absolute', left: q.x, top: q.y, width: 0, height: 0}}>
      <div style={{position: 'absolute', left: -60 * ph - 12, top: -30 * ph - 6, width: 120 * ph + 24, height: 60 * ph + 12, borderRadius: '50%', border: '3px solid rgba(94,234,212,.9)', opacity: 1 - ph}} />
      <div style={{position: 'absolute', left: -12, top: -6, width: 24, height: 12, borderRadius: '50%', background: '#5EEAD4', boxShadow: '0 0 18px 6px rgba(94,234,212,.8)', opacity: Math.min(1, k)}} />
      <div style={{position: 'absolute', left: 0, bottom: 14, transform: `translateX(-50%) scale(${k})`, transformOrigin: '50% 100%', display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
        <div style={{width: 300, height: 230, borderRadius: 22, padding: 8, background: 'linear-gradient(160deg, rgba(255,255,255,.55), rgba(255,255,255,.15))', boxShadow: '0 20px 50px rgba(0,0,0,.55), 0 0 0 2px rgba(255,255,255,.7) inset'}}>
          {p.img ? <Img src={mediaSrc(p.img)} style={{width: '100%', height: '100%', objectFit: 'cover', borderRadius: 16, display: 'block'}} />
            : <div style={{width: '100%', height: '100%', borderRadius: 16, background: 'linear-gradient(160deg,#1e3a8a,#0f172a)', display: 'grid', placeItems: 'center', color: '#fff', fontFamily: HEAD, fontWeight: 800, fontSize: 34, textAlign: 'center', padding: 16, boxSizing: 'border-box'}}>{p.name}</div>}
        </div>
        <div style={{width: 0, height: 0, borderLeft: '22px solid transparent', borderRight: '22px solid transparent', borderTop: '26px solid rgba(255,255,255,.75)', marginTop: -1}} />
        <div style={{width: 4, height: 50, background: 'linear-gradient(180deg, rgba(255,255,255,.8), rgba(94,234,212,.9))'}} />
      </div>
    </div>
  );
};

/* thẻ địa điểm: ảnh nhỏ + bảng tên xanh (dòng nhỏ + tên to) + nhãn phút */
const PoiCard: React.FC<{p: Place; q: {x: number; y: number}; k: number; op: number; W: number}> = ({p, q, k, op, W}) => {
  const ax = q.x > W * 0.7 ? 1 : q.x < W * 0.3 ? 0 : 0.5;
  return (
    <div style={{position: 'absolute', left: q.x, top: q.y, width: 0, height: 0, opacity: op}}>
      <div style={{position: 'absolute', left: -14, top: -14, width: 28, height: 28, borderRadius: '50%', background: '#fff', border: '6px solid #2F6BD8', boxSizing: 'border-box', boxShadow: '0 4px 12px rgba(0,0,0,.5)', transform: `scale(${Math.min(1, k * 1.4)})`}} />
      <div style={{position: 'absolute', bottom: 24, left: 0, transform: `translateX(${-ax * 100}%) translateX(${(ax - 0.5) * -40}px) scale(${k})`, transformOrigin: `${ax * 100}% 100%`, display: 'flex', flexDirection: 'column', alignItems: 'center', width: 300}}>
        {p.img ? (
          <div style={{width: 300, height: 170, borderRadius: 16, padding: 6, background: 'rgba(255,255,255,.85)', boxShadow: '0 14px 36px rgba(0,0,0,.55)'}}>
            <Img src={mediaSrc(p.img)} style={{width: '100%', height: '100%', objectFit: 'cover', borderRadius: 11, display: 'block'}} />
          </div>
        ) : null}
        <div style={{marginTop: p.img ? -18 : 0, background: 'linear-gradient(180deg,#2F6BD8,#1D45A3)', border: '3px solid rgba(255,255,255,.95)', borderRadius: 12, padding: '6px 18px 8px', textAlign: 'center', boxShadow: '0 8px 20px rgba(0,0,0,.45)', maxWidth: 360}}>
          {p.sub ? <div style={{fontFamily: BODY, fontWeight: 600, fontSize: 20, color: 'rgba(255,255,255,.85)', lineHeight: 1.2, whiteSpace: 'nowrap'}}>{p.sub}</div> : null}
          <div style={{fontFamily: HEAD, fontWeight: 800, fontSize: 30, color: '#fff', lineHeight: 1.15, textTransform: 'uppercase', whiteSpace: 'nowrap'}}>{p.name}</div>
        </div>
        {p.label ? <div style={{marginTop: 8, background: '#FFD45A', color: '#2A1E00', fontFamily: HEAD, fontWeight: 800, fontSize: 28, padding: '4px 16px', borderRadius: 999, boxShadow: '0 6px 14px rgba(0,0,0,.4)'}}>{p.label}</div> : null}
      </div>
    </div>
  );
};
