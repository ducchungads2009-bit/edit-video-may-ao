"""CHỮ VFX — chữ tiếng Việt có hiệu ứng thật (không chỉ trượt / mờ): chữ CHÁY, chữ ĐIỆN, hạt TỤ thành chữ, chữ TAN thành hạt,
NEON chập chờn bật sáng, vệt sáng QUÉT kim loại, GLITCH. Dựng thành chuỗi khung trong suốt cho khối blenderFx (đè lên video).
Chế độ sáng tạo dùng cho 1–3 câu / từ khoá đắt nhất (hook, con số, cao trào) — SANG-TAO.md mục 4e. Chữ thường vẫn dùng khối text.

  ./chay.sh chu_vfx.py "<du-an>" <tên> --chu "GIÁ CHỈ 2,4 TỶ" --kieu quet [--dong2 "căn góc 2PN"] [--dai 2.5]
        [--font "Be Vietnam Pro" --dam 900 --co 130] [--mau "#ffffff" --mau2 "#ffb347"] [--x 0.5 --y 520] [--canh giua|trai|phai]
        [--bam <tên vật đã dò> --tu <giây gốc> [--lech 0,-160]]   # chữ đi theo vật (bam_vat.py do …)
        [--nen <giây gốc>]                                       # khung video làm nền cho ảnh xem thử
  kiểu: quet (vệt sáng quét + lấp lánh — giá, tên dự án) · lua (chữ cháy — "hot", sale, cao trào) · dien (tia điện bò trên chữ —
        công nghệ, AI, sốc) · hat-vao (hạt bay tụ thành chữ — mở đầu, hé lộ) · hat-ra (chữ tan thành hạt bay đi — kết, "biến mất",
        "không còn") · neon (bật sáng chập chờn như đèn neon — đêm, quán, phong cách trẻ) · glitch (nhiễu số, lệch màu — sự thật,
        bất ngờ, công nghệ) · + kiểu TỰ VIẾT trong chu-fx/<kiểu>.py (chu-fx/HUONG-DAN.md).
  → fx/chu-<tên>/ (webp trong suốt, 30 khung/giây) + _work/chu-vfx/<tên>.jpg (4 khung xem thử — XEM bằng mắt) + in khối:
     {"type": "blenderFx", "fx": "fx/chu-<tên>", "start": <giây xuất>, "end": <start + dai>, "fadeIn": 0, "fadeOut": 0, "z": 40}
  --x: 0–1 = tỉ lệ bề ngang, > 1 = px; --y: px mép trên dòng 1. Khung = khung xuất của dự án (khung.json).
Font: tên font Google có tiếng Việt (tự tải .ttf qua font_moi.py, cần mạng lần đầu) — lấy đúng font tiêu đề của phong cách.
"""
import json
import math
import random
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bam_vat  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FXDIR = ROOT / "chu-fx"
FPS = 30


def hexbgr(h):
    h = h.strip().lstrip("#")
    return np.array([int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16)], np.float32)


def load_kieu(kieu):
    import importlib.util
    f = FXDIR / f"{kieu}.py"
    if not f.is_file():
        have = sorted(x.stem for x in FXDIR.glob("*.py"))
        raise SystemExit(f"Kiểu chữ không có: {kieu}. Có: {', '.join(have)} — viết mới: chu-fx/HUONG-DAN.md")
    spec = importlib.util.spec_from_file_location("chufx_" + kieu.replace("-", "_"), f)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def text_mask(W, H, lines, fontpath, sizes, x, y, canh, gap=0.18):
    """mặt nạ chữ (float 0–1, cỡ khung) + hộp chữ"""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    cy = y
    box = [W, H, 0, 0]
    import unicodedata
    for line, size in zip(lines, sizes):
        line = unicodedata.normalize("NFC", str(line))  # dấu tách rời (Unicode tổ hợp) → chữ dựng sẵn, Pillow vẽ đúng dấu
        f = ImageFont.truetype(str(fontpath), size)
        l, t, r, b = d.textbbox((0, 0), line, font=f)
        w = r - l
        cx = x - w / 2 if canh == "giua" else x if canh == "trai" else x - w
        d.text((cx - l, cy - t + size * 0.08), line, font=f, fill=255)
        box = [min(box[0], cx), min(box[1], cy), max(box[2], cx + w), max(box[3], cy + (b - t) + size * 0.16)]
        cy += (b - t) + size * gap + size * 0.16
    return np.asarray(im, np.float32) / 255.0, [int(v) for v in box]


def main(a):
    import cv2
    if len(a) < 2:
        sys.exit(__doc__)
    folder = Path(a[0]).resolve()
    name = a[1]
    o = bam_vat.opt
    chu = o(a, "--chu")
    if not chu:
        sys.exit(__doc__)
    kieu = o(a, "--kieu", str, "quet")
    plug = load_kieu(kieu)
    W, H = bam_vat.frame_size(folder)
    dai = o(a, "--dai", float, getattr(plug, "DAI", 2.5))
    import font_moi
    fontpath = font_moi.ttf(o(a, "--font", str, "Be Vietnam Pro"), o(a, "--dam", int, 900))
    co = o(a, "--co", int, 130 if W <= 1080 else 110)
    lines = [chu] + ([o(a, "--dong2")] if o(a, "--dong2") else [])
    sizes = [co] + ([int(co * 0.55)] if len(lines) > 1 else [])
    xv = o(a, "--x", float, 0.5)
    x = xv * W if xv <= 1 else xv
    y = o(a, "--y", float, H * 0.3)
    canh = o(a, "--canh", str, "giua")
    mask, box = text_mask(W, H, lines, fontpath, sizes, x, y, canh)
    # vừa khung: chữ quá rộng thì thu nhỏ
    if box[2] - box[0] > W * 0.92:
        k = W * 0.92 / (box[2] - box[0])
        sizes = [int(s * k) for s in sizes]
        mask, box = text_mask(W, H, lines, fontpath, sizes, x, y, canh)
    c1 = hexbgr(o(a, "--mau", str, getattr(plug, "MAU", "#ffffff")))
    c2 = hexbgr(o(a, "--mau2", str, getattr(plug, "MAU2", "#ffb347")))
    # màu chữ: chuyển dọc trên → dưới trong hộp chữ
    gy = np.clip((np.arange(H, dtype=np.float32) - box[1]) / max(1, box[3] - box[1]), 0, 1)[:, None, None]
    fill = c1[None, None, :] * (1 - gy) + c2[None, None, :] * gy
    fill = np.broadcast_to(fill, (H, W, 3))
    m8 = (mask * 255).astype(np.uint8)
    edge = cv2.morphologyEx(m8, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
    ys, xs = np.nonzero(m8 > 128)
    rs = np.random.default_rng(3)
    pick = rs.choice(len(xs), size=min(len(xs), 3000), replace=False) if len(xs) else []
    pts = np.stack([xs[pick], ys[pick]], 1).astype(np.float32) if len(xs) else np.zeros((0, 2), np.float32)
    ey, ex = np.nonzero(edge > 100)
    epick = rs.choice(len(ex), size=min(len(ex), 1500), replace=False) if len(ex) else []
    epts = np.stack([ex[epick], ey[epick]], 1).astype(np.float32) if len(ex) else np.zeros((0, 2), np.float32)
    pad = 220
    X0, Y0, X1, Y1 = max(0, box[0] - pad), max(0, box[1] - pad), min(W, box[2] + pad), min(H, box[3] + pad)

    # bám vật
    bam = o(a, "--bam")
    trk = bam_vat.load_track(folder, bam) if bam else None
    tu = o(a, "--tu", float, trk["t0"] if trk else 0.0)
    lech = bam_vat.nums(o(a, "--lech", str, "0,0"))
    anchor0 = None

    dst = folder / "fx" / f"chu-{name}"
    dst.mkdir(parents=True, exist_ok=True)
    for f in list(dst.glob("[0-9][0-9][0-9][0-9].*")):
        f.unlink()
    rnd = random.Random(11)
    state, parts = {}, []
    n = int(round(dai * FPS))
    dt = 1 / FPS

    def emit(px, py, k, spd, life, size, kind="spark", up=0.0, col=None):
        for _ in range(k):
            ang = rnd.uniform(-math.pi, math.pi)
            sp = rnd.uniform(.3, 1) * spd
            parts.append([px, py, math.cos(ang) * sp, math.sin(ang) * sp - up, 0, life * rnd.uniform(.6, 1), size, kind, col])

    keep = []
    for fi in range(n):
        t = fi * dt
        q = np.zeros((H // 4, W // 4, 3), np.uint8)
        hq = np.zeros((H // 2, W // 2, 3), np.uint8)
        sp = np.zeros((H, W, 3), np.uint8)
        lay = {"rgb": np.zeros((Y1 - Y0, X1 - X0, 3), np.float32), "a": np.zeros((Y1 - Y0, X1 - X0), np.float32)}

        def dan(m, rgb=None, alpha=1.0):
            """dán chữ (mặt nạ m 0–1 cỡ khung, màu rgb HxWx3 hoặc BGR) lên lớp chữ — chồng như sơn (tính trong vùng quanh chữ)"""
            A = np.clip(m[Y0:Y1, X0:X1] * alpha, 0, 1)
            col = fill[Y0:Y1, X0:X1] if rgb is None else (rgb[Y0:Y1, X0:X1] if getattr(rgb, "ndim", 1) == 3 else np.asarray(rgb, np.float32)[None, None, :])
            lay["rgb"][:] = lay["rgb"] * (1 - A[:, :, None]) + col * A[:, :, None]
            lay["a"][:] = lay["a"] + A * (1 - lay["a"])
        def bong(m, alpha=0.45):
            """bóng đổ mềm dưới chữ — chữ đọc rõ trên nền sáng / rối"""
            b_ = cv2.GaussianBlur(cv2.warpAffine(m, np.float32([[1, 0, 0], [0, 1, max(4, sizes[0] * 0.06)]]), (W, H)), (0, 0), max(6, sizes[0] * 0.08))
            dan(b_, rgb=(0, 0, 0), alpha=alpha)
        c = SimpleNamespace(bong=bong, t=t, dai=dai, p=t / dai, fi=fi, dt=dt, W=W, H=H, mask=mask, m8=m8, edge=edge, pts=pts, epts=epts,
                            box=box, fill=fill, c1=c1, c2=c2, q=q, hq=hq, sp=sp, dan=dan, emit=emit, parts=parts, rnd=rnd,
                            state=state, cv2=cv2, np=np, math=math, ease=bam_vat.ease, vung=(X0, Y0, X1, Y1))
        plug.ve(c)
        # hạt
        alive = []
        for p in parts:
            p[4] += dt
            if p[4] >= p[5]:
                continue
            lf = 1 - p[4] / p[5]
            ox_, oy_ = p[0], p[1]
            if p[7] == "ember":
                p[3] -= 60 * dt
            elif p[7] == "dust":
                p[2] *= .985
                p[3] *= .985
            else:
                p[3] += 500 * dt
                p[2] *= .97
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            col = p[8] if p[8] is not None else (120, 220, 255)
            cc = tuple(int(v * lf) for v in col)
            if p[7] == "spark":
                cv2.line(sp, (int(ox_), int(oy_)), (int(p[0]), int(p[1])), cc, max(1, int(p[6] * lf)), cv2.LINE_AA)
            else:
                cv2.circle(hq, (int(p[0] / 2), int(p[1] / 2)), max(1, int(p[6] * (0.5 + lf) / 2)), cc, -1, cv2.LINE_AA)
            alive.append(p)
        parts[:] = alive
        glow = np.zeros((H, W, 3), np.uint8)
        if q.any():
            glow = cv2.add(glow, cv2.resize(cv2.GaussianBlur(q, (0, 0), getattr(plug, "MO_Q", 8)), (W, H)))
        if hq.any():
            glow = cv2.add(glow, cv2.resize(cv2.add(cv2.GaussianBlur(hq, (0, 0), getattr(plug, "MO", 3)), cv2.GaussianBlur(hq, (0, 0), 1)), (W, H)))
        if sp.any():
            glow = cv2.add(glow, cv2.add(sp, cv2.GaussianBlur(sp, (0, 0), 2.5)))
        # ra: mờ dần 0,25 giây cuối (trừ kiểu tự lo phần kết)
        fo = 1.0 if getattr(plug, "TU_KET", False) else 1 - bam_vat.ease((t - (dai - 0.25)) / 0.25)
        g = glow[Y0:Y1, X0:X1].astype(np.float32) * fo
        A = lay["a"] * fo
        ga = np.clip(g.max(axis=2) / 255.0, 0, 1)
        alpha = np.clip(A + ga * (1 - A), 0, 1)
        prem = lay["rgb"] * A[:, :, None] + g * (1 - A[:, :, None]) + g * A[:, :, None] * 0.35
        rgb = np.clip(prem / np.maximum(alpha, 1e-3)[:, :, None], 0, 255)
        out = np.zeros((H, W, 4), np.uint8)
        out[Y0:Y1, X0:X1] = np.dstack([rgb, alpha * 255]).astype(np.uint8)
        if trk:
            bx = bam_vat.box_at(trk, tu + t)
            anc = np.array([bx[0] + bx[2] / 2, bx[1]])
            anchor0 = anc if anchor0 is None else anchor0
            dx, dy = anc - anchor0 + np.array(lech)
            out = cv2.warpAffine(out, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H))
        bam_vat.imwrite_u(str(dst / f"{fi + 1:04d}.webp"), out, [cv2.IMWRITE_WEBP_QUALITY, 92])
        if fi in (int(n * .15), int(n * .4), int(n * .65), int(n * .9)):
            keep.append(out)
    (dst / "fx.json").write_text(json.dumps({"fps": FPS, "w": W, "h": H, "ext": "webp", "screen": False, "chu": chu, "kieu": kieu,
                                             "dai": dai}, ensure_ascii=False), encoding="utf-8")
    # ảnh xem thử
    bg = None
    nen = o(a, "--nen", float)
    if nen is not None:
        try:
            video = bam_vat.main_video(folder)
            mp_ = bam_vat.mapper(folder, video)
            _, _, vw, vh, _, k, ox, oy = mp_
            fw, fh = int(round(vw * k)) // 2 * 2, int(round(vh * k)) // 2 * 2
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{nen:.3f}", "-i", str(video), "-frames:v", "1", "-vf", f"scale={fw}:{fh}",
                                  "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
            bg = np.frombuffer(raw, np.uint8)[:fw * fh * 3].reshape(fh, fw, 3)[int(-oy):int(-oy) + H, int(-ox):int(-ox) + W]
        except Exception:
            bg = None
    if bg is None:
        yy, xx = np.mgrid[0:H, 0:W]
        bg = np.where(((xx // 60 + yy // 60) % 2)[:, :, None] == 0, 70, 95).astype(np.uint8).repeat(3, 2)
    tiles = []
    for out in keep:
        al = out[:, :, 3:4].astype(np.float32) / 255
        im = (bg.astype(np.float32) * (1 - al) + out[:, :, :3].astype(np.float32) * al).astype(np.uint8)
        tiles.append(cv2.resize(im, (W // 2, H // 2)))
    pv = folder / "_work" / "chu-vfx"
    pv.mkdir(parents=True, exist_ok=True)
    bam_vat.imwrite_u(str(pv / f"{name}.jpg"), np.vstack([np.hstack(tiles[i:i + 2]) for i in range(0, len(tiles) - 1, 2)]))
    rel = dst.relative_to(folder).as_posix()
    print(f"Đã dựng chữ '{chu}' kiểu {kieu}: {n} khung → {rel}. XEM: {pv / (name + '.jpg')}")
    print(f'Khối: {{"type": "blenderFx", "fx": "{rel}", "start": <giây xuất>, "end": <start + {dai:g}>, "fadeIn": 0, "fadeOut": 0, "z": 40}}')


if __name__ == "__main__":
    main(sys.argv[1:])
