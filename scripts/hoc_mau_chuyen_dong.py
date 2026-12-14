"""HỌC PHONG CÁCH — PHẦN CHUYỂN ĐỘNG (nối công cụ học chuyển động vào học phong cách từ video mẫu).

style.py tìm ra LÚC NÀO / Ở ĐÂU chữ, đồ họa, zoom, chuyển cảnh xuất hiện. File này đo tiếp CHÚNG CHUYỂN ĐỘNG THẾ NÀO, từng cái:
  - chữ / đồ họa: hiện trong bao lâu (ms), kiểu hiện (trượt lên/xuống/trái/phải, phóng to, mờ dần, quét, gõ từng chữ, bật từng từ),
    easing (gần nhất + cubic-bezier + GSAP), có nảy (vượt đích) không, so le mấy nhịp; lúc biến mất cũng vậy
  - zoom trong cảnh: đường cong phóng to theo thời gian -> thời lượng, easing, mức phóng
  - chuyển cảnh không phải cắt thẳng: kéo dài bao lâu
rồi TỔNG HỢP thành gợi ý cho bộ phong cách: style.text.anim / out / inDur, style.motion.ease, style.effects.zoomStyle, thời lượng
chuyển cảnh — và chọn ra vài HIỆU ỨNG ĐẶC TRƯNG (khó, lạ, khối có sẵn không làm được) để dựng lại bằng cảnh AI theo vòng
"học chuyển động" (huong-dan/hoc-chuyen-dong.md) rồi lưu kèm bộ.

  python scripts/hoc_mau_chuyen_dong.py "<folder>"      (style.py tự gọi sau khi phân tích; chạy lại riêng được)
Ra: _mau/_phan-tich/chuyen-dong.json + chuyen-dong.md + chuyen-dong_XX.jpg (dải khung lúc hiện, có số ms); ghi "chuyenDong" +
"goiY.chuyenDong" vào phan-tich.json.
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
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from hoc_chuyen_dong import fit_easing, _ff, _font, GSAP  # noqa: E402

W, H = 1080, 1920
FPS = 30


def _gray(src: Path, t0: float, dur: float, crop=None, w=200):
    """khung xám 30 hình/giây (cắt vùng crop=[x,y,w,h] theo px khung 1080×1920 của video)"""
    vf = []
    if crop:
        x, y, cw, ch = crop
        vf.append(f"scale={W}:{H},crop={cw}:{ch}:{x}:{y}")
    vf.append(f"fps={FPS},scale={w}:-2")
    cmd = [_ff("ffmpeg"), "-loglevel", "error", "-ss", f"{max(0, t0):.3f}", "-t", f"{dur:.3f}", "-i", str(src), "-an", "-vf", ",".join(vf),
           "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    if not raw:
        return None
    hh = round((crop[3] if crop else H) * w / (crop[2] if crop else W) / 2) * 2
    n = len(raw) // (w * hh)
    if n < 4:
        return None
    return np.frombuffer(raw[: n * w * hh], np.uint8).reshape(n, hh, w).astype(np.float32)


def _rgb(src: Path, t0: float, dur: float, crop, w=160):
    x, y, cw, ch = crop
    hh = round(ch * w / cw / 2) * 2
    cmd = [_ff("ffmpeg"), "-loglevel", "error", "-ss", f"{max(0, t0):.3f}", "-t", f"{dur:.3f}", "-i", str(src), "-an",
           "-vf", f"scale={W}:{H},crop={cw}:{ch}:{x}:{y},fps={FPS},scale={w}:{hh}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    n = len(raw) // (w * hh * 3)
    return np.frombuffer(raw[: n * w * hh * 3], np.uint8).reshape(n, hh, w, 3) if n else None


def _span(act, center, thr):
    """đoạn liên tục quanh `center` có act > thr (cho phép hở 1 khung)"""
    n = len(act)
    c = int(np.clip(center, 0, n - 1))
    # tìm khung đang chuyển động gần center nhất
    idx = [i for i in range(max(0, c - 8), min(n, c + 9)) if act[i] > thr]
    if not idx:
        return None
    c = min(idx, key=lambda i: abs(i - c))
    a = b = c
    while a - 1 >= 1 and (act[a - 1] > thr or (a - 2 >= 1 and act[a - 2] > thr)):
        a -= 1
    while b + 1 < n and (act[b + 1] > thr or (b + 2 < n and act[b + 2] > thr)):
        b += 1
    return a, b


def _box(m):
    ys, xs = np.nonzero(m)
    if len(xs) < 6:
        return None
    return xs.min(), ys.min(), xs.max() - xs.min() + 1, ys.max() - ys.min() + 1


# ---------------------------------------------------------------- chữ / đồ họa hiện ra
def entry(src: Path, g: dict, dur_video: float) -> dict:
    t = float(g["t"])
    x, y, bw, bh = g["khung"]
    px, py = int(bw * 0.35) + 30, int(bh * 0.6) + 30  # nới vùng: chữ trượt vào từ ngoài khung cuối
    crop = [max(0, x - px), max(0, y - py), 0, 0]
    crop[2] = min(W - crop[0], bw + 2 * px) // 2 * 2
    crop[3] = min(H - crop[1], bh + 2 * py) // 2 * 2
    t0 = max(0.0, t - 0.6)
    fr = _gray(src, t0, 1.8, crop)
    if fr is None or len(fr) < 12:
        return None
    n = len(fr)
    act = np.array([0.0] + [float(np.mean(np.abs(fr[i] - fr[i - 1]))) for i in range(1, n)])
    base = float(np.median(act))
    thr = max(0.6, base * 2.2, act.max() * 0.12)
    sp = _span(act, (t - t0) * FPS, thr)
    if not sp:
        return None
    a, b = sp
    a0 = max(0, a - 1)
    fin = fr[min(n - 1, b + 2)]
    start = fr[a0]
    tot = float(np.mean(np.abs(start - fin))) + 1e-6
    pres = [1 - float(np.mean(np.abs(fr[i] - fin))) / tot for i in range(a0, min(n, b + 3))]
    # hình học: vùng khác với khung trước khi hiện -> hộp từng khung so với hộp cuối
    boxes = []
    for i in range(a0, min(n, b + 3)):
        bx = _box(np.abs(fr[i] - start) > 22)
        boxes.append(bx)
    fb = boxes[-1] or _box(np.abs(fin - start) > 22)
    res = {"t": round(t, 2), "khung": g["khung"], "tu": round(t0 + a / FPS, 3), "vao_ms": round((b - a + 1) / FPS * 1000)}
    if not fb:
        res["kieu"] = "fade"
        res["easing"] = fit_easing(np.arange(len(pres)) / FPS, pres)
        return res
    fcx, fcy, fw, fh = fb[0] + fb[2] / 2, fb[1] + fb[3] / 2, fb[2], fb[3]
    early = [bb for bb in boxes[1: max(2, len(boxes) // 3) + 1] if bb]
    kind, curve = "fade", pres
    if early:
        e0 = early[0]
        dx = (e0[0] + e0[2] / 2 - fcx) / max(fw, 1)
        dy = (e0[1] + e0[3] / 2 - fcy) / max(fh, 1)
        sw = e0[2] / max(fw, 1)
        sh = e0[3] / max(fh, 1)
        left_fixed = abs(e0[0] - fb[0]) < 0.08 * fw and sw < 0.6 and sh > 0.6
        if left_fixed:  # mép trái đứng yên, bề ngang lớn dần: quét / gõ chữ
            peaks = sum(1 for i in range(a + 1, b) if act[i] > act[i - 1] and act[i] >= act[i + 1] and act[i] > thr * 1.3)
            kind = "type" if peaks >= 4 else "wipe"
            curve = [(bb[2] / fw if bb else 0) for bb in boxes]
        elif abs(dy) > 0.12 and abs(dy) >= abs(dx):
            kind = "up" if dy > 0 else "down"
            curve = [(-(bb[1] + bb[3] / 2 - fcy) / fh if bb else None) for bb in boxes]
        elif abs(dx) > 0.12:
            kind = "left" if dx > 0 else "right"  # đi từ phải sang trái = "left"
            curve = [(-(bb[0] + bb[2] / 2 - fcx) / fw if bb else None) for bb in boxes]
        elif sw < 0.75 and sh < 0.75:
            kind = "pop"
            curve = [((bb[2] / fw) if bb else None) for bb in boxes]
        res["lech"] = {"dx": round(dx, 2), "dy": round(dy, 2), "co_dau": round(min(sw, sh), 2)}
    # so le: nhiều đỉnh tách bạch trong đoạn hiện = bật từng từ / từng dòng
    peaks = [i for i in range(a + 1, b) if act[i] > act[i - 1] and act[i] >= act[i + 1] and act[i] > thr * 1.4]
    if kind not in ("type",) and len(peaks) >= 3:
        res["so_le"] = len(peaks)
        if kind in ("fade", "pop"):
            kind = "words"
    res["kieu"] = kind
    ts = [i / FPS for i, v in enumerate(curve) if v is not None]
    vs = [v for v in curve if v is not None]
    if len(vs) >= 4:
        e = fit_easing(ts, vs)
        if e:
            res["easing"] = e
    # còn lại bao lâu + lúc biến mất
    stay = g.get("tonTai_s")
    if isinstance(stay, (int, float)) and stay < 6:
        t1 = t + stay
        fo = _gray(src, max(0, t1 - 0.5), 1.2, crop)
        if fo is not None and len(fo) > 8:
            ao = np.array([0.0] + [float(np.mean(np.abs(fo[i] - fo[i - 1]))) for i in range(1, len(fo))])
            so = _span(ao, 0.5 * FPS, max(0.6, float(np.median(ao)) * 2.2, ao.max() * 0.12))
            if so:
                res["ra_ms"] = round((so[1] - so[0] + 1) / FPS * 1000)
                res["ra_kieu"] = "cắt" if res["ra_ms"] <= 70 else "chuyển"
    res["_crop"], res["_a"] = crop, t0 + a / FPS
    return res


# ---------------------------------------------------------------- xoay / nghiêng 3D của 1 đồ họa
def tilt3d(src: Path, it: dict) -> dict:
    """so hình đồ họa lúc vừa hiện xong với 0,4 / 0,8 / 1,2 giây sau (ORB + homography): xoay phẳng, nghiêng phối cảnh (3D), phóng"""
    try:
        import cv2
    except Exception:  # noqa
        return None
    t1 = it["_a"] + it["vao_ms"] / 1000 + 0.05
    fr = _gray(src, t1, 1.3, it["_crop"], w=320)
    if fr is None or len(fr) < 30:
        return None
    orb = cv2.ORB_create(600)
    a = fr[0].astype(np.uint8)
    ka, da = orb.detectAndCompute(a, None)
    if da is None or len(ka) < 12:
        return None
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    hh, ww = a.shape
    out = []
    for k in (12, 24, 36):
        if k >= len(fr):
            break
        b = fr[k].astype(np.uint8)
        kb, db = orb.detectAndCompute(b, None)
        if db is None or len(kb) < 12:
            continue
        m = sorted(bf.match(da, db), key=lambda x: x.distance)[:200]
        if len(m) < 12:
            continue
        pa = np.float32([ka[x.queryIdx].pt for x in m])
        pb = np.float32([kb[x.trainIdx].pt for x in m])
        Hm, inl = cv2.findHomography(pa, pb, cv2.RANSAC, 3.0)
        if Hm is None or inl.sum() < 10:
            continue
        Hm = Hm / Hm[2, 2]
        rot = float(np.degrees(np.arctan2(Hm[1, 0], Hm[0, 0])))
        sc = float(np.sqrt(abs(np.linalg.det(Hm[:2, :2]))))
        persp = float((abs(Hm[2, 0]) + abs(Hm[2, 1])) * max(ww, hh))
        out.append({"sau_s": round(k / FPS, 2), "xoay_do": round(rot, 1), "phong": round(sc, 3), "phoiCanh": round(persp, 3)})
    if not out:
        return None
    mx = max(out, key=lambda o: o["phoiCanh"])
    kind = "3D (nghiêng phối cảnh / lật)" if mx["phoiCanh"] > 0.06 else "xoay phẳng" if max(abs(o["xoay_do"]) for o in out) > 5 else \
        "phóng chậm" if abs(out[-1]["phong"] - 1) > 0.04 else "đứng yên"
    return {"kieu": kind, "do": out}


# ---------------------------------------------------------------- zoom trong cảnh
def zoom_curve(src: Path, z: dict) -> dict:
    t = float(z["t"])
    fr = _gray(src, max(0, t - 0.3), 2.0, None, w=120)
    if fr is None:
        return None
    try:
        from style import _scale_err
    except Exception:  # noqa
        return None
    ref = fr[0]
    ks = np.round(np.arange(1.0, 1.42, 0.01), 2)
    sc = []
    for f in fr:
        errs = [_scale_err(ref, f, k) for k in ks]
        sc.append(float(ks[int(np.argmin(errs))]))
    sc = np.array(sc)
    if sc.max() - sc.min() < 0.03:
        return None
    i_end = int(np.argmax(sc >= sc.min() + 0.95 * (sc.max() - sc.min())))
    i0 = int(np.argmax(sc > sc.min() + 0.05 * (sc.max() - sc.min())))
    i0 = max(0, i0 - 1)
    seg = sc[i0:i_end + 1]
    out = {"t": round(t, 2), "kieu": z.get("kieu"), "phong": round(float(sc.max()), 2), "dai_ms": round(len(seg) / FPS * 1000)}
    if len(seg) >= 4:
        e = fit_easing(np.arange(len(seg)) / FPS, seg)
        if e:
            out["easing"] = e
    return out


# ---------------------------------------------------------------- chuyển cảnh
def trans_len(src: Path, tr: dict) -> dict:
    t = float(tr["t"])
    fr = _gray(src, max(0, t - 0.5), 1.0, None, w=90)
    if fr is None:
        return None
    act = np.array([0.0] + [float(np.mean(np.abs(fr[i] - fr[i - 1]))) for i in range(1, len(fr))])
    sp = _span(act, 0.5 * FPS, max(1.0, float(np.median(act)) * 2.5, act.max() * 0.15))
    if not sp:
        return None
    a = max(0, t - 0.5) + sp[0] / FPS
    return {"t": round(t, 2), "kieu": tr.get("kieu"), "dai_ms": round((sp[1] - sp[0] + 1) / FPS * 1000),
            "giua": round(a + (sp[1] - sp[0] + 1) / FPS / 2, 3), "anh": tr.get("anh")}


# ---------------------------------------------------------------- dải khung minh hoạ
def strip(src: Path, it: dict, out: Path, k: int):
    fr = _rgb(src, it["_a"] - 2 / FPS, max(0.3, it["vao_ms"] / 1000 + 0.25), it["_crop"])
    if fr is None or not len(fr):
        return None
    pick = np.linspace(0, len(fr) - 1, min(8, len(fr))).round().astype(int)
    cw, ch = fr.shape[2], fr.shape[1]
    im = Image.new("RGB", (cw * len(pick), ch + 22), (20, 20, 20))
    dr = ImageDraw.Draw(im)
    f = _font(13)
    for j, i in enumerate(pick):
        im.paste(Image.fromarray(fr[i]), (j * cw, 22))
        dr.text((j * cw + 4, 4), f"{(i - 2) / FPS * 1000:+.0f}ms", fill=(255, 215, 110), font=f)
    p = out / f"chuyen-dong_{k:02d}.jpg"
    im.save(p, quality=85)
    return p.name


# ---------------------------------------------------------------- tổng hợp -> gợi ý bộ phong cách
def summarize(items, zs, trs) -> dict:
    g = {}
    if items:
        kinds = {}
        for it in items:
            kinds[it["kieu"]] = kinds.get(it["kieu"], 0) + 1
        main = max(kinds, key=kinds.get)
        vao = sorted(it["vao_ms"] for it in items)
        med = vao[len(vao) // 2]
        eas = [it["easing"] for it in items if it.get("easing")]
        bouncy = sum(1 for e in eas if e.get("overshoot", 0) > 0.04) / max(1, len(eas))
        osc = sum(1 for e in eas if (e.get("spring") or {}).get("so_lan_dao", 0) >= 3) / max(1, len(eas))
        fam = {}
        for e in eas:
            fam[e["best"]] = fam.get(e["best"], 0) + 1
        best = max(fam, key=fam.get) if fam else None
        ease = "elastic" if osc > 0.3 else "bouncy" if bouncy > 0.3 else "snappy" if med <= 260 and best in ("easeOutExpo", "easeOutQuint", "easeOutQuart") else "smooth"
        anim = {"up": "up", "down": "down", "left": "left", "right": "right", "pop": "bounce" if bouncy > 0.3 else "pop", "fade": "fade",
                "wipe": "wipe", "type": "type", "words": "words"}[main]
        ra = [it for it in items if it.get("ra_ms") is not None]
        out_k = "none" if ra and sum(1 for it in ra if it["ra_kieu"] == "cắt") > len(ra) / 2 else "fade"
        g["chu"] = {"kieuHien": kinds, "kieuChinh": main, "vao_ms_trungVi": med, "vao_ms_khoang": [vao[0], vao[-1]], "easing": best,
                    "gsap": GSAP.get(best) if best else None, "tiLeNay": round(bouncy, 2),
                    "bezierMau": next((e["bezier"] for e in eas if e["best"] == best), None)}
        g["style"] = {"text": {"anim": anim, "out": out_k}, "motion": {"ease": ease}, "inDur": round(med / 1000, 2)}
        n3 = sum(1 for it in items if "3D" in ((it.get("sauKhiHien") or {}).get("kieu") or ""))
        if n3:
            g["chu"]["co3D"] = f"{n3}/{len(items)} đồ họa nghiêng / lật 3D sau khi hiện — xem khối text3d / text3dPro / card3d / screen3d / photo3d"
        if any(it.get("so_le") for it in items):
            g["chu"]["soLe"] = "có (bật từng từ / từng dòng)"
    if zs:
        d = sorted(z["dai_ms"] for z in zs)
        ez = [z["easing"]["best"] for z in zs if z.get("easing")]
        zb = max(set(ez), key=ez.count) if ez else None
        g["zoom"] = {"so": len(zs), "dai_ms_trungVi": d[len(d) // 2], "phongTrungBinh": round(float(np.mean([z["phong"] for z in zs])), 2), "easing": zb}
        g.setdefault("style", {})["effects"] = {"zoomStyle": "punch" if d[len(d) // 2] <= 200 else "smooth" if zb in ("easeInOutCubic", "easeInOutSine", "easeInOutQuad") else "in"}
    if trs:
        d = sorted(x["dai_ms"] for x in trs)
        g["chuyenCanh"] = {"so": len(trs), "dai_ms_trungVi": d[len(d) // 2]}
    return g


def dac_trung(items) -> list:
    """hiệu ứng đáng dựng lại bằng cảnh AI: kiểu hiếm (gõ chữ, quét, so le nhiều), nảy nhiều, hoặc hiện lâu bất thường"""
    sc = []
    for it in items:
        s = 0
        s += 2 if it["kieu"] in ("type", "wipe", "words") else 0
        s += 2 if (it.get("easing") or {}).get("spring") else 0
        s += 1 if it.get("so_le", 0) >= 4 else 0
        s += 1 if it["vao_ms"] >= 600 else 0
        s += 2 if "3D" in ((it.get("sauKhiHien") or {}).get("kieu") or "") else 0
        if s:
            sc.append((s, it))
    sc.sort(key=lambda x: -x[0])
    return [it for _, it in sc[:3]]


def main(folder: Path):
    pdir = folder / "_mau" / "_phan-tich"
    pf = pdir / "phan-tich.json"
    if not pf.exists():
        sys.exit("Chưa có _mau/_phan-tich/phan-tich.json — chạy style trước (nho_may.py style).")
    st = json.loads(pf.read_text(encoding="utf-8"))
    mau = folder / "_mau"
    src = next((p for p in sorted(mau.iterdir()) if p.suffix.lower() in (".mp4", ".mov", ".m4v", ".webm", ".mkv")), None)
    if not src:
        sys.exit("Không thấy video mẫu trong _mau/")
    print("Học chuyển động từ video mẫu: chữ / đồ họa, zoom, chuyển cảnh...")
    # bỏ vùng quá rộng (cả nửa khung đổi = cảnh / người chuyển động, không phải 1 chữ / đồ họa)
    gs = [g for g in (st.get("doHoa") or []) if g.get("khung") and g["khung"][2] * g["khung"][3] < 0.45 * W * H][:16]
    items = []
    for g in gs:
        try:
            r = entry(src, g, st.get("durationSec", 60))
            if r:
                items.append(r)
        except Exception as e:  # noqa
            print("  [!] bỏ 1 đồ họa:", e)
    zs = [z for z in (zoom_curve(src, z) for z in (st.get("zoom") or [])[:8]) if z]
    trs = [x for x in (trans_len(src, tr) for tr in (st.get("chuyenCanh") or []) if tr.get("kieu") not in (None, "cut"))][:12] if st.get("chuyenCanh") else []
    trs = [x for x in trs if x]
    for k, it in enumerate(items[:12], 1):
        try:
            it["anh"] = strip(src, it, pdir, k)
        except Exception:  # noqa
            pass
        try:
            t3 = tilt3d(src, it)
            if t3:
                it["sauKhiHien"] = t3
        except Exception:  # noqa
            pass
    goi = summarize(items, zs, trs)
    dt = dac_trung(items)
    clean = lambda L: [{k: v for k, v in x.items() if not k.startswith("_")} for x in L]  # noqa: E731
    res = {"chuDoHoa": clean(items), "zoom": zs, "chuyenCanh": trs, "goiY": goi,
           "dacTrung": [{"t": it["t"], "tu": round(it["_a"] - 0.1, 2), "den": round(it["_a"] + it["vao_ms"] / 1000 + 0.4, 2), "cat": it["_crop"], "kieu": it["kieu"], "anh": it.get("anh")} for it in dt]}
    (pdir / "chuyen-dong.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    st["chuyenDong"] = {"file": "chuyen-dong.json", "baoCao": "chuyen-dong.md", **{k: v for k, v in goi.items() if k != "style"}}
    gy = st.setdefault("goiY", {})
    gy["chuyenDong"] = goi.get("style", {})
    # đưa vào gợi ý phong cách của máy (phongcach.py đọc goiY.style) — chỉ điền chỗ còn trống, Claude ghi _mau/phong-cach.json thì theo Claude
    gst = gy.setdefault("style", {})
    s0 = goi.get("style") or {}
    if s0.get("text"):
        tx = gst.setdefault("text", {})
        for k, v in s0["text"].items():
            tx.setdefault(k, v)
        if s0.get("inDur"):
            tx.setdefault("inDur", s0["inDur"])
    if s0.get("motion"):
        gst.setdefault("motion", {}).setdefault("ease", s0["motion"]["ease"])
    if s0.get("effects"):
        gst.setdefault("effects", {}).setdefault("zoomStyle", s0["effects"]["zoomStyle"])
    c = goi.get("chu")
    if c:
        gy.setdefault("thanhPhan", {})["hieuung"] = f"chữ hiện {c['kieuChinh']} ~{c['vao_ms_trungVi']}ms, {s0.get('motion', {}).get('ease', '')}"[:60]
    pf.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    _md(pdir, res, src)
    c = goi.get("chu") or {}
    print(f"Xong: đo {len(items)} chữ/đồ họa, {len(zs)} zoom, {len(trs)} chuyển cảnh. "
          + (f"Chữ hiện chủ yếu kiểu '{c.get('kieuChinh')}', ~{c.get('vao_ms_trungVi')} ms, easing {c.get('easing')}. " if c else "")
          + f"ĐỌC {pdir / 'chuyen-dong.md'}")
    return res


def _md(pdir: Path, r: dict, src: Path):
    g = r["goiY"]
    L = ["# Chuyển động của video mẫu (máy đo từng khung, 30 hình/giây)", "",
         "Đối chiếu bằng mắt với dải ảnh `chuyen-dong_XX.jpg` (mỗi dải = lúc 1 chữ / đồ họa hiện, có mốc ms).", ""]
    c = g.get("chu")
    if c:
        L += ["## Chữ / đồ họa", "",
              f"- Kiểu hiện: {', '.join(f'{k} ×{v}' for k, v in sorted(c['kieuHien'].items(), key=lambda x: -x[1]))} → chủ yếu **{c['kieuChinh']}**",
              f"- Thời gian hiện: trung vị **{c['vao_ms_trungVi']} ms** (từ {c['vao_ms_khoang'][0]} tới {c['vao_ms_khoang'][1]} ms)",
              f"- Easing hay dùng: **{c.get('easing')}** (GSAP `{c.get('gsap')}`, CSS `{c.get('bezierMau')}`) · có nảy: {int(c['tiLeNay'] * 100)}% số lần"
              + (f" · so le: {c['soLe']}" if c.get("soLe") else ""), ""]
        if c.get("co3D"):
            L += [f"- **3D:** {c['co3D']}", ""]
        L += ["| # | giây | kiểu | hiện (ms) | easing | nảy | biến mất | sau khi hiện | ảnh |", "|---|---|---|---|---|---|---|---|---|"]
        for k, it in enumerate(r["chuDoHoa"], 1):
            e = it.get("easing") or {}
            L.append(f"| {k} | {it['t']} | {it['kieu']}{' ×' + str(it['so_le']) + ' nhịp' if it.get('so_le') else ''} | {it['vao_ms']} | {e.get('best', '?')} | "
                     f"{(e.get('spring') or {}).get('vuot', '—')} | {str(it.get('ra_ms', '?')) + ' ms ' + it.get('ra_kieu', '') if it.get('ra_ms') is not None else '?'} | {(it.get('sauKhiHien') or {}).get('kieu', '?')} | {it.get('anh') or ''} |")
        L.append("")
    z = g.get("zoom")
    if z:
        L += ["## Zoom trong cảnh", "", f"- {z['so']} lần, dài trung vị **{z['dai_ms_trungVi']} ms**, phóng ~×{z['phongTrungBinh']}, easing **{z.get('easing')}**", ""]
    t = g.get("chuyenCanh")
    if t:
        L += ["## Chuyển cảnh (không tính cắt thẳng)", "", f"- {t['so']} lần, dài trung vị **{t['dai_ms_trungVi']} ms**", ""]
    if r.get("chuyenCanh"):
        L += ["## HỌC CHUYỂN CẢNH → file mô tả (noi-mau/HUONG-DAN.md mục \"Học từ video mẫu\")", "",
              "Mỗi chuyển cảnh lạ / đặc trưng (không phải mờ chồng thường): tách → viết `_mau/noi/<tên>.json` → `thu` so với gốc, lặp tới khi",
              "hình khác ≤ ~3% (A/B là ảnh tĩnh nên cảnh tự chuyển động của clip vẫn còn khác). Lưu bộ phong cách thì các file này đi kèm bộ.", ""]
        for k, c in enumerate(r["chuyenCanh"], 1):
            L.append(f"{k}. giây {c['t']} — máy đoán '{c.get('kieu')}', dài ~{c['dai_ms']} ms:\n"
                     f"   `python scripts/hoc_noi.py tach \"_mau/{src.name}\" {c.get('giua', c['t'])} \"_hoc/noi-{k}\" --dai {c['dai_ms'] / 1000:.2f}`")
        L.append("")
    s = g.get("style")
    if s:
        L += ["## Gợi ý ghi vào bộ phong cách (phong-cach.json)", "", "```json", json.dumps({"style": {"text": s.get("text"), "motion": s.get("motion"),
              **({"effects": s["effects"]} if s.get("effects") else {})}, "plan_inDur_goiY": s.get("inDur")}, ensure_ascii=False, indent=1), "```",
              "`inDur` gợi ý = thời gian hiện trung vị (giây) — dùng cho khối text / sticker (`inDur`) khi viết plan theo bộ này.", ""]
    if r["dacTrung"]:
        L += ["## Hiệu ứng ĐẶC TRƯNG nên dựng lại bằng cảnh AI (học kỹ)", "",
              "Khối có sẵn của tool chỉ làm gần đúng mấy hiệu ứng này. Được nhờ \"học kỹ\" / \"học tối đa\" → mỗi cái chạy vòng học chuyển động",
              "(huong-dan/hoc-chuyen-dong.md), dựng thành cảnh AI rồi lưu kèm bộ phong cách (canh-ai/san/<tên> + khoá \"canhAI\" trong phong-cach.json):", ""]
        for k, d in enumerate(r["dacTrung"], 1):
            x, y, w, h = d["cat"]
            L.append(f"{k}. giây {d['t']} — kiểu {d['kieu']} ({d.get('anh') or ''}):\n   `python scripts/hoc_chuyen_dong.py tach \"_mau/{src.name}\" \"_hoc/dac-trung-{k}/goc\" --tu {d['tu']} --den {d['den']} --cat {x},{y},{w},{h}`")
        L.append("")
    (pdir / "chuyen-dong.md").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]).resolve())
