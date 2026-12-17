"""ĐỔI ÁO trong video (không cần AI tạo sinh, chạy offline): tách vùng ÁO từng khung (MediaPipe selfie multiclass), tô màu / hoạ tiết
mới nhưng GIỮ NẾP VẢI, bóng đổ của áo cũ; tay che áo vẫn nằm trên. Đổi giữa nhiều kiểu áo bằng vạch sáng quét từ cổ xuống.
Hợp nhất với áo gốc SÁNG MÀU, trơn (trắng, kem, xám nhạt). Áo gốc đen / hoạ tiết to thì hoạ tiết cũ lộ qua.

  ./chay.sh doi_ao.py "<folder>" <tên> --tu 24.9 --den 28.6 --chuoi "len-noel@25.55, mau:#1e1d1f@26.75, mau:#142850@27.85"
     --chuoi: các kiểu áo @ giây VIDEO GỐC bắt đầu quét sang kiểu đó (trước lần quét đầu = áo gốc). Kiểu:
        len-noel            áo len Noel (đỏ, bông tuyết, cây thông)
        len-ke              áo len kẻ ngang (2 màu: len-ke:#1f3a5f:#e8e2d0)
        mau:#rrggbb         đổi màu trơn (đen #1e1d1f, navy #142850, đỏ đô #5a1420, xanh rêu #2f4a2a, be #c8b496…)
        anh:<file ảnh>      hoạ tiết lấy từ ảnh vải trong dự án (lặp kín, ví dụ assets/cua-ban/vai-hoa.jpg)
     --quet 0.6: thời gian vạch sáng quét (giây); --khong-quet: đổi ngay, không vạch sáng.
  → fx/doi-ao-<tên>/ (khung jpg đủ hình, fx.json) + in khối blenderFx (blend normal, PHỦ KÍN đúng đoạn đó):
     {"type": "blenderFx", "fx": "fx/doi-ao-<tên>", "start": …, "end": …, "fadeIn": 0, "fadeOut": 0, "z": 5}
  z thấp (5): nằm dưới chữ / phụ đề. Tên kiểu áo hiện bằng khối chip / text riêng (đúng lúc quét).
Đoạn phải nằm trong 1 cảnh liền (không qua điểm cắt). Mô hình ~16MB tự tải lần đầu vào models/.
"""
import json
import math
import random
import subprocess
import sys
import urllib.request
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bam_vat  # noqa: E402

MODEL = ROOT / "models" / "selfie_multiclass_256x256.tflite"
URL = "https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite"
FPS = 30


def ensure():
    try:
        import mediapipe  # noqa: F401
    except Exception:
        print("Cài thư viện tách vùng (mediapipe, 1 lần)...", flush=True)
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "mediapipe"])
    if not MODEL.exists():
        print("Tải mô hình tách áo (~16MB, 1 lần)...", flush=True)
        MODEL.parent.mkdir(parents=True, exist_ok=True)
        tmp = MODEL.with_suffix(".tmp")
        urllib.request.urlretrieve(URL, tmp)
        tmp.replace(MODEL)


def hexbgr(h):
    h = h.strip().lstrip("#")
    return np.array([int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16)], np.float32)


def knit(grid_bgr, c=16, seed=1):
    """lưới màu (mỗi ô = 1 mũi đan) -> ảnh vải len có mũi chữ V"""
    import cv2
    rows, cols = grid_bgr.shape[:2]
    h, w = rows * c, cols * c
    tex = cv2.resize(grid_bgr, (w, h), interpolation=cv2.INTER_NEAREST).astype(np.float32)
    yy, xx = np.mgrid[0:c, 0:c]
    v = np.abs(np.abs(xx - c / 2 + .5) - (c - 1 - yy) * 0.45)
    st = 0.72 + 0.28 * np.clip(1 - v / 3.5, 0, 1)
    st[:, c // 2 - 1:c // 2 + 1] *= 0.8
    tile = np.tile(st, (rows, cols))
    noise = cv2.GaussianBlur(np.random.default_rng(seed).normal(1, .06, (h, w)).astype(np.float32), (0, 0), 1)
    return np.clip(tex * (tile * noise)[:, :, None], 0, 255)


def tex_len_noel(w=1600, h=1200, c=16):
    red, wht, grn = (40, 30, 200), (235, 240, 245), (60, 110, 30)
    rows, cols = h // c + 1, w // c + 1
    g = np.zeros((rows, cols, 3), np.uint8)
    g[:] = red
    flake = ["..#..", "#.#.#", ".###.", "#.#.#", "..#.."]
    tree = ["...#...", "..###..", ".#####.", "#######", "...#..."]

    def stamp(p, r0, c0, col):
        for i, line in enumerate(p):
            for j, ch in enumerate(line):
                if ch == "#" and 0 <= r0 + i < rows and 0 <= c0 + j < cols:
                    g[r0 + i, c0 + j] = col
    for b in range(0, rows, 22):
        g[b:b + 1] = wht
        g[min(rows - 1, b + 8):min(rows, b + 9)] = wht
        for k in range(cols):
            if (k + b) % 4 == 0:
                g[min(rows - 1, b + 2), k] = wht
            if (k + b) % 4 == 2:
                g[min(rows - 1, b + 6), k] = wht
        for cc in range(1, cols, 9):
            stamp(flake, b + 2, cc, wht)
        for cc in range(3, cols, 12):
            stamp(tree, b + 12, cc, grn if (cc // 12) % 2 else wht)
        for cc in range(9, cols, 12):
            stamp(flake, b + 12, cc, wht)
    return knit(g, c)


def tex_len_ke(c1, c2, w=1600, h=1200, c=16):
    rows, cols = h // c + 1, w // c + 1
    g = np.zeros((rows, cols, 3), np.uint8)
    for r in range(rows):
        g[r] = c1 if (r // 5) % 2 == 0 else c2
    return knit(g, c)


def make_look(spec, folder):
    import cv2
    spec = spec.strip()
    if spec == "len-noel":
        return ("tex", tex_len_noel())
    if spec.startswith("len-ke"):
        p = spec.split(":")
        c1 = hexbgr(p[1]) if len(p) > 1 else hexbgr("#1f3a5f")
        c2 = hexbgr(p[2]) if len(p) > 2 else hexbgr("#e8e2d0")
        return ("tex", tex_len_ke(c1.astype(np.uint8), c2.astype(np.uint8)))
    if spec.startswith("mau:"):
        return ("mau", hexbgr(spec[4:]))
    if spec.startswith("anh:"):
        im = bam_vat.imread_u(str(folder / spec[4:]))
        if im is None:
            raise SystemExit(f"Không đọc được ảnh vải {spec[4:]}")
        # làm phẳng sáng (giữ hoạ tiết), lặp kín 1600x1200
        im = im.astype(np.float32)
        reps = (1200 // im.shape[0] + 1, 1600 // im.shape[1] + 1, 1)
        return ("tex", np.tile(im, reps)[:1200, :1600])
    raise SystemExit(f"Kiểu áo không có: {spec} (len-noel | len-ke | mau:#rrggbb | anh:<file>)")


def main(a):
    import cv2
    if len(a) < 2:
        sys.exit(__doc__)
    folder = Path(a[0]).resolve()
    name = a[1]
    try:
        from tiendo import stop_guard
        stop_guard(folder)
    except ImportError:
        pass
    t0, t1 = bam_vat.opt(a, "--tu", float), bam_vat.opt(a, "--den", float)
    chuoi = bam_vat.opt(a, "--chuoi")
    if t0 is None or t1 is None or not chuoi:
        sys.exit(__doc__)
    quet = 0.0 if "--khong-quet" in a else bam_vat.opt(a, "--quet", float, 0.6)
    looks = []
    for part in chuoi.split(","):
        spec, at = part.rsplit("@", 1)
        looks.append((float(at), make_look(spec, folder)))
    looks.sort(key=lambda x: x[0])
    ensure()
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=BaseOptions(model_asset_path=str(MODEL)), output_confidence_masks=True))

    video = bam_vat.main_video(folder)
    W, H, vw, vh, fps, k, ox, oy = bam_vat.mapper(folder, video)
    vf_w, vf_h = int(round(vw * k)) // 2 * 2, int(round(vh * k)) // 2 * 2
    cx0, cy0 = int(round(-ox)), int(round(-oy))
    dst = folder / "fx" / f"doi-ao-{name}"
    dst.mkdir(parents=True, exist_ok=True)
    for f in dst.glob("[0-9][0-9][0-9][0-9].jpg"):
        f.unlink()
    rnd = random.Random(4)
    pm, anc, parts = None, None, []
    n = 0
    for fr in bam_vat.read_frames(video, t0, t1, vf_w, vf_h, fps=FPS):
        fr = np.ascontiguousarray(fr[cy0:cy0 + H, cx0:cx0 + W])
        t = t0 + n / FPS
        sm = cv2.resize(fr, (W // 2, H // 2))
        r = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(sm, cv2.COLOR_BGR2RGB)))
        m = cv2.resize(r.confidence_masks[4].numpy_view().squeeze().astype(np.float32), (W, H))
        pm = m if pm is None else pm * 0.45 + m * 0.55
        mm = cv2.GaussianBlur(np.clip((pm - 0.18) / 0.25, 0, 1), (0, 0), 1.5)
        ys, xs = np.nonzero(mm > 0.5)
        if len(ys):
            top = ys.min()
            band = xs[ys < top + 60]
            a_ = np.array([band.mean() if len(band) else xs.mean(), top], np.float32)
            anc = a_ if anc is None else anc * 0.8 + a_ * 0.2
        L = cv2.cvtColor(fr, cv2.COLOR_BGR2LAB)[:, :, 0]
        Lb = cv2.GaussianBlur(cv2.medianBlur(L, 9).astype(np.float32), (0, 0), 2.5)  # xoá hoạ tiết nhỏ của áo cũ, giữ nếp
        inside = mm > 0.6
        meanL = float(np.median(Lb[inside])) if inside.any() else 200.0
        shade = np.clip((Lb / max(30.0, meanL)) ** 1.8, 0.25, 1.35)

        def paint(look):
            kind, val = look
            if kind == "mau":
                return val[None, None, :] * shade[:, :, None] + np.maximum(0, shade[:, :, None] - 1.0) * 90
            th, tw = val.shape[:2]
            M = np.float32([[1, 0, anc[0] - tw / 2], [0, 1, anc[1] - 60]])
            tex = cv2.warpAffine(val, M, (W, H), borderMode=cv2.BORDER_WRAP)
            return tex * shade[:, :, None]
        cur = prev = None
        tsw = None
        for at, lk in looks:
            if t >= at:
                prev, cur, tsw = cur, lk, at
        res = fr.astype(np.float32)
        sy = None
        if cur is not None and anc is not None:
            e = bam_vat.ease((t - tsw) / quet) if quet > 0 else 1.0
            sy = (anc[1] - 40) + (H + 40 - (anc[1] - 40)) * e
            newc = paint(cur)
            oldc = paint(prev) if prev is not None else res
            rs = (np.arange(H, dtype=np.float32)[:, None] < sy).astype(np.float32)
            rs = np.repeat(cv2.GaussianBlur(np.repeat(rs, 8, 1), (0, 0), 6)[:, :1], W, 1)[:, :, None]
            cloth = newc * rs + oldc * (1 - rs)
            res = res * (1 - mm[:, :, None]) + cloth * mm[:, :, None]
            if e >= 1:
                sy = None
        res = np.clip(res, 0, 255).astype(np.uint8)
        hq = np.zeros((H // 2, W // 2, 3), np.uint8)
        sp = np.zeros((H, W, 3), np.uint8)
        if sy is not None:
            row = int(min(H - 1, max(0, sy)))
            xr = np.nonzero(mm[row] > 0.5)[0]
            if len(xr):
                x0, x1 = int(xr.min()), int(xr.max())
                cv2.line(hq, (x0 // 2 - 10, row // 2), (x1 // 2 + 10, row // 2), (120, 230, 255), 3, cv2.LINE_AA)
                cv2.line(sp, (x0 - 20, row), (x1 + 20, row), (200, 250, 255), 2, cv2.LINE_AA)
                for _ in range(5):
                    parts.append([rnd.uniform(x0, x1), row, rnd.uniform(-60, 60), rnd.uniform(-260, -60), 0, rnd.uniform(.15, .3)])
        alive = []
        for p in parts:
            p[4] += 1 / FPS
            if p[4] > p[5]:
                continue
            lf = 1 - p[4] / p[5]
            ox_, oy_ = p[0], p[1]
            p[3] += 500 / FPS
            p[0] += p[2] / FPS
            p[1] += p[3] / FPS
            cv2.line(sp, (int(ox_), int(oy_)), (int(p[0]), int(p[1])), (int(150 * lf), int(230 * lf), 255), 2, cv2.LINE_AA)
            alive.append(p)
        parts = alive
        if hq.any():
            res = cv2.add(res, cv2.resize(cv2.GaussianBlur(hq, (0, 0), 6), (W, H)))
        if sp.any():
            res = cv2.add(res, cv2.add(sp, cv2.GaussianBlur(sp, (0, 0), 3)))
        n += 1
        bam_vat.imwrite_u(str(dst / f"{n:04d}.jpg"), res, [cv2.IMWRITE_JPEG_QUALITY, 92])
    seg.close()
    if not n:
        raise SystemExit("Không đọc được khung nào (kiểm tra --tu/--den)")
    (dst / "fx.json").write_text(json.dumps({"fps": FPS, "w": W, "h": H, "ext": "jpg", "screen": False, "tu": t0, "den": t1,
                                             "chuoi": chuoi}, ensure_ascii=False), encoding="utf-8")
    rel = dst.relative_to(folder).as_posix()
    s_out, e_out = bam_vat.src2out(folder, t0), bam_vat.src2out(folder, t1)
    print(f"Đã dựng {n} khung → {rel} ({t0:.2f}–{t1:.2f}s gốc). XEM vài khung (giữa mỗi kiểu áo) trước khi dùng.")
    st = f"{s_out:.2f}" if s_out is not None else f"<giây xuất ứng với {t0:.2f}s gốc>"
    en = f"{e_out:.2f}" if e_out is not None else "…"
    print(f'Khối: {{"type": "blenderFx", "fx": "{rel}", "start": {st}, "end": {en}, "fadeIn": 0, "fadeOut": 0, "z": 5}}')
    for at, _ in looks:
        o = bam_vat.src2out(folder, at)
        if o is not None:
            print(f"  quét sang kiểu mới lúc {o:.2f}s (video xuất) — đặt chip tên áo + tiếng whoosh ở đây")


if __name__ == "__main__":
    main(sys.argv[1:])
