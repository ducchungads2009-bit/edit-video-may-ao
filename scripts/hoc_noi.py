"""HỌC CHUYỂN CẢNH TỪ VIDEO MẪU — viết lại một chuyển cảnh thấy trong video mẫu thành file mô tả (scripts/noi.py), so từng khung
với bản gốc tới khi khớp. Cùng vòng "học chuyển động" (huong-dan/hoc-chuyen-dong.md) nhưng bản làm lại dựng thẳng bằng Python từ
file mô tả (không cần Chrome) nên mỗi vòng chỉ vài giây.

  hoc_noi.py tach "<video mẫu>" <giây giữa chuyển cảnh> "<thư mục>" [--dai 0.5] [--le 0.25] [--rong 540]
        -> <thư mục>/goc/ (khung + phân tích của hoc_chuyen_dong.py) + A.png (khung trước khi chuyển) + B.png (khung sau khi chuyển)
           + dai.jpg (dải khung QUA chuyển cảnh, có ghi p = 0…1 — xem để viết mốc) + noi-hoc.json (cửa sổ chuyển đo được)
           <giây> lấy ở _mau/_phan-tich/chuyen-dong.json ("chuyenCanh": t, a, b) hoặc chuyen-canh_XX.jpg của học phong cách.
  hoc_noi.py thu "<tên | file.json>" "<thư mục>" [--du-an "<folder>"] [--dur 0.6]
        -> dựng chuyển cảnh theo file mô tả từ A.png -> B.png, đúng số khung / fps / vị trí của bản gốc -> <thư mục>/lai-N/,
           rồi so với gốc -> <thư mục>/so-N/so-sanh.md + so-sanh-*.jpg + p-N.jpg (gốc trên, làm lại dưới, cùng các mốc p)
  hoc_noi.py ve "<tên | file.json>" "<A ảnh>" "<B ảnh>" "<ra.mp4>" [--dur 0.6] [--le 0.3]   dựng thử 1 chuyển cảnh từ 2 ảnh bất kỳ

Ghi chú: A / B là ảnh tĩnh nên phần cảnh tự chuyển động trong video gốc (máy quay đang lia…) sẽ còn khác — so chủ yếu theo NHỊP và
DẠNG chuyển (mặt nạ, dải, hướng trượt, chớp), đừng cố sửa theo chuyển động riêng của clip.
"""
import json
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
import cv2  # noqa: E402
import numpy as np  # noqa: E402
import noi  # noqa: E402
from hoc_chuyen_dong import _ff, _font, analyze, _opt  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

FPS = 30


# ---------------------------------------------------------------- dựng 1 khung theo file mô tả (y công thức Media.tsx / ve_nhanh.py)
def _lop_img(img, L, sx, sy):
    """ảnh + alpha sau biến đổi của 1 lớp (dời / xoay / phóng quanh tâm, nhoè 2 chiều, độ hiện)"""
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((L["cx"] * sx, L["cy"] * sy), -L["rot"], L["sc"])
    M[0, 2] += L["tx"] * sx
    M[1, 2] += L["ty"] * sy
    im = cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    al = cv2.warpAffine(np.full((h, w), 255, np.uint8), M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    bx, by = L["bx"] * sx, L["by"] * sy
    if bx > 0.3 or by > 0.3:
        im = cv2.GaussianBlur(im, (0, 0), sigmaX=max(bx, 0.01), sigmaY=max(by, 0.01))
        al = cv2.GaussianBlur(al, (0, 0), sigmaX=max(bx, 0.01), sigmaY=max(by, 0.01))
    a = al.astype(np.float32) / 255 * L["op"]
    return im.astype(np.float32), a


def _mat_mask(m, w, h, sx, sy):
    k = np.zeros((h, w), np.uint8)
    if m["k"] == "c":
        cv2.circle(k, (round(m["x"] * sx), round(m["y"] * sy)), max(0, round(m["r"] * sx)), 255, -1, cv2.LINE_AA)
    else:
        pts = np.array([[float(v) for v in p.split(",")] for p in m["pts"].split()], np.float32)
        pts[:, 0] *= sx
        pts[:, 1] *= sy
        cv2.fillPoly(k, [np.round(pts * 16).astype(np.int32)], 255, cv2.LINE_AA, shift=4)
    return k.astype(np.float32) / 255


def _mau(c):
    c = (c or "#FFFFFF").lstrip("#")
    if len(c) == 3:
        c = "".join(x * 2 for x in c)
    try:
        r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    except Exception:  # noqa
        r, g, b = 255, 255, 255
    return np.array([b, g, r], np.float32)  # cv2 = BGR


def ve_khung(spec, A, B, p):
    """A = cảnh cũ, B = cảnh mới (BGR uint8 cùng cỡ) -> khung tại p ∈ [0, 1] của cửa sổ chuyển"""
    h, w = A.shape[:2]
    sx, sy = w / noi.W, h / noi.H
    p = max(0.0, min(1.0, p))
    tren = spec.get("tren") or "vao"
    duoi = "ra" if tren == "vao" else "vao"
    img = {"ra": A, "vao": B}
    out = np.zeros((h, w, 3), np.float32)
    im, a = _lop_img(img[duoi], noi.lop(spec, p, duoi), sx, sy)
    out = im * a[..., None] + out * (1 - a[..., None])
    strips = noi.manh(spec, p)
    if strips:
        col = np.zeros((h, w, 3), np.float32)
        al = np.zeros((h, w), np.float32)
        for pi, x, y, ww, hh in strips:
            im, a = _lop_img(img[tren], noi.lop(spec, pi, tren), sx, sy)
            r = np.zeros((h, w), np.float32)
            x0, y0 = max(0, int(round(x * sx))), max(0, int(round(y * sy)))
            x1, y1 = min(w, int(round((x + ww) * sx))), min(h, int(round((y + hh) * sy)))
            r[y0:y1, x0:x1] = 1
            a = a * r
            col += im * a[..., None]
            al += a
    else:
        im, al = _lop_img(img[tren], noi.lop(spec, p, tren), sx, sy)
        col = im * al[..., None]
    mk = noi.mat(spec, p)
    if mk:
        mm = _mat_mask(mk, w, h, sx, sy)
        col, al = col * mm[..., None], al * mm
    out = col + out * (1 - np.clip(al, 0, 1)[..., None])
    ch = noi.chop(spec, p)
    if ch and ch[1] > 0.001:
        out = out * (1 - ch[1]) + _mau(ch[0]) * ch[1]
    return np.clip(out, 0, 255).astype(np.uint8)


def _nap_spec(x, folder=None):
    f = Path(x)
    if f.suffix.lower() == ".json" and f.exists():
        return json.loads(f.read_text(encoding="utf-8")), f.stem
    s = noi.nap(x, folder)
    if not s:
        sys.exit(f"Không thấy file mô tả '{x}' (noi/, _mau/noi/, bộ phong cách, noi-mau/)")
    return s, x


def _anh(p, like=None):
    im = cv2.imread(str(p), cv2.IMREAD_COLOR)
    if im is None:
        sys.exit(f"Không đọc được ảnh: {p}")
    if like is not None and im.shape[:2] != like.shape[:2]:  # phủ kín (cover) như broll
        h, w = like.shape[:2]
        s = max(w / im.shape[1], h / im.shape[0])
        im = cv2.resize(im, (round(im.shape[1] * s), round(im.shape[0] * s)), interpolation=cv2.INTER_AREA)
        y0, x0 = (im.shape[0] - h) // 2, (im.shape[1] - w) // 2
        im = im[y0:y0 + h, x0:x0 + w]
    return im


def _p_of(i, t0, d):
    return (i / FPS - t0) / d


# ---------------------------------------------------------------- lệnh
def cmd_tach(a):
    src, t, d = Path(a[0]), float(a[1]), Path(a[2])
    if not src.exists():
        sys.exit(f"Không thấy video: {src}")
    dai = float(_opt(a, "--dai", 0.5))
    le = float(_opt(a, "--le", 0.25))
    rong = _opt(a, "--rong", "540")
    tu = max(0.0, t - dai / 2 - le)
    den = t + dai / 2 + le
    subprocess.run([sys.executable, str(ROOT / "scripts" / "hoc_chuyen_dong.py"), "tach", str(src), str(d / "goc"),
                    "--tu", f"{tu:.3f}", "--den", f"{den:.3f}", "--fps", str(FPS), "--rong", rong], check=True)
    r = json.loads((d / "goc" / "phan-tich.json").read_text(encoding="utf-8"))
    fr = sorted((d / "goc" / "khung").glob("*.png"))
    act = np.array(r["hoat_dong"])
    n = len(act)
    # cửa sổ chuyển = đoạn hoạt động mạnh quanh giữa (cho phép hở 1 khung); không rõ thì lấy theo --dai
    c = int(round((t - tu) * FPS))
    thr = max(1.0, float(np.median(act[1:])) * 2.5, float(act.max()) * 0.15) if n > 2 else 1.0
    lo = hi = min(max(c, 0), n - 1)
    if act[lo] <= thr:
        near = [i for i in range(max(0, c - 6), min(n, c + 7)) if act[i] > thr]
        lo = hi = min(near, key=lambda i: abs(i - c)) if near else lo
    while lo - 1 > 0 and (act[lo - 1] > thr or (lo - 2 > 0 and act[lo - 2] > thr)):
        lo -= 1
    while hi + 1 < n and (act[hi + 1] > thr or (hi + 2 < n and act[hi + 2] > thr)):
        hi += 1
    if hi - lo < 2:
        lo, hi = max(1, c - round(dai * FPS / 2)), min(n - 1, c + round(dai * FPS / 2))
    ia, ib = max(0, lo - 1), min(n - 1, hi)  # A = khung ngay trước khi bắt đầu đổi, B = khung đổi xong
    A, B = cv2.imread(str(fr[ia])), cv2.imread(str(fr[ib]))
    cv2.imwrite(str(d / "A.png"), A)
    cv2.imwrite(str(d / "B.png"), B)
    t0, dd = lo / FPS, max(1, hi - lo + 1) / FPS
    meta = {"nguon": str(src), "tu": round(tu, 3), "den": round(den, 3), "fps": FPS, "so_khung": n,
            "a": round(t0, 4), "dai": round(dd, 4), "giay_goc": round(tu + t0, 3), "A": ia + 1, "B": ib + 1}
    (d / "noi-hoc.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    _dai(fr, t0, dd, d / "dai.jpg", "gốc")
    print(f"Cửa sổ chuyển cảnh đo được: {meta['giay_goc']:.2f}s trong video mẫu, dài {round(dd * 1000)} ms "
          f"({hi - lo + 1} khung). A = khung #{ia + 1}, B = khung #{ib + 1}.")
    print(f"XEM: {d / 'dai.jpg'} (các mốc p), {d / 'goc' / 'bang-khung.jpg'}. Viết file mô tả rồi: hoc_noi.py thu <tên> \"{d}\"")


def _dai(paths_or_imgs, t0, dd, out, nhan, ps=(-0.15, 0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.0, 1.15)):
    cells = []
    for p in ps:
        i = int(round((t0 + p * dd) * FPS))
        src = paths_or_imgs
        i = max(0, min(len(src) - 1, i))
        im = src[i]
        im = Image.open(im).convert("RGB") if isinstance(im, (str, Path)) else Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
        cells.append((p, i, im))
    cw = 150
    ch = round(cells[0][2].height * cw / cells[0][2].width)
    sh = Image.new("RGB", (cw * len(cells), ch + 22), (20, 20, 20))
    dr = ImageDraw.Draw(sh)
    f = _font(13)
    for k, (p, i, im) in enumerate(cells):
        sh.paste(im.resize((cw, ch)), (k * cw, 22))
        dr.text((k * cw + 4, 4), f"{nhan} p={p:.2f} #{i + 1}", fill=(255, 215, 110), font=f)
    if out:
        sh.save(out, quality=86)
    return sh


def cmd_thu(a):
    x, d = a[0], Path(a[1])
    meta = json.loads((d / "noi-hoc.json").read_text(encoding="utf-8"))
    spec, ten = _nap_spec(x, _opt(a, "--du-an"))
    dur = float(_opt(a, "--dur", 0) or spec.get("dur") or meta["dai"])
    A = cv2.imread(str(d / "A.png"))
    B = cv2.imread(str(d / "B.png"))
    n = int(meta["so_khung"])
    t0 = meta["a"] + meta["dai"] / 2 - dur / 2  # đặt giữa cửa sổ đo được (lệch chung -> so-sanh.md báo, dời bằng --dur / mốc)
    k = 1
    while (d / f"lai-{k}").exists():
        k += 1
    L = d / f"lai-{k}"
    (L / "khung").mkdir(parents=True)
    imgs = []
    for i in range(n):
        p = _p_of(i, t0, dur)
        im = A if p < 0 else B if p > 1 else ve_khung(spec, A, B, p)
        imgs.append(im)
        cv2.imwrite(str(L / "khung" / f"{i + 1:04d}.png"), im)
    analyze(L, FPS, {"noi": ten, "dur": dur})
    so = d / f"so-{k}"
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "hoc_chuyen_dong.py"), "so", str(d / "goc"), str(L), str(so), "--nguong", "0.15"],
                       capture_output=True, text=True, errors="replace")
    # p-N.jpg: gốc trên, làm lại dưới, cùng mốc p (theo cửa sổ gốc)
    fr = sorted((d / "goc" / "khung").glob("*.png"))
    g = _dai(fr, meta["a"], meta["dai"], None, "gốc")
    l2 = _dai(imgs, meta["a"], meta["dai"], None, ten[:10])
    both = Image.new("RGB", (g.width, g.height + l2.height + 4), (60, 60, 60))
    both.paste(g, (0, 0))
    both.paste(l2, (0, g.height + 4))
    both.save(d / f"p-{k}.jpg", quality=86)
    print((r.stdout or "")[-2500:] or (r.stderr or "")[-1500:])
    print(f"\nXEM: {d / f'p-{k}.jpg'} (gốc trên / làm lại dưới) và {so / 'so-sanh.md'}. Sửa file mô tả rồi chạy lại `thu` (vòng {k + 1}).")


def cmd_ve(a):
    x, pa, pb, out = a[0], a[1], a[2], Path(a[3])
    spec, ten = _nap_spec(x, _opt(a, "--du-an"))
    dur = float(_opt(a, "--dur", 0) or spec.get("dur") or 0.5)
    le = float(_opt(a, "--le", 0.3))
    A = _anh(pa)
    if A.shape[1] > 720:
        A = cv2.resize(A, (720, round(A.shape[0] * 720 / A.shape[1])), interpolation=cv2.INTER_AREA)
    A = A[: A.shape[0] // 2 * 2, : A.shape[1] // 2 * 2]
    B = _anh(pb, A)
    n = int(round((dur + 2 * le) * FPS))
    h, w = A.shape[:2]
    pr = subprocess.Popen([_ff("ffmpeg"), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", str(out)], stdin=subprocess.PIPE)
    for i in range(n):
        p = _p_of(i, le, dur)
        pr.stdin.write((A if p < 0 else B if p > 1 else ve_khung(spec, A, B, p)).tobytes())
    pr.stdin.close()
    pr.wait()
    print(f"XONG: {out} ({ten}, {dur:.2f}s chuyển + {le:.2f}s mỗi đầu)")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    {"tach": cmd_tach, "thu": cmd_thu, "ve": cmd_ve}.get(a[0], lambda _: sys.exit(__doc__))(a[1:])
