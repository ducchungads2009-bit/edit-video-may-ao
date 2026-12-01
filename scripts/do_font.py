"""DÒ FONT + MÀU CHỮ từ video mẫu (bước học phong cách): cắt chữ ở 1 khung, vẽ lại đúng dòng chữ đó bằng mọi font / độ đậm có trong
tool, so hình dáng nét -> xếp hạng font giống nhất; đo luôn màu chữ, viền, bóng, nền khối.

  python scripts/do_font.py "<folder>" --giay 4.4 --cat x,y,w,h --chu "chuyển động đồ hoạ" [--nghieng] [--ten tieu-de]
    --giay  giây trong video mẫu (_mau/) có chữ đó, nét, đứng yên (xem chu_*.jpg / hieu-ung_*.jpg: mốc ghi trên ảnh)
    --cat   khung chữ theo px trên khung 1080×1920 (ảnh chu_*.jpg là 540×960 mỗi ô -> nhân 2); ôm sát 1 dòng chữ
    --chu   ĐÚNG chữ trên màn hình (giữ hoa / thường, dấu) — Claude đọc từ ảnh
    --nghieng  chữ nghiêng (italic)   --ten  tên mẫu (để lưu nhiều mẫu: tiêu đề, phụ đề, nhãn…)
Ra: _mau/_phan-tich/font_<ten>.jpg (chữ gốc + 8 font giống nhất) + font.json (gộp mọi lần dò) + in bảng kết quả.
Dùng kết quả cho style.font / style.heading / captions.font + text.color / stroke / shadow / bg của bộ phong cách.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa
        pass

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from hoc_chuyen_dong import _ff, _node, _chrome, _font, _opt  # noqa: E402

H0 = 64


def _frame(src: Path, t: float) -> Image.Image:
    raw = subprocess.run([_ff("ffmpeg"), "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(src), "-frames:v", "1", "-vf", "scale=1080:1920",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return Image.frombytes("RGB", (1080, 1920), raw[:1080 * 1920 * 3])


def _otsu(g):
    h = np.bincount(g.ravel().astype(np.uint8), minlength=256).astype(float)
    p = h / h.sum()
    w = np.cumsum(p)
    mu = np.cumsum(p * np.arange(256))
    s = (mu[-1] * w - mu) ** 2 / (w * (1 - w) + 1e-9)
    return int(np.argmax(s))


def text_mask(rgb: np.ndarray):
    """tách nét chữ khỏi nền: Otsu trên độ sáng, phía ÍT điểm hơn ở viền khung = nền nằm ngoài -> phía còn lại là chữ"""
    g = rgb.astype(float) @ [0.299, 0.587, 0.114]
    th = _otsu(g)
    hi = g > th
    border = np.concatenate([hi[0], hi[-1], hi[:, 0], hi[:, -1]])
    m = ~hi if border.mean() > 0.5 else hi  # viền đa số sáng -> nền sáng -> chữ tối
    return m, g


def _trim(m):
    ys, xs = np.nonzero(m)
    if len(xs) < 10:
        return None
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def _norm(m, h=H0):
    t = _trim(m)
    if t is None:
        return None
    w = max(4, round(t.shape[1] * h / t.shape[0]))
    return np.asarray(Image.fromarray((t * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)) > 127


def score(ref, cand):
    """giống nhau về dáng: IoU sau khi kéo cùng bề ngang × phạt chênh tỉ lệ ngang/cao + độ đậm nét"""
    if ref is None or cand is None:
        return 0.0
    c2 = np.asarray(Image.fromarray((cand * 255).astype(np.uint8)).resize((ref.shape[1], ref.shape[0]), Image.BILINEAR)) > 127
    # nới 1 điểm ảnh để bớt khắt khe với nét lệch nhỏ
    def dil(x):
        y = x.copy()
        y[1:] |= x[:-1]; y[:-1] |= x[1:]; y[:, 1:] |= x[:, :-1]; y[:, :-1] |= x[:, 1:]
        return y
    inter = (ref & dil(c2)).sum() + (c2 & dil(ref)).sum()
    iou = inter / max(1, ref.sum() + c2.sum())
    ratio = abs(np.log((cand.shape[1] / cand.shape[0]) / (ref.shape[1] / ref.shape[0])))
    ink = abs(ref.mean() - c2.mean()) / max(0.05, ref.mean())
    return float(iou * np.exp(-2.2 * ratio) * np.exp(-0.8 * ink))


def _ring(m, k=3):
    y = m.copy()
    for _ in range(k):
        z = y.copy()
        z[1:] |= y[:-1]; z[:-1] |= y[1:]; z[:, 1:] |= y[:, :-1]; z[:, :-1] |= y[:, 1:]
        y = z
    return y & ~m


def _hex(c):
    return "#%02X%02X%02X" % tuple(int(x) for x in c)


def color_info(rgb, m):
    inner = m.copy()
    inner[1:] &= m[:-1]; inner[:-1] &= m[1:]; inner[:, 1:] &= m[:, :-1]; inner[:, :-1] &= m[:, 1:]
    core = rgb[inner] if inner.sum() > 20 else rgb[m]
    txt = np.median(core, axis=0)
    r1, r2 = _ring(m, 2), _ring(m, 7) & ~_ring(m, 3)
    c1, c2 = np.median(rgb[r1], axis=0) if r1.sum() else txt, np.median(rgb[r2], axis=0) if r2.sum() else txt
    lum = lambda c: float(np.dot(c, [0.299, 0.587, 0.114]))  # noqa: E731
    out = {"mauChu": _hex(txt), "mauNenSauChu": _hex(c2)}
    # vành sát nét khác hẳn cả chữ lẫn nền xa hơn -> có viền
    if abs(lum(c1) - lum(txt)) > 60 and abs(lum(c1) - lum(c2)) > 25:
        out["vien"] = _hex(c1)
    # nền sau chữ đều màu (độ lệch nhỏ) = chữ đặt trên khối nền
    if r2.sum() and float(np.std(rgb[r2].astype(float) @ [0.299, 0.587, 0.114])) < 14:
        out["nenKhoi"] = _hex(c2)
    # chữ có gradient? độ sáng trong nét trên -> dưới chênh nhiều
    ys = np.nonzero(inner if inner.sum() > 20 else m)[0]
    if len(ys) > 40:
        top = np.median(rgb[(inner if inner.sum() > 20 else m) & (np.arange(m.shape[0])[:, None] < np.percentile(ys, 30))], axis=0)
        bot = np.median(rgb[(inner if inner.sum() > 20 else m) & (np.arange(m.shape[0])[:, None] > np.percentile(ys, 70))], axis=0)
        if np.abs(top.astype(float) - bot).max() > 45:
            out["gradient"] = [_hex(top), _hex(bot)]
    return out


def main(a):
    folder = Path(a[0]).resolve()
    t = float(_opt(a, "--giay", 0))
    x, y, w, h = [int(float(v)) for v in _opt(a, "--cat").split(",")]
    chu = _opt(a, "--chu")
    ten = _opt(a, "--ten", f"{t:g}s")
    if not chu:
        sys.exit("Thiếu --chu (đúng chữ trên màn hình)")
    src = next((p for p in sorted((folder / "_mau").iterdir()) if p.suffix.lower() in (".mp4", ".mov", ".m4v", ".webm", ".mkv")), None)
    if not src:
        sys.exit("Không thấy video mẫu trong _mau/")
    out = folder / "_mau" / "_phan-tich"
    out.mkdir(parents=True, exist_ok=True)
    fr = _frame(src, t)
    crop = np.asarray(fr.crop((x, y, x + w, y + h)))
    m, _ = text_mask(crop)
    ref = _norm(m)
    if ref is None:
        sys.exit("Không tách được nét chữ trong vùng --cat (vùng quá rộng / chữ quá nhỏ?)")
    col = color_info(crop, m)
    tmp = Path(tempfile.mkdtemp(prefix="dofont-"))
    cmd = [_node(), str(ROOT / "scripts" / "do_font.mjs"), str(tmp), chu, "--chrome", _chrome()] + (["--italic"] if "--nghieng" in a else [])
    subprocess.run(cmd, check=True, cwd=str(ROOT))
    items = json.loads((tmp / "mau.json").read_text(encoding="utf-8"))
    res = []
    for it in items:
        im = np.asarray(Image.open(tmp / it["file"]).convert("RGB"))
        cm, _ = text_mask(im)
        s = score(ref, _norm(cm))
        res.append({**{k: it[k] for k in ("family", "weight", "kind", "italic")}, "diem": round(s, 3), "_f": tmp / it["file"]})
    res.sort(key=lambda r: -r["diem"])
    # ảnh so: chữ gốc + 8 font đầu
    top = res[:8]
    rows = [Image.fromarray(crop)] + [Image.open(r["_f"]).convert("RGB") for r in top]
    rh = 90
    rows = [im.resize((max(1, round(im.width * rh / im.height)), rh)) for im in rows]
    W = max(im.width for im in rows) + 300
    sh = Image.new("RGB", (W, (rh + 8) * len(rows)), (30, 30, 30))
    dr = ImageDraw.Draw(sh)
    f = _font(20)
    for k, im in enumerate(rows):
        sh.paste(im, (300, k * (rh + 8)))
        lab = "GỐC (video mẫu)" if k == 0 else f"{k}. {top[k - 1]['family']} {top[k - 1]['weight']}{' nghiêng' if top[k - 1]['italic'] else ''} · {top[k - 1]['diem']}"
        dr.text((10, k * (rh + 8) + rh // 2 - 10), lab, fill=(255, 215, 110) if k == 0 else (230, 230, 230), font=f)
    slug = "".join(c if c.isalnum() else "-" for c in ten.lower()).strip("-") or "chu"
    sh.save(out / f"font_{slug}.jpg", quality=88)
    rec = {"ten": ten, "giay": t, "cat": [x, y, w, h], "chu": chu, "coChu_px": h, **col,
           "ketQua": [{k: v for k, v in r.items() if not k.startswith("_")} for r in res[:8]]}
    fj = out / "font.json"
    allr = json.loads(fj.read_text(encoding="utf-8")) if fj.exists() else []
    allr = [r for r in allr if r.get("ten") != ten] + [rec]
    fj.write_text(json.dumps(allr, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Chữ “{chu}” @ {t:g}s — cao ~{h}px trên khung 1080×1920")
    print("Màu: chữ " + col["mauChu"] + (f" · viền {col['vien']}" if col.get("vien") else "") + (f" · nền khối {col['nenKhoi']}" if col.get("nenKhoi") else "")
          + (f" · gradient {col['gradient'][0]}→{col['gradient'][1]}" if col.get("gradient") else ""))
    for k, r in enumerate(res[:8], 1):
        print(f"  {k}. {r['family']} {r['weight']}{' nghiêng' if r['italic'] else ''} — điểm {r['diem']}")
    print(f"XEM ảnh so: {out / f'font_{slug}.jpg'} (điểm gần nhau thì tin MẮT hơn máy)")
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1:])
