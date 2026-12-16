"""SĂN KHOẢNH KHẮC VFX — tự xem video người nói, tìm chỗ đáng làm hiệu ứng bám vật (chế độ SÁNG TẠO dùng, không cần người dùng chỉ):
  • CẦM VẬT  — tay cầm một vật (ly, quả, hộp, điện thoại…) ≥ 0,8 giây  → khung ngắm / thẻ giá đi theo / hơi nóng / băng / hologram
  • TUNG VẬT — vật rời tay bay nhanh                                    → quả cầu lửa / tia sét
  • VIẾT / CHỈ TAY — chỉ duỗi ngón trỏ, tay giơ cao                    → mực viết trên không / điểm chỉ
  • ÁO SÁNG TRƠN — đổi áo được                                        → doi_ao.py (nếu lời nói nhắc áo, đồ, Noel, Tết…)
  • KHUÔN MẶT RÕ — cận mặt                                             → lưới mặt quét (nếu lời nói nhắc cảm xúc, AI, biểu cảm…)
Đối chiếu lời nói (_work/words.json) quanh mỗi khoảnh khắc để gợi ý hiệu ứng hợp nghĩa câu, rồi IN SẴN LỆNH bam_vat.py / doi_ao.py.

  ./chay.sh san_vfx.py "<folder>" [--tu s --den s] [--fps 8]
Ra: _work/san-vfx.md (bảng đọc được + lệnh), _work/san-vfx.json, _work/san-vfx.jpg (ảnh từng khoảnh khắc, đánh số — XEM bằng mắt).
Đây là GỢI Ý: AI đạo diễn chọn 1–3 khoảnh khắc khớp ý video nhất (SANG-TAO.md mục 4e), không làm hết.
"""
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bam_vat  # noqa: E402

KW = [  # (biểu thức, gợi ý)
    (r"giá|đồng|nghìn|ngàn|triệu|tỷ|tỉ|\bk\b|rẻ|đắt", "the-gia"),
    (r"cà phê|cafe|trà|nóng|uống|phở|canh|súp|mì|lẩu", "hoi"),
    (r"lạnh|đá|kem|mát|băng|đông", "bang"),
    (r"lửa|nóng bỏng|năng lượng|mạnh|bùng nổ|cháy|hot", "lua"),
    (r"điện|sét|công nghệ|ai\b|trí tuệ|robot|máy", "set"),
    (r"phân tích|kiểm tra|thông số|chi tiết|sản phẩm|giới thiệu|review", "holo"),
    (r"áo|mặc|đồ|thời trang|outfit|noel|giáng sinh|tết|phong cách", "doiao"),
    (r"cảm xúc|biểu cảm|khuôn mặt|gương mặt|vui|buồn|giận|cười|mặt", "luoimat"),
    (r"viết|chữ|tên|ký|kí", "muc"),
]


def words_in(folder: Path, a, b):
    try:
        W = json.loads((folder / "_work" / "words.json").read_text(encoding="utf-8"))
    except Exception:
        return ""
    return " ".join(w.get("w", "") for w in W if a - 0.8 <= float(w.get("start", -9)) <= b + 0.8)


def hints(text):
    t = text.lower()
    return [h for rx, h in KW if re.search(rx, t)]


def color_preset(hsv_med):
    h, s, v = hsv_med
    if s < 35 and v > 200:
        return "trang"
    if 15 <= h <= 35 and 40 <= s <= 140 and v > 100:
        return "kem"
    if 8 <= h < 25 and s >= 150 and v >= 140:
        return "cam"
    if 20 <= h <= 35 and s >= 120:
        return "vang"
    if (h <= 7 or h >= 170) and s >= 140:
        return "do"
    if 40 <= h <= 85 and s >= 90:
        return "xanh-la"
    if 95 <= h <= 128 and s >= 110:
        return "xanh-duong"
    if 150 <= h <= 172 and s >= 80:
        return "hong"
    return None


def finger_ext(P, tip, pip):
    w = P[0]
    return math.dist(P[tip], w) > math.dist(P[pip], w) * 1.08


def main(a):
    import cv2
    if not a:
        sys.exit(__doc__)
    folder = Path(a[0]).resolve()
    try:
        from tiendo import stop_guard
        stop_guard(folder)
    except ImportError:
        pass
    video = bam_vat.main_video(folder)
    W, H, vw, vh, vfps, k, ox, oy = bam_vat.mapper(folder, video)
    dur = float(json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(video)],
                                          capture_output=True, text=True).stdout)["format"]["duration"])
    t0 = bam_vat.opt(a, "--tu", float, 0.0)
    t1 = min(dur, bam_vat.opt(a, "--den", float, dur))
    FPS = bam_vat.opt(a, "--fps", float, 8.0)
    Q = 4  # phân tích ở 1/4 khung xuất
    qw, qh = W // Q, H // Q
    sw, sh = int(round(vw * k / Q)) // 2 * 2, int(round(vh * k / Q)) // 2 * 2
    cx0, cy0 = int(round(-ox / Q)), int(round(-oy / Q))

    def frames(fps):
        for fr in bam_vat.read_frames(video, t0, t1, sw, sh, fps=fps):
            yield np.ascontiguousarray(fr[cy0:cy0 + qh, cx0:cx0 + qw])
    print("Bước 1/2: nền tĩnh…", flush=True)
    samp = list(frames(min(1.0, 60 / max(1, t1 - t0))))
    plate = np.median(np.stack(samp), axis=0).astype(np.uint8) if samp else None
    plab = cv2.cvtColor(plate, cv2.COLOR_BGR2LAB).astype(np.int16)

    import tay
    import doi_ao
    tay.ensure()
    doi_ao.ensure()
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision
    hl = vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(tay.MODEL)), num_hands=2, running_mode=vision.RunningMode.VIDEO,
        min_hand_detection_confidence=0.4, min_hand_presence_confidence=0.4, min_tracking_confidence=0.4))
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=BaseOptions(model_asset_path=str(doi_ao.MODEL)), output_category_mask=True))

    print("Bước 2/2: dò tay, vật, áo, mặt…", flush=True)
    rec = []  # mỗi khung: dict
    held_color = None
    last_held_t = -9
    hand_big = 0
    prev = None
    for i, fr in enumerate(frames(FPS)):
        t = t0 + i / FPS
        rgb = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
        big = cv2.resize(rgb, (qw * 2, qh * 2))
        r = hl.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=big), int(i * 1000 / FPS))
        cat = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)).category_mask.numpy_view().squeeze()
        lab = cv2.cvtColor(fr, cv2.COLOR_BGR2LAB).astype(np.int16)
        diff = np.abs(lab - plab).max(axis=2)
        cand = (((cat == 0) | (cat == 5)) & (diff > 28)).astype(np.uint8)
        cand = cv2.morphologyEx(cand, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        hsv = cv2.cvtColor(fr, cv2.COLOR_BGR2HSV)
        mov = cv2.absdiff(fr, prev).max(axis=2) if prev is not None else np.zeros(fr.shape[:2], np.uint8)
        prev = fr
        n, lb, st, ce = cv2.connectedComponentsWithStats(cand)
        f = {"t": round(t, 3), "hands": [], "obj": None, "fly": None}
        near = np.zeros_like(cand)
        for hlm in r.hand_landmarks:
            P = [(p.x * qw, p.y * qh) for p in hlm]
            xs, ys = [p[0] for p in P], [p[1] for p in P]
            hs = max(max(xs) - min(xs), max(ys) - min(ys), 4)
            hand_big = max(hand_big, hs)
            idx_only = finger_ext(P, 8, 6) and not finger_ext(P, 12, 10) and not finger_ext(P, 16, 14) and not finger_ext(P, 20, 18)
            f["hands"].append({"tip": [P[8][0] * Q, P[8][1] * Q], "size": hs * Q, "idx": bool(idx_only), "y": min(ys) * Q})
            m = int(hs * 0.5)
            x0, y0, x1, y1 = int(min(xs)) - m, int(min(ys)) - m, int(max(xs)) + m, int(max(ys)) + m
            pcx, pcy = (P[0][0] + P[9][0]) / 2, (P[0][1] + P[9][1]) / 2
            near[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = 1
            best = None
            for j in range(1, n):
                bx, by, bw, bh, ar = st[j]
                if ar < 0.2 * hs * hs or ar > 6 * hs * hs:
                    continue
                if bx > x1 or bx + bw < x0 or by > y1 or by + bh < y0:
                    continue
                sc = ar / (1 + math.dist(ce[j], (pcx, pcy)) / hs)
                if best is None or sc > best[0]:
                    best = (sc, j)
            if best and (f["obj"] is None or st[best[1]][4] > f["obj"]["area"]):
                j = best[1]
                bx, by, bw, bh, ar = st[j]
                med = np.median(hsv[lb == j], axis=0)
                f["obj"] = {"box": [int(bx * Q), int(by * Q), int(bw * Q), int(bh * Q)], "area": int(ar), "hsv": [int(v) for v in med]}
        if f["obj"]:
            held_color, last_held_t = f["obj"]["hsv"], t
        elif held_color is not None and t - last_held_t < 1.5:  # vật rời tay: tìm khối cùng màu ở xa tay
            for j in range(1, n):
                bx, by, bw, bh, ar = st[j]
                if ar < 6 or near[by:by + bh, bx:bx + bw].any() or float(mov[lb == j].mean()) < 25:
                    continue  # khối đứng yên (chữ / thẻ có sẵn) không phải vật bay
                med = np.median(hsv[lb == j], axis=0)
                if abs(int(med[0]) - held_color[0]) <= 12 and abs(int(med[1]) - held_color[1]) <= 60:
                    f["fly"] = {"box": [int(bx * Q), int(by * Q), int(bw * Q), int(bh * Q)], "hsv": [int(v) for v in med]}
                    break
        if i % max(1, int(FPS)) == 0:
            cl = cat == 4
            fa = cat == 3
            Lm = float(np.median(lab[:, :, 0][cl])) if cl.any() else 0
            Sm = float(np.median(hsv[:, :, 1][cl])) if cl.any() else 255
            f["ao"] = {"area": float(cl.mean()), "L": Lm, "S": Sm}
            f["mat"] = float(fa.mean())
        rec.append(f)

    hl.close()
    seg.close()  # đóng sớm: tránh báo lỗi rác lúc Python thoát

    # ---- gom thành khoảnh khắc
    def runs(pred, min_len, gap=2):
        out, cur, miss = [], [], 0
        for f in rec:
            if pred(f):
                cur.append(f)
                miss = 0
            elif cur:
                miss += 1
                if miss > gap:
                    out.append(cur)
                    cur, miss = [], 0
        if cur:
            out.append(cur)
        return [c for c in out if c[-1]["t"] - c[0]["t"] >= min_len]
    M = []
    held = []
    for c in runs(lambda f: f["obj"] is not None, 0.8):
        cur = [c[0]]
        for f in c[1:]:
            a_, b_ = cur[-1]["obj"], f["obj"]
            ca = (a_["box"][0] + a_["box"][2] / 2, a_["box"][1] + a_["box"][3] / 2)
            cb = (b_["box"][0] + b_["box"][2] / 2, b_["box"][1] + b_["box"][3] / 2)
            if abs(a_["hsv"][0] - b_["hsv"][0]) > 15 or abs(a_["hsv"][2] - b_["hsv"][2]) > 70 or math.dist(ca, cb) > 3 * max(a_["box"][2], a_["box"][3]):
                held.append(cur)
                cur = []
            cur.append(f)
        held.append(cur)
    held = [c for c in held if c[-1]["t"] - c[0]["t"] >= 0.8]
    def moving(c):  # vật cầm tay luôn xê dịch; khối đứng yên = chữ / thẻ có sẵn trong video
        cs = np.array([[f["obj"]["box"][0] + f["obj"]["box"][2] / 2, f["obj"]["box"][1] + f["obj"]["box"][3] / 2] for f in c])
        return float(cs.std(axis=0).max()) > 6
    for c in [c for c in held if moving(c)]:
        mid = c[len(c) // 2]
        hsv = np.median([f["obj"]["hsv"] for f in c], axis=0)
        M.append({"loai": "cam-vat", "tu": c[0]["t"], "den": c[-1]["t"], "box": mid["obj"]["box"], "luc": mid["t"],
                  "mau": color_preset([int(v) for v in hsv])})
    for c in runs(lambda f: f["fly"] is not None, 0.2, gap=1):
        mid = c[len(c) // 2]
        M.append({"loai": "tung-vat", "tu": c[0]["t"], "den": c[-1]["t"], "box": mid["fly"]["box"], "luc": mid["t"],
                  "mau": color_preset(mid["fly"]["hsv"])})
    for c in runs(lambda f: any(h["idx"] and h["y"] < H * 0.62 for h in f["hands"]), 1.0):
        tips = [next(h["tip"] for h in f["hands"] if h["idx"]) for f in c if any(h["idx"] for h in f["hands"])]
        path = sum(math.dist(tips[i], tips[i + 1]) for i in range(len(tips) - 1))
        hs = np.median([h["size"] for f in c for h in f["hands"] if h["idx"]])
        loai = "viet-tren-khong" if path > 8 * hs else "chi-tay"
        tip = tips[len(tips) // 2]
        M.append({"loai": loai, "tu": c[0]["t"], "den": c[-1]["t"], "box": [int(tip[0] - 40), int(tip[1] - 40), 80, 80], "luc": c[len(c) // 2]["t"]})
    aos = [f for f in rec if "ao" in f]
    ok_ao = [f for f in aos if f["ao"]["area"] > 0.05 and f["ao"]["L"] > 150 and f["ao"]["S"] < 70]
    if aos and len(ok_ao) > 0.6 * len(aos):
        M.append({"loai": "ao-sang-tron", "tu": ok_ao[0]["t"], "den": ok_ao[-1]["t"], "box": None, "luc": ok_ao[len(ok_ao) // 2]["t"]})
    mats = [f for f in aos if f["mat"] > 0.03]
    if mats:
        M.append({"loai": "mat-ro", "tu": mats[0]["t"], "den": mats[-1]["t"], "box": None, "luc": mats[len(mats) // 2]["t"],
                  "can": round(float(np.median([f["mat"] for f in mats])), 3)})

    # ---- lời nói + gợi ý lệnh
    q = f'"{folder.name}"'
    for m in M:
        m["loi"] = words_in(folder, m["tu"], m["den"]) if m["loai"] not in ("ao-sang-tron", "mat-ro") else ""
        hs_ = hints(m["loi"])
        m["goiy"] = hs_
        L = m["loai"]
        cmd, fx = [], []
        if L in ("cam-vat", "tung-vat"):
            ten = "vat%d" % (M.index(m) + 1)
            dov = f"--mau {m['mau']}" if m.get("mau") else "--hop " + ",".join(str(v) for v in m["box"]) + f" --luc {m['luc']:.2f}"
            pad = 0.3
            cmd.append(f"bam_vat.py do {q} {ten} --tu {max(0, m['tu'] - pad):.2f} --den {m['den'] + pad:.2f} {dov}")
            if L == "tung-vat":
                fx = ["lua"] + (["set"] if "set" in hs_ else [])
            else:
                fx = [x for x in ("hoi", "bang", "set", "holo") if x in hs_] or ["ngam", "holo"]
                if "lua" in hs_:
                    fx.insert(0, "nangluong")
                if "the-gia" in hs_:
                    fx.append("thẻ giá: chip + bam_vat.py gan")
            cmd += [f"bam_vat.py thu {q} {ten} {x}" for x in fx if " " not in x]
        elif L == "viet-tren-khong":
            cmd = [f"bam_vat.py do {q} tay --tu {m['tu']:.2f} --den {m['den']:.2f} --tay",
                   f"bam_vat.py thu {q} tay muc --vung <vùng trống x0,y0,x1,y1> --lat"]
        elif L == "chi-tay":
            cmd = [f"bam_vat.py do {q} tay --tu {m['tu']:.2f} --den {m['den']:.2f} --tay", f"bam_vat.py thu {q} tay holo"]
        elif L == "ao-sang-tron":
            cmd = [f'doi_ao.py {q} thu-do --tu <s> --den <s> --chuoi "len-noel@<s>, mau:#1e1d1f@<s>"  (đoạn 3–5 giây, câu nhắc áo / đổi phong cách)']
        elif L == "mat-ro":
            cmd = [f"bam_vat.py do {q} mat --tu <s> --den <s+3> --mat", f"bam_vat.py thu {q} mat luoi-mat  (câu nói về cảm xúc / AI / biểu cảm)"]
        m["lenh"] = cmd
        base = {"tung-vat": 4, "viet-tren-khong": 4, "cam-vat": 3, "chi-tay": 1, "ao-sang-tron": 0, "mat-ro": 0}[L]
        m["diem"] = round(base + min(4.0, m["den"] - m["tu"]) * 0.5 + 2 * len(hs_), 2)
    M.sort(key=lambda m: -m["diem"])
    work = folder / "_work"
    (work / "san-vfx.json").write_text(json.dumps(M, ensure_ascii=False, indent=1), encoding="utf-8")
    NAME = {"cam-vat": "CẦM VẬT", "tung-vat": "TUNG VẬT", "viet-tren-khong": "VIẾT TRÊN KHÔNG", "chi-tay": "CHỈ TAY",
            "ao-sang-tron": "ÁO SÁNG TRƠN (đổi áo được)", "mat-ro": "KHUÔN MẶT RÕ"}
    md = [f"# Săn khoảnh khắc VFX — {folder.name}", "", f"{len(M)} khoảnh khắc (giây VIDEO GỐC). Chọn 1–3 cái khớp ý câu nói nhất; "
          "XEM _work/san-vfx.jpg; mọi lệnh chạy bằng ./chay.sh (máy ảo) hoặc nho_may.py bamvat / doiao (máy thật).", ""]
    for i, m in enumerate(M, 1):
        md.append(f"## {i}. {NAME[m['loai']]} — {m['tu']:.2f}–{m['den']:.2f}s" + (f"  (màu: {m['mau']})" if m.get("mau") else ""))
        if m["loi"]:
            md.append(f"Lời: “{m['loi'][:160]}”")
        if m["goiy"]:
            md.append("Từ khoá gợi ý: " + ", ".join(m["goiy"]))
        md += ["```", *m["lenh"], "```", ""]
    if not M:
        md.append("Không thấy khoảnh khắc nào rõ (không cầm / tung vật, không chỉ tay). Vẫn có thể tự chọn đoạn và chạy bam_vat.py.")
    (work / "san-vfx.md").write_text("\n".join(md), encoding="utf-8")
    # ảnh xem
    tiles = []
    for i, m in enumerate(M[:12], 1):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{m['luc']:.2f}", "-i", str(video), "-frames:v", "1", "-vf",
                              f"scale={sw * 2}:{sh * 2}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
        if len(raw) < sw * sh * 12:
            continue
        im = np.frombuffer(raw, np.uint8)[:sw * sh * 12].reshape(sh * 2, sw * 2, 3)[cy0 * 2:cy0 * 2 + qh * 2, cx0 * 2:cx0 * 2 + qw * 2].copy()
        if m.get("box"):
            x, y, w, h = [v / 2 for v in m["box"]]
            cv2.rectangle(im, (int(x), int(y)), (int(x + w), int(y + h)), (0, 255, 0), 3)
        lab_ = f"{i}. {m['loai']} {m['tu']:.1f}-{m['den']:.1f}s"
        cv2.rectangle(im, (0, 0), (len(lab_) * 15 + 20, 40), (0, 0, 0), -1)
        cv2.putText(im, lab_, (10, 29), 0, 0.8, (0, 255, 255), 2)
        tiles.append(cv2.resize(im, (480, int(480 * qh / qw))))
    if tiles:
        while len(tiles) % 3:
            tiles.append(np.zeros_like(tiles[0]))
        cv2.imwrite(str(work / "san-vfx.jpg"), np.vstack([np.hstack(tiles[i:i + 3]) for i in range(0, len(tiles), 3)]))
    print(f"Tìm được {len(M)} khoảnh khắc → {work / 'san-vfx.md'} (+ san-vfx.jpg). Top:")
    for m in M[:6]:
        print(f"  {NAME[m['loai']]:<28} {m['tu']:6.2f}–{m['den']:6.2f}s  {'/'.join(m['goiy']) or ''}")


if __name__ == "__main__":
    main(sys.argv[1:])
