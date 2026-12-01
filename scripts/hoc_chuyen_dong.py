"""HỌC CHUYỂN ĐỘNG — mổ xẻ một hiệu ứng (video / GIF / quay màn hình / trang web), dựng lại bằng code, rồi SO TỪNG KHUNG với bản gốc
cho tới khi khớp. Cách làm giống skill Reanimate (github.com/NiazMorshed2007/reanimate, MIT) nhưng viết lại bằng Python + Chrome có sẵn
của tool -> chạy được trên Windows (không cần Bun / Playwright). Quy trình đầy đủ cho Claude: huong-dan/hoc-chuyen-dong.md

  hoc_chuyen_dong.py tach  "<video|gif>" "<thư mục>" [--tu 0:03] [--den 0:05] [--fps 30] [--cat x,y,w,h] [--rong 540]
        -> <thư mục>/khung/*.png + phan-tich.json + phan-tich.md (bảng chuyển động: lúc nào, bao lâu, từ → tới, easing)
           + bang-khung.jpg (khung có đánh số + giây) + hoat-dong.png (đường cong chuyển động theo thời gian)
  hoc_chuyen_dong.py web   "<link>" "<thư mục>" [--selector "#hero"] [--trigger load|scroll|hover|click] [--giay 3] [--rate 0.25]
        -> chụp trang thật (hiệu ứng làm chậm để đủ khung) + hoat-anh.json (thời lượng / easing / keyframes đọc thẳng từ trang) + phân tích
  hoc_chuyen_dong.py chup  "<thư mục cảnh>" "<thư mục>" [--fps 30] [--giay 6] [--data '{…}'] [--cat x,y,w,h]
        -> chụp BẢN LÀM LẠI (cảnh AI canhAI, tua từng khung) + phân tích. Bản làm lại là video thì dùng `tach`.
  hoc_chuyen_dong.py so    "<thư mục gốc>" "<thư mục bản làm lại>" "<thư mục so>" [--nguong 0.1] [--moi 2]
        -> so-sanh.md (độ lệch thời gian từng mốc, easing, % điểm ảnh khác, KẾT LUẬN + việc cần sửa tiếp) + so-sanh-*.jpg (gốc | làm lại | chỗ khác)
  hoc_chuyen_dong.py easing "<thư mục>" [--thuoc x|y|w|h|sang]  -> khớp easing cho 1 thuộc tính đã đo (in cubic-bezier cho CSS / GSAP)
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa
        pass

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402


# ---------------------------------------------------------------- tiện ích
def _opt(a, k, d=None):
    return a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d


def _ff(name):
    """ffmpeg / ffprobe: bản đi kèm tool (runtime/ffmpeg trên Windows) -> trong PATH"""
    for c in (ROOT / "runtime" / "ffmpeg" / "bin" / (name + ".exe"), ROOT / "runtime" / "ffmpeg" / (name + ".exe"), ROOT / "runtime" / "ffmpeg" / "bin" / name):
        if c.exists():
            return str(c)
    return shutil.which(name) or name


def _node():
    for c in (ROOT / "runtime" / "node" / "node.exe", ROOT / "runtime" / "node" / "bin" / "node"):
        if c.exists():
            return str(c)
    return shutil.which("node") or "node"


def _chrome():
    try:
        import canh_ai
        b = canh_ai.chrome()
        if b:
            return b
    except Exception:  # noqa
        pass
    for c in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"):
        if Path(c).exists():
            return c
    return ""


def _sec(s):
    if s is None:
        return None
    s = str(s)
    if ":" in s:
        p = [float(x) for x in s.split(":")]
        return p[-1] + 60 * p[-2] + (3600 * p[-3] if len(p) > 2 else 0)
    return float(s)


def _font(sz):
    for c in ("arial.ttf", "DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", r"C:\Windows\Fonts\arial.ttf"):
        try:
            return ImageFont.truetype(c, sz)
        except Exception:  # noqa
            continue
    return ImageFont.load_default()


def _frames(d: Path):
    return sorted((d / "khung").glob("*.png"))


def _load(paths, w=None, gray=True):
    out = []
    for p in paths:
        im = Image.open(p)
        if im.mode in ("RGBA", "LA"):  # khung trong suốt -> đặt lên nền xám để so được
            bg = Image.new("RGBA", im.size, (128, 128, 128, 255))
            bg.alpha_composite(im.convert("RGBA"))
            im = bg
        im = im.convert("L" if gray else "RGB")
        if w and im.width != w:
            im = im.resize((w, max(1, round(im.height * w / im.width))), Image.BILINEAR)
        out.append(np.asarray(im, dtype=np.float32))
    return out


# ---------------------------------------------------------------- easing
def _bez(x1, y1, x2, y2, n=200):
    s = np.linspace(0, 1, n)
    bx = 3 * (1 - s) ** 2 * s * x1 + 3 * (1 - s) * s ** 2 * x2 + s ** 3
    by = 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s ** 2 * y2 + s ** 3
    return bx, by


EASE = {
    "linear": lambda x: x, "easeInQuad": lambda x: x * x, "easeOutQuad": lambda x: 1 - (1 - x) ** 2,
    "easeInOutQuad": lambda x: np.where(x < 0.5, 2 * x * x, 1 - (-2 * x + 2) ** 2 / 2),
    "easeOutCubic": lambda x: 1 - (1 - x) ** 3, "easeInOutCubic": lambda x: np.where(x < 0.5, 4 * x ** 3, 1 - (-2 * x + 2) ** 3 / 2),
    "easeOutQuart": lambda x: 1 - (1 - x) ** 4, "easeOutQuint": lambda x: 1 - (1 - x) ** 5,
    "easeOutExpo": lambda x: np.where(x >= 1, 1, 1 - 2 ** (-10 * x)), "easeInOutSine": lambda x: -(np.cos(np.pi * x) - 1) / 2,
    "easeOutBack": lambda x: 1 + 2.70158 * (x - 1) ** 3 + 1.70158 * (x - 1) ** 2,
}
GSAP = {"linear": "none", "easeInQuad": "power1.in", "easeOutQuad": "power1.out", "easeInOutQuad": "power1.inOut", "easeOutCubic": "power2.out",
        "easeInOutCubic": "power2.inOut", "easeOutQuart": "power3.out", "easeOutQuint": "power4.out", "easeOutExpo": "expo.out",
        "easeInOutSine": "sine.inOut", "easeOutBack": "back.out(1.7)"}


def fit_easing(ts, vs):
    """ts (giây), vs (giá trị) của 1 đoạn chuyển động -> {best, rmse, bezier, overshoot, spring}"""
    ts, vs = np.asarray(ts, float), np.asarray(vs, float)
    if len(ts) < 4 or abs(vs[-1] - vs[0]) < 1e-6:
        return None
    x = (ts - ts[0]) / max(1e-9, ts[-1] - ts[0])
    y = (vs - vs[0]) / (vs[-1] - vs[0])
    over = float(max(0.0, y.max() - 1.0))
    res = sorted(((float(np.sqrt(np.mean((np.clip(f(x), -2, 2) - y) ** 2))), k) for k, f in EASE.items()))
    # cubic-bezier: dò lưới x1, x2 ∈ [0,1]; y1, y2 ∈ [-0.6, 1.6] (y tuyến tính theo y1, y2 -> tính cả lưới y một lần)
    best = (9.0, None)
    g = np.round(np.arange(0, 1.01, 0.05), 2)
    gy = np.round(np.arange(-0.6, 1.61, 0.05), 2)
    s_ = np.linspace(0, 1, 400)
    for x1 in g:
        for x2 in g:
            bx = 3 * (1 - s_) ** 2 * s_ * x1 + 3 * (1 - s_) * s_ ** 2 * x2 + s_ ** 3
            ss = np.interp(x, bx, s_)
            A, B, C = 3 * (1 - ss) ** 2 * ss, 3 * (1 - ss) * ss ** 2, ss ** 3
            Y = A[None, None, :] * gy[:, None, None] + B[None, None, :] * gy[None, :, None] + C[None, None, :]
            E = np.sqrt(np.mean((Y - y[None, None, :]) ** 2, axis=2))
            k = np.unravel_index(int(np.argmin(E)), E.shape)
            if E[k] < best[0]:
                best = (float(E[k]), (float(x1), float(gy[k[0]]), float(x2), float(gy[k[1]])))
    b = best[1]
    out = {"best": res[0][1], "rmse": round(res[0][0], 4), "gsap": GSAP[res[0][1]], "ke_tiep": res[1][1],
           "bezier": f"cubic-bezier({b[0]:.2f}, {b[1]:.2f}, {b[2]:.2f}, {b[3]:.2f})" if b else None, "bezier_rmse": round(best[0], 4),
           "overshoot": round(over, 3)}
    if over > 0.03:  # vượt quá đích rồi về: lò xo
        osc = int(np.sum(np.diff(np.sign(y - 1)) != 0))
        out["spring"] = {"vuot": f"{over * 100:.0f}%", "so_lan_dao": osc}
    return out


# ---------------------------------------------------------------- phân tích 1 chuỗi khung
def analyze(d: Path, fps: float, note: dict = None):
    paths = _frames(d)
    if len(paths) < 2:
        sys.exit(f"Không có khung trong {d / 'khung'}")
    G = _load(paths, w=360)
    h, w = G[0].shape
    n = len(G)
    act = np.array([0.0] + [float(np.mean(np.abs(G[i] - G[i - 1]))) for i in range(1, n)])
    thr = max(0.35, act.max() * 0.08)
    moving = act > thr
    spans, i = [], 0
    while i < n:
        if moving[i]:
            j = i
            while j + 1 < n and (moving[j + 1] or (j + 2 < n and moving[j + 2])):
                j += 1
            spans.append([i, j])
            i = j + 1
        else:
            i += 1
    peaks = [i for i in range(1, n - 1) if act[i] > thr * 2 and act[i] >= act[i - 1] and act[i] >= act[i + 1]]
    # vật chuyển động chính: vùng khác khung đầu (đã đi tới đâu) + vùng đổi so với khung trước (đang ở đâu)
    try:
        import cv2
    except Exception:  # noqa
        cv2 = None
    track = []
    for k in range(n):
        dm = (np.abs(G[k] - G[k - 1]) if k else np.zeros_like(G[0])) > 14
        box = None
        if dm.sum() > 12:
            if cv2 is not None:
                m8 = cv2.dilate(dm.astype(np.uint8), np.ones((5, 5), np.uint8))
                nlab, lab, st, cen = cv2.connectedComponentsWithStats(m8)
                if nlab > 1:
                    j = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
                    x0, y0, ww, hh = st[j, :4]
                    box = [int(x0), int(y0), int(ww), int(hh)]
            else:
                ys, xs = np.nonzero(dm)
                box = [int(xs.min()), int(ys.min()), int(xs.max() - xs.min()), int(ys.max() - ys.min())]
        sang = float(G[k][box[1]:box[1] + box[3], box[0]:box[0] + box[2]].mean()) if box else None
        track.append({"f": k, "t": round(k / fps, 3), "box": box, "sang": sang})
    sc, sv = 1 / w, 1 / h  # x, w theo tỉ lệ bề ngang; y, h theo tỉ lệ chiều cao (0–1) — không phụ thuộc cỡ khung
    med = float(np.median(act[1:])) if n > 2 else 0
    cuts = [round(i / fps, 3) for i in range(1, n) if act[i] > max(4.0, med * 2.2) and act[i] > 1.8 * max(act[i - 1], act[i + 1] if i + 1 < n else 0)]
    rows = []
    for a, b in spans:
        seg = [tr for tr in track[a:b + 1] if tr["box"]]
        row = {"tu": round(a / fps, 3), "den": round(b / fps, 3), "ms": round((b - a + 1) / fps * 1000), "dinh": round(float(act[a:b + 1].max()), 2)}
        if len(seg) >= 4:
            cx = [(s["box"][0] + s["box"][2] / 2) * sc for s in seg]
            cy = [(s["box"][1] + s["box"][3] / 2) * sv for s in seg]
            sz = [s["box"][2] * sc for s in seg]
            tt = [s["t"] for s in seg]
            row["vung_dau"] = [round(seg[0]["box"][0] * sc, 3), round(seg[0]["box"][1] * sv, 3), round(seg[0]["box"][2] * sc, 3), round(seg[0]["box"][3] * sv, 3)]
            row["vung_cuoi"] = [round(seg[-1]["box"][0] * sc, 3), round(seg[-1]["box"][1] * sv, 3), round(seg[-1]["box"][2] * sc, 3), round(seg[-1]["box"][3] * sv, 3)]
            moves = {"x": cx, "y": cy, "w": sz}
            best_k = max(moves, key=lambda k: abs(moves[k][-1] - moves[k][0]))
            if abs(moves[best_k][-1] - moves[best_k][0]) > 0.02:
                row["thuoc"] = best_k
                row["tu_gia_tri"], row["toi_gia_tri"] = round(moves[best_k][0], 3), round(moves[best_k][-1], 3)
                row["easing"] = fit_easing(tt, moves[best_k])
        if b - a > fps * 1.5:  # đoạn dài: chuyển động lặp đều? (radar quét, xoay, nhấp nháy) -> chu kỳ từ tự tương quan
            x = act[a:b + 1] - act[a:b + 1].mean()
            if np.linalg.norm(x) > 0:
                ac = np.correlate(x, x, "full")[len(x) - 1:] / (np.dot(x, x) + 1e-9)
                lo = int(fps * 0.25)
                if len(ac) > lo + 2:
                    k = lo + int(np.argmax(ac[lo:len(ac) // 2])) if len(ac) // 2 > lo else 0
                    if k and ac[k] > 0.3:
                        row["chu_ky_s"] = round(k / fps, 2)
        rows.append(row)
    res = {"cat_canh": cuts, "fps": fps, "so_khung": n, "co": [int(Image.open(paths[0]).width), int(Image.open(paths[0]).height)], "nguong": round(thr, 3),
           "hoat_dong": [round(float(x), 3) for x in act], "doan": rows, "dinh": [round(p / fps, 3) for p in peaks], "theo_doi": track}
    if note:
        res.update(note)
    (d / "phan-tich.json").write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
    _sheet(paths, d / "bang-khung.jpg", fps)
    _curve(act, thr, spans, fps, d / "hoat-dong.png")
    _md(d, res)
    return res


def _sheet(paths, out, fps, cols=8, maxn=48):
    step = max(1, math.ceil(len(paths) / maxn))
    pick = list(range(0, len(paths), step))
    im0 = Image.open(paths[0])
    cw = 220
    ch = round(im0.height * cw / im0.width)
    rows = math.ceil(len(pick) / cols)
    sh = Image.new("RGB", (cw * cols, (ch + 26) * rows), (24, 24, 24))
    dr = ImageDraw.Draw(sh)
    fnt = _font(16)
    for k, i in enumerate(pick):
        im = Image.open(paths[i]).convert("RGBA")
        bg = Image.new("RGBA", im.size, (110, 110, 110, 255))
        bg.alpha_composite(im)
        x, y = (k % cols) * cw, (k // cols) * (ch + 26)
        sh.paste(bg.convert("RGB").resize((cw, ch)), (x, y + 26))
        dr.text((x + 6, y + 4), f"#{i + 1}  {i / fps:.2f}s", fill=(255, 215, 110), font=fnt)
    sh.save(out, quality=86)


def _curve(act, thr, spans, fps, out):
    W, H = 1200, 300
    im = Image.new("RGB", (W, H), (18, 20, 26))
    dr = ImageDraw.Draw(im)
    n = len(act)
    mx = max(1e-6, float(act.max()))
    X = lambda i: 40 + (W - 60) * i / max(1, n - 1)  # noqa: E731
    Y = lambda v: H - 30 - (H - 60) * v / mx  # noqa: E731
    for a, b in spans:
        dr.rectangle([X(a), 20, X(b), H - 30], fill=(40, 60, 90))
    dr.line([(X(0), Y(thr)), (X(n - 1), Y(thr))], fill=(120, 80, 80))
    dr.line([(X(i), Y(float(v))) for i, v in enumerate(act)], fill=(120, 220, 255), width=2)
    fnt = _font(14)
    for s in range(0, int(n / fps) + 1):
        dr.text((X(s * fps), H - 24), f"{s}s", fill=(200, 200, 200), font=fnt)
    dr.text((44, 4), "mức chuyển động theo khung (vùng xanh = đoạn đang chuyển động)", fill=(230, 230, 230), font=fnt)
    im.save(out)


def _md(d: Path, r: dict):
    L = [f"# Phân tích chuyển động — {d.name}", "",
         f"{r['so_khung']} khung · {r['fps']} khung/giây · {r['so_khung'] / r['fps']:.2f} giây · cỡ {r['co'][0]}×{r['co'][1]}", "",
         "Toạ độ tính theo TỈ LỆ khung (x, w theo bề ngang; y, h theo chiều cao; 0–1). Dòng có `?` = chưa đo được, phải đọc khung (bang-khung.jpg) để điền.", "",
         "| # | từ (s) | tới (s) | dài (ms) | thuộc tính | từ → tới | easing gần nhất | cubic-bezier | GSAP |", "|---|---|---|---|---|---|---|---|---|"]
    for i, row in enumerate(r["doan"], 1):
        e = row.get("easing") or {}
        L.append(f"| {i} | {row['tu']} | {row['den']} | {row['ms']} | {row.get('thuoc', '?')} | "
                 f"{row.get('tu_gia_tri', '?')} → {row.get('toi_gia_tri', '?')} | {e.get('best', '?')}{' (lò xo ' + e['spring']['vuot'] + ')' if e.get('spring') else ''} | "
                 f"{e.get('bezier', '?')} | {e.get('gsap', '?')} |")
    for i, row in enumerate(r["doan"], 1):
        if row.get("chu_ky_s"):
            L.append(f"\nĐoạn {i}: chuyển động LẶP ĐỀU, chu kỳ ~{row['chu_ky_s']} s (quét / xoay / nhấp nháy).")
    if r.get("cat_canh"):
        L += ["", "Cắt cảnh / đổi cảnh đột ngột ở (giây): " + ", ".join(str(x) for x in r["cat_canh"])]
    if r.get("dinh"):
        L += ["", "Mốc mạnh nhất (giây): " + ", ".join(str(x) for x in r["dinh"][:20])]
    if r.get("hoat_anh"):
        L += ["", "## Thông số đọc thẳng từ trang (chính xác — ưu tiên dùng)", "", "| đối tượng | tên | thời lượng ms | trễ ms | easing | lặp |", "|---|---|---|---|---|---|"]
        for an in r["hoat_anh"][:40]:
            kf = an.get("keyframes") or []
            ez = an.get("easing")
            if (not ez or ez == "linear") and kf and kf[0].get("easing") and kf[0]["easing"] != "linear":
                ez = kf[0]["easing"] + " (keyframe)"
            props = sorted({k for f in kf for k in f if k not in ("offset", "easing")})
            L.append(f"| {an.get('target')} | {an.get('name')} | {an.get('duration')} | {an.get('delay')} | {ez} | {an.get('iterations')} |" + (f" thuộc tính: {', '.join(props)}" if props else ""))
    L += ["", "Ảnh: bang-khung.jpg (khung đánh số), hoat-dong.png (đường cong chuyển động). Số liệu đầy đủ: phan-tich.json."]
    (d / "phan-tich.md").write_text("\n".join(L), encoding="utf-8")


# ---------------------------------------------------------------- lệnh
def cmd_tach(a):
    src, d = Path(a[0]), Path(a[1])
    if not src.exists():
        sys.exit(f"Không thấy file: {src}")
    fps = float(_opt(a, "--fps", 30))
    tu, den = _sec(_opt(a, "--tu")), _sec(_opt(a, "--den"))
    rong = int(_opt(a, "--rong", 540))
    (d / "khung").mkdir(parents=True, exist_ok=True)
    for f in (d / "khung").glob("*.png"):
        f.unlink()
    vf = [f"fps={fps:g}"]
    if _opt(a, "--cat"):
        x, y, w, h = _opt(a, "--cat").split(",")
        vf.append(f"crop={w}:{h}:{x}:{y}")
    vf.append(f"scale={rong}:-2:flags=lanczos")
    cmd = [_ff("ffmpeg"), "-v", "error", "-y"] + (["-ss", str(tu)] if tu is not None else []) + (["-to", str(den)] if den is not None else []) + \
          ["-i", str(src), "-vf", ",".join(vf), str(d / "khung" / "%04d.png")]
    if tu is not None and den is not None:  # -to sau -ss trước -i tính theo vị trí gốc
        cmd = [_ff("ffmpeg"), "-v", "error", "-y", "-ss", str(tu), "-t", str(den - tu), "-i", str(src), "-vf", ",".join(vf), str(d / "khung" / "%04d.png")]
    subprocess.run(cmd, check=True)
    r = analyze(d, fps, {"nguon": str(src), "tu": tu, "den": den})
    _bao(d, r)


def cmd_web(a):
    url, d = a[0], Path(a[1])
    b = _chrome()
    if not b:
        sys.exit("Không thấy Chrome / Edge để chụp trang")
    fps = float(_opt(a, "--fps", 30))
    cmd = [_node(), str(ROOT / "scripts" / "hoc_chup.mjs"), "web", url, "--out", str(d / "khung"), "--chrome", b, "--fps", f"{fps:g}"]
    for k in ("--selector", "--trigger", "--giay", "--rate", "--vw", "--vh"):
        if _opt(a, k):
            cmd += [k, _opt(a, k)]
    subprocess.run(cmd, check=True, cwd=str(ROOT))
    note = {"nguon": url}
    ha = d / "hoat-anh.json"
    if ha.exists():
        note["hoat_anh"] = json.loads(ha.read_text(encoding="utf-8")).get("animations", [])
    r = analyze(d, fps, note)
    _bao(d, r)


def cmd_chup(a):
    scene, d = Path(a[0]), Path(a[1])
    if not (scene / "index.html").exists():
        sys.exit(f"Không thấy {scene / 'index.html'}")
    try:
        import canh_ai
        canh_ai.sync_lib(scene)
    except Exception:  # noqa
        pass
    b = _chrome()
    if not b:
        sys.exit("Không thấy Chrome để chụp cảnh")
    fps = float(_opt(a, "--fps", 30))
    cmd = [_node(), str(ROOT / "scripts" / "hoc_chup.mjs"), "scene", str(scene), "--out", str(d / "khung"), "--chrome", b, "--fps", f"{fps:g}"]
    for k in ("--giay", "--data", "--w", "--h"):
        if _opt(a, k):
            cmd += [k, _opt(a, k)]
    subprocess.run(cmd, check=True, cwd=str(ROOT))
    if _opt(a, "--cat") or _opt(a, "--rong"):  # cắt cùng vùng với bản gốc rồi thu nhỏ
        x, y, w, h = (_opt(a, "--cat") or "").split(",") if _opt(a, "--cat") else (None,) * 4
        rong = int(_opt(a, "--rong", 540))
        for p in _frames(d):
            im = Image.open(p)
            if x is not None:
                im = im.crop((int(x), int(y), int(x) + int(w), int(y) + int(h)))
            im.resize((rong, round(im.height * rong / im.width)), Image.LANCZOS).save(p)
    r = analyze(d, fps, {"nguon": str(scene)})
    _bao(d, r)


def cmd_easing(a):
    d = Path(a[0])
    r = json.loads((d / "phan-tich.json").read_text(encoding="utf-8"))
    k = _opt(a, "--thuoc", "x")
    tr = [t for t in r["theo_doi"] if t["box"]]
    get = {"x": lambda b: b[0] + b[2] / 2, "y": lambda b: b[1] + b[3] / 2, "w": lambda b: b[2], "h": lambda b: b[3]}
    if k == "sang":
        ts, vs = [t["t"] for t in tr], [t["sang"] for t in tr]
    else:
        ts, vs = [t["t"] for t in tr], [get[k](t["box"]) for t in tr]
    print(json.dumps(fit_easing(ts, vs), ensure_ascii=False, indent=1))


def _bao(d, r):
    print(f"XONG phân tích {r['so_khung']} khung: {len(r['doan'])} đoạn chuyển động.")
    print(f"  ĐỌC: {d / 'phan-tich.md'}  ·  XEM: {d / 'bang-khung.jpg'}, {d / 'hoat-dong.png'}")


# ---------------------------------------------------------------- so sánh
def cmd_so(a):
    A, B, O = Path(a[0]), Path(a[1]), Path(a[2])
    O.mkdir(parents=True, exist_ok=True)
    ra = json.loads((A / "phan-tich.json").read_text(encoding="utf-8"))
    rb = json.loads((B / "phan-tich.json").read_text(encoding="utf-8"))
    fps = ra["fps"]
    nguong = float(_opt(a, "--nguong", 0.1))
    pa, pb = _frames(A), _frames(B)
    w = 360
    GA, GB = _load(pa, w), _load(pb, w)
    if GB and GB[0].shape != GA[0].shape:  # khác tỉ lệ -> đưa về cỡ bản gốc
        GB = [np.asarray(Image.fromarray(g.astype(np.uint8)).resize((GA[0].shape[1], GA[0].shape[0])), dtype=np.float32) for g in GB]
    aa, ab = np.array(ra["hoat_dong"]), np.array(rb["hoat_dong"])
    # lệch thời gian chung: tương quan chéo đường cong chuyển động (±1 giây)
    best = (-1e9, 0)
    span = int(fps)
    for lag in range(-span, span + 1):
        x = aa[max(0, lag):len(aa) + min(0, lag)]
        y = ab[max(0, -lag):len(ab) + min(0, -lag)]
        m = min(len(x), len(y))
        if m < 5:
            continue
        x, y = x[:m] - x[:m].mean(), y[:m] - y[:m].mean()
        c = float(np.dot(x, y) / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-9))
        if c > best[0]:
            best = (c, lag)
    lag = best[1]  # bản làm lại chậm hơn gốc `lag` khung (âm = nhanh hơn)
    # khác biệt từng khung (sau khi bù lệch)
    pairs = [(i, i - lag) for i in range(len(GA)) if 0 <= i - lag < len(GB)]
    mis, mean = [], []
    for i, j in pairs:
        dd = np.abs(GA[i] - GB[j]) / 255
        mis.append(float((dd > nguong).mean()))
        mean.append(float(dd.mean()))
    mis_a = float(np.mean(mis)) if mis else 1.0
    worst = sorted(range(len(mis)), key=lambda k: -mis[k])[:5]
    # mốc thời gian: đầu / cuối từng đoạn chuyển động, ghép theo thứ tự
    ev = []
    for k, (x, y) in enumerate(zip(ra["doan"], rb["doan"])):
        ev.append({"doan": k + 1, "bat_dau_ms": round((y["tu"] - x["tu"]) * 1000), "ket_thuc_ms": round((y["den"] - x["den"]) * 1000),
                   "easing_goc": (x.get("easing") or {}).get("best"), "easing_lai": (y.get("easing") or {}).get("best"),
                   "do_dai_goc": x.get("toi_gia_tri") and x.get("tu_gia_tri") is not None and round(x["toi_gia_tri"] - x["tu_gia_tri"], 3),
                   "do_dai_lai": y.get("toi_gia_tri") and y.get("tu_gia_tri") is not None and round(y["toi_gia_tri"] - y["tu_gia_tri"], 3)})
    fam = lambda e: (e or "").replace("ease", "").replace("InOut", "|io").replace("Out", "|o").replace("In", "|i").split("|")[-1]  # noqa: E731
    t_ok = all(abs(e["bat_dau_ms"]) <= 80 and abs(e["ket_thuc_ms"]) <= 80 for e in ev) and len(ra["doan"]) == len(rb["doan"])
    e_ok = all(fam(e["easing_goc"]) == fam(e["easing_lai"]) or not e["easing_goc"] or not e["easing_lai"] for e in ev)
    lag_ms = round(lag / fps * 1000)
    move_ok = t_ok and e_ok and abs(lag_ms) <= 1000 / fps + 1
    look_ok = mis_a <= 0.02
    # ảnh so sánh: gốc | làm lại | chỗ khác (đỏ)
    moi = int(_opt(a, "--moi", 2))
    pick = pairs[::max(1, moi)][:60]
    cw = 200
    ch = round(GA[0].shape[0] * cw / GA[0].shape[1])
    per = 12
    pages = []
    for pg in range(0, len(pick), per):
        chunk = pick[pg:pg + per]
        sh = Image.new("RGB", (cw * 3 + 20, (ch + 22) * len(chunk)), (20, 20, 20))
        dr = ImageDraw.Draw(sh)
        fnt = _font(14)
        for r_, (i, j) in enumerate(chunk):
            ia = Image.open(pa[i]).convert("RGB").resize((cw, ch))
            ib = Image.open(pb[j]).convert("RGB").resize((cw, ch))
            dd = np.abs(np.asarray(ia, np.float32) - np.asarray(ib, np.float32)).mean(axis=2) / 255
            heat = np.zeros((ch, cw, 3), np.uint8)
            heat[..., 0] = np.clip(dd * 4 * 255, 0, 255).astype(np.uint8)
            heat[..., 1] = (np.asarray(ia.convert("L")) * 0.25).astype(np.uint8)
            y = r_ * (ch + 22)
            sh.paste(ia, (0, y + 22))
            sh.paste(ib, (cw + 10, y + 22))
            sh.paste(Image.fromarray(heat), (2 * cw + 20, y + 22))
            dr.text((4, y + 3), f"gốc #{i + 1} {i / fps:.2f}s", fill=(255, 215, 110), font=fnt)
            dr.text((cw + 14, y + 3), f"làm lại #{j + 1}", fill=(150, 220, 255), font=fnt)
            dr.text((2 * cw + 24, y + 3), f"khác {mis[pairs.index((i, j))] * 100:.1f}%", fill=(255, 120, 120), font=fnt)
        p = O / f"so-sanh-{len(pages) + 1}.jpg"
        sh.save(p, quality=85)
        pages.append(p.name)
    # báo cáo + việc cần sửa
    todo = []
    if abs(lag_ms) > 1000 / fps + 1:
        todo.append(f"Cả hiệu ứng {'chậm' if lag > 0 else 'sớm'} {abs(lag_ms)} ms so với gốc -> dời mốc bắt đầu {'-' if lag > 0 else '+'}{abs(lag_ms) / 1000:.3f}s.")
    if len(ra["doan"]) != len(rb["doan"]):
        todo.append(f"Số đoạn chuyển động khác: gốc {len(ra['doan'])}, làm lại {len(rb['doan'])} -> xem hoat-dong.png hai bên, thiếu / thừa bước nào.")
    for e in ev:
        if abs(e["bat_dau_ms"]) > 80:
            todo.append(f"Đoạn {e['doan']}: bắt đầu lệch {e['bat_dau_ms']:+d} ms -> {'sớm lên' if e['bat_dau_ms'] > 0 else 'lùi lại'} {abs(e['bat_dau_ms'])} ms.")
        if abs(e["ket_thuc_ms"] - e["bat_dau_ms"]) > 80:
            dl = e["ket_thuc_ms"] - e["bat_dau_ms"]
            todo.append(f"Đoạn {e['doan']}: dài {'hơn' if dl > 0 else 'ngắn hơn'} gốc {abs(dl)} ms -> chỉnh thời lượng.")
        if e["easing_goc"] and e["easing_lai"] and fam(e["easing_goc"]) != fam(e["easing_lai"]):
            todo.append(f"Đoạn {e['doan']}: easing gốc gần {e['easing_goc']}, bản làm lại gần {e['easing_lai']} -> đổi easing (xem cubic-bezier trong phan-tich.md bản gốc).")
        if e["do_dai_goc"] and e["do_dai_lai"] and abs(e["do_dai_goc"] - e["do_dai_lai"]) > 0.03:
            todo.append(f"Đoạn {e['doan']}: quãng đường {e['do_dai_lai']} (gốc {e['do_dai_goc']}, theo tỉ lệ khung) -> chỉnh khoảng di chuyển / phóng.")
    if not look_ok:
        todo.append(f"Hình khác trung bình {mis_a * 100:.1f}% điểm ảnh; khung khác nhất: " + ", ".join(f"#{pairs[k][0] + 1}" for k in worst) + " — mở so-sanh-*.jpg xem vùng đỏ.")
    res = {"lech_chung_ms": lag_ms, "tuong_quan": round(best[0], 3), "khac_trung_binh": round(mis_a, 4), "khung_khac_nhat": [pairs[k][0] + 1 for k in worst],
           "moc": ev, "chuyen_dong_giong": move_ok, "hinh_giong": look_ok, "viec_sua": todo, "anh": pages}
    (O / "so-sanh.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    L = [f"# So sánh: {A.name} ↔ {B.name}", "",
         f"- Lệch thời gian chung: **{lag_ms:+d} ms** (độ giống đường cong chuyển động {best[0]:.2f})",
         f"- Điểm ảnh khác trung bình: **{mis_a * 100:.2f}%** (ngưỡng {nguong})",
         f"- CHUYỂN ĐỘNG GIỐNG (mốc lệch ≤ 80 ms, cùng họ easing): **{'ĐẠT' if move_ok else 'CHƯA'}**",
         f"- HÌNH GIỐNG (≤ 2% điểm ảnh khác): **{'ĐẠT' if look_ok else 'CHƯA'}**", "",
         "| đoạn | lệch đầu ms | lệch cuối ms | easing gốc | easing làm lại |", "|---|---|---|---|---|"]
    L += [f"| {e['doan']} | {e['bat_dau_ms']:+d} | {e['ket_thuc_ms']:+d} | {e['easing_goc'] or '?'} | {e['easing_lai'] or '?'} |" for e in ev]
    L += ["", "## Việc cần sửa (lớn nhất trước)", ""] + ([f"{k}. {x}" for k, x in enumerate(todo, 1)] or ["Không còn gì lệch đáng kể."])
    L += ["", "Ảnh: " + ", ".join(pages)]
    (O / "so-sanh.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    {"tach": cmd_tach, "web": cmd_web, "chup": cmd_chup, "so": cmd_so, "easing": cmd_easing}.get(a[0], lambda _: sys.exit(__doc__))(a[1:])
