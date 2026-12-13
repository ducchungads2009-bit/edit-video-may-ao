/* HIỆU ỨNG BLENDER — khối `blenderFx`: chuỗi khung (webp có nền trong suốt, hoặc nền đen + blend screen) do
   scripts/blender_fx.py dựng bằng Blender (blender-fx/*.py), đè lên video như một lớp.

   plan.json:
   {"type": "blenderFx", "start": 3, "end": 6, "fx": "fx/gia-vo",   // thư mục khung trong dự án (có fx.json)
    "from": 0,              // bắt đầu từ giây thứ mấy của hiệu ứng
    "speed": 1,             // tốc độ (0.5 = chậm một nửa)
    "loop": false,          // hết khung thì quay vòng (hạt sáng nền) — false: giữ khung cuối
    "blend": "normal",      // normal | screen (hạt sáng nền đen — render.py tự đặt khi fx.json "screen") | add | overlay (ElSeq áp)
    "fit": "cover",         // cover | contain khi khung video khác cỡ hiệu ứng
    "fadeIn": 0, "fadeOut": 0.2, "opacity": 1, "z": 35}
   render.py tự thêm fxFrames / fxExt / fxFps / fxW / fxH (đọc fx.json) và đổi fx thành đường dẫn trong public/.
*/
import React from 'react';
import {AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

export const BlenderFx: React.FC<{e: any; dur: number}> = ({e, dur}) => {
  const frame = useCurrentFrame();
  const {fps, width: W, height: H} = useVideoConfig();
  const n = Number(e.fxFrames) || 0;
  if (!e.fx || !n) return null;
  const ffps = Number(e.fxFps) || 30;
  const t = Math.max(0, (Number(e.from) || 0) + (frame / fps) * (Number(e.speed) || 1));
  let i = Math.floor(t * ffps + 1e-6);
  i = e.loop ? i % n : Math.min(n - 1, i);
  const name = String(i + 1).padStart(4, '0') + '.' + (e.fxExt || 'webp');
  const base = e.fxUrl ? String(e.fxUrl).replace(/\/+$/, '') + '/' + name : staticFile(`${String(e.fx).replace(/\/+$/, '')}/${name}`);

  const sw = Number(e.fxW) || W, sh = Number(e.fxH) || H;
  const k = e.fit === 'contain' ? Math.min(W / sw, H / sh) : Math.max(W / sw, H / sh);
  const total = Math.max(1, Math.round(dur * fps));
  const fi = Math.max(0, Number(e.fadeIn ?? 0)) * fps, fo = Math.max(0, Number(e.fadeOut ?? 0.2)) * fps;
  const op = (e.opacity ?? 1)
    * (fi > 0 ? interpolate(frame, [0, fi], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}) : 1)
    * (fo > 0 ? interpolate(frame, [total - fo, total], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}) : 1);

  return (
    <AbsoluteFill style={{opacity: op, pointerEvents: 'none', overflow: 'hidden'}}>
      <Img
        src={base}
        style={{position: 'absolute', width: sw * k, height: sh * k, left: (W - sw * k) / 2, top: (H - sh * k) / 2}}
      />
    </AbsoluteFill>
  );
};
