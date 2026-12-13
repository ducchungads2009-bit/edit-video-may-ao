"""ĐẠO DIỄN TỰ ĐỘNG — đọc lời nói (chữ + mốc giây) và TIẾNG (độ to, cao độ, khoảng lặng) rồi đề xuất bảng nhịp:
câu nào là hook / số liệu / liệt kê / cao trào / kêu gọi, từ nào được NHẤN GIỌNG (đặt zoom giật / chữ bật đúng từ đó),
chỗ ngắt nào để cắt / đổi cảnh, và kỹ thuật hợp với từng câu. Claude dùng bảng này khi viết plan.json (huong-dan/sang-tao.md mục 4a).

    python scripts/dao_dien.py "<folder>" [--zoom] [--toi-da 6]

Ra: <folder>/_work/dao-dien.json + dao-dien.md (bảng đọc được).
--zoom: GHI THÊM khối zoom "punch"/"smooth" vào plan.json ở các từ nhấn mạnh nhất (video có người nói; bỏ nếu plan đã có zoom
        ở gần đó; khoảng cách ≥ 4 giây; tối đa --toi-da khối). Không có --zoom = chỉ đề xuất, không sửa plan.
"""
import json
import math
import re
import subprocess
import sys
from pathlib import Path

SR = 16000
SO = re.compile(r"^\d|^(hai|ba|bốn|năm|sáu|bảy|tám|chín|mười|trăm|nghìn|ngàn|triệu|tỷ|tỉ)$", re.I)
TIEN = re.compile(r"\b(tỷ|tỉ|triệu|nghìn|ngàn|đồng|vnđ|usd|giá)\b|\$|%", re.I)
KEU = re.compile(r"(nhắn|inbox|gọi|liên hệ|đăng ký|follow|theo dõi|bình luận|comment|link|ngay|hotline|zalo)", re.I)
HOI = re.compile(r"\?|^(bạn|anh|chị|có ai|liệu|tại sao|vì sao|làm sao|bao giờ)", re.I)
DON_VI = re.compile(r"\b(phút|giây|km|mét|m2|ha|tầng|phòng|năm|tháng|lần|người)\b", re.I)
HU_TU = set("""bạn mình tôi anh chị em đã bao giờ mà ở là và của có được cho để này đó những các một thì sẽ đang rất từ chỉ với trong ra tới
điều khi nếu như cũng vì nên thế nào gì ai đây kia lại còn đều vẫn hãy cùng theo về lên xuống đi đến bị do bởi vậy rồi nữa luôn chứ ạ nhé
nha thôi mới vừa sau trước""".split())
BAT = re.compile(r"(bất ngờ|không ngờ|sốc|thật ra|sự thật|bí mật|nhưng|tuy nhiên|đặc biệt|duy nhất|nhất)", re.I)


def _audio(folder: Path) -> Path | None:
    info = json.loads((folder / "_work" / "info.json").read_text(encoding="utf-8"))
    for k in ("voice", "video"):
        v = info.get(k)
        if v and (folder / v).exists():
            return folder / v
    return None


def _env(path: Path):
    """độ to (dB) mỗi 10 ms + cao độ thô (Hz, tự tương quan) mỗi 40 ms"""
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    x = np.frombuffer(r.stdout, dtype=np.float32)
    h = SR // 100
    n = len(x) // h
    db = 20 * np.log10(np.sqrt(np.mean(x[:n * h].reshape(n, h) ** 2, axis=1)) + 1e-6)
    f0 = []
    w = SR // 25
    for i in range(0, len(x) - w, w):
        s = x[i:i + w] - np.mean(x[i:i + w])
        if np.sqrt(np.mean(s ** 2)) < 0.01:
            f0.append(0.0)
            continue
        c = np.correlate(s, s, "full")[w - 1:]
        lo, hi = SR // 400, SR // 70
        k = lo + int(np.argmax(c[lo:hi]))
        f0.append(SR / k if c[k] > 0.3 * c[0] else 0.0)
    return db, np.array(f0)


def cau_tu(words: list, cau=None) -> list:
    """gom chữ thành câu: theo cau.json (video từ kịch bản) nếu có; không thì dấu câu / khoảng lặng rõ (ngưỡng tự tính theo
    người nói), câu dài quá 14 chữ thì tách ở chỗ lặng nhất bên trong"""
    if cau:
        out = []
        for c in cau:
            g = [w for w in words if c["start"] - 0.15 <= w["start"] < c["end"] + 0.05]
            if g:
                out.append(g)
        if out:
            return out
    gaps = sorted(max(0, b["start"] - a["end"]) for a, b in zip(words, words[1:]))
    ng = max(0.16, gaps[int(len(gaps) * 0.88)] if gaps else 0.3)
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        gap = (nxt["start"] - w["end"]) if nxt else 9
        if str(w.get("w", ""))[-1:] in ".!?…" or gap >= ng:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    res = []
    for c in out:
        while len(c) > 14:
            k = max(range(5, len(c) - 4), key=lambda j: c[j]["start"] - c[j - 1]["end"])
            res.append(c[:k])
            c = c[k:]
        res.append(c)
    return res


def phan_tich(folder: Path):
    import numpy as np
    W = json.loads((folder / "_work" / "words.json").read_text(encoding="utf-8"))
    W = [w for w in W if w.get("keep", True) is not False and w.get("end", 0) > w.get("start", 0)]
    if not W:
        sys.exit("Chưa có lời nói (_work/words.json trống) — video không lời: dựng theo nhịp nhạc (huong-dan/nhip-nhac.md).")
    ap = _audio(folder)
    db, f0 = _env(ap) if ap else (None, None)
    for w in W:  # độ to + cao độ trung bình của từng chữ
        a, b = int(w["start"] * 100), max(int(w["start"] * 100) + 1, int(w["end"] * 100))
        w["_db"] = float(np.mean(db[a:b])) if db is not None and a < len(db) else -40.0
        fa, fb = int(w["start"] * 25), max(int(w["start"] * 25) + 1, int(w["end"] * 25))
        seg = f0[fa:fb] if f0 is not None else []
        seg = [v for v in seg if v > 0]
        w["_f0"] = float(np.median(seg)) if len(seg) else 0.0
        w["_dur"] = w["end"] - w["start"]
    cj = folder / "cau.json"
    cs = cau_tu(W, json.loads(cj.read_text(encoding="utf-8")) if cj.exists() else None)
    tong = W[-1]["end"]
    rows = []
    cau_txt = [x.get("text") for x in json.loads(cj.read_text(encoding="utf-8"))] if cj.exists() else []
    for i, c in enumerate(cs):
        txt = (cau_txt[i] if i < len(cau_txt) and cau_txt[i] else " ".join(str(w["w"]) for w in c)).strip()
        dbs = [w["_db"] for w in c]
        md = float(np.median(dbs))
        fs = [w["_f0"] for w in c if w["_f0"] > 0]
        mf = float(np.median(fs)) if fs else 0
        durs = [w["_dur"] for w in c]
        mdur = float(np.median(durs))
        # điểm nhấn của từng chữ: to hơn câu + cao giọng hơn + kéo dài hơn + là số / từ khoá
        for w in c:
            s = (w["_db"] - md) / 4 + ((w["_f0"] - mf) / max(mf, 1) * 3 if mf and w["_f0"] else 0) + (w["_dur"] / max(mdur, 0.05) - 1) * 0.8
            t = str(w["w"]).strip(".,!?;:…").lower()
            if SO.search(t) or TIEN.search(t):
                s += 0.8
            if len(t) <= 1:
                s -= 1
            if t in HU_TU:  # hư từ / đại từ ít khi là chỗ nhấn
                s -= 1.2
            w["_nhan"] = round(s, 2)
        top = sorted(c, key=lambda w: -w["_nhan"])[:2]
        vt = (c[0]["start"] / tong) if tong else 0
        so = sum(1 for w in c if SO.search(str(w["w"]).lower()))
        if i == 0 or vt < 0.12:
            vai = "HOOK"
        elif KEU.search(txt) and vt > 0.6:
            vai = "KÊU GỌI"
        elif txt.count(",") >= 2 and not TIEN.search(txt):
            vai = "LIỆT KÊ"
        elif so and (TIEN.search(txt) or DON_VI.search(txt)) or len(re.findall(r"\d", txt)) >= 2:
            vai = "SỐ LIỆU / GIÁ"
        elif BAT.search(txt):
            vai = "CAO TRÀO / BẤT NGỜ"
        elif txt.count(",") >= 2 or re.search(r"\b(và|cùng|với)\b", txt) and txt.count(",") >= 1:
            vai = "LIỆT KÊ"
        elif HOI.search(txt):
            vai = "CÂU HỎI"
        else:
            vai = "KỂ / GIẢI THÍCH"
        nang = float(np.mean(dbs) - (np.mean(db) if db is not None else -30))
        goi_y = {
            "HOOK": "chữ lớn 2 tầng (chu-tap-chi hai-tang) bật ở từ nhấn; zoom giật nhẹ; tiếng whoosh / reverse vào cảnh 2",
            "KÊU GỌI": "khung góc (chu-tap-chi goc) + bụi sáng nền / nút; tiếng bell; giữ hình sạch, không hiệu ứng mạnh",
            "SỐ LIỆU / GIÁ": "số khổng lồ (chu-tap-chi chu-to) hiện đúng từ số; nếu là giá chốt → Blender chu-vo theo font phong cách; riser trước, hit / impact ở số",
            "CAO TRÀO / BẤT NGỜ": "khoảnh khắc mạnh DUY NHẤT của video (Blender / zoom in chậm / riser → impact) rồi 2–4s thở",
            "LIỆT KÊ": "mỗi ý 1 cảnh cắt đúng từ khoá + mục số (chu-tap-chi muc-so 01/02/03); tick nhẹ",
            "CÂU HỎI": "chữ hỏi nổi bật, khoảng lặng sau câu để cắt sang câu trả lời",
            "KỂ / GIẢI THÍCH": "để hình sạch / đổi cỡ cảnh (canh_co.py), phụ đề là đủ; minh hoạ nếu lời nhắc vật cụ thể",
        }[vai]
        rows.append({"i": i + 1, "tu": round(c[0]["start"], 2), "den": round(c[-1]["end"], 2), "chu": txt, "vai": vai,
                     "nhan": [{"w": str(w["w"]), "t": round(w["start"], 2), "diem": w["_nhan"]} for w in top],
                     "nangLuong": round(nang, 1), "goiY": goi_y})
    # chỗ ngắt tốt để cắt / đổi cảnh
    ngat = [{"t": round((a["end"] + b["start"]) / 2, 2), "lang": round(b["start"] - a["end"], 2)}
            for a, b in zip(W, W[1:]) if b["start"] - a["end"] >= 0.18]
    return rows, ngat, W


def ghi(folder: Path, rows, ngat):
    wk = folder / "_work"
    (wk / "dao-dien.json").write_text(json.dumps({"cau": rows, "ngat": ngat}, ensure_ascii=False, indent=1), encoding="utf-8")
    L = ["# Bảng nhịp đề xuất (scripts/dao_dien.py) — Claude chỉnh lại theo ý tưởng, rồi chép vào sang-tao/ghi-chu.md", "",
         "| # | Giây | Lời | Vai trò | Từ nhấn (giây) | Gợi ý kỹ thuật |", "|---|---|---|---|---|---|"]
    for r in rows:
        nh = ", ".join(f"**{x['w']}** {x['t']}" for x in r["nhan"])
        L.append(f"| {r['i']} | {r['tu']}–{r['den']} | {r['chu'][:70]} | {r['vai']} | {nh} | {r['goiY']} |")
    L += ["", "Chỗ ngắt (cắt / đổi cảnh / chèn chữ mới): " + ", ".join(f"{n['t']}s" for n in ngat[:40])]
    (wk / "dao-dien.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


def them_zoom(folder: Path, rows, toi_da=6):
    pf = folder / "plan.json"
    plan = json.loads(pf.read_text(encoding="utf-8")) if pf.exists() else {"elements": []}
    info = json.loads((folder / "_work" / "info.json").read_text(encoding="utf-8"))
    if info.get("mode") in ("audio", "voice") and not (folder / "_work" / "mat.json").exists():
        print("Video chỉ có tiếng / không có người trong khung — không thêm zoom.")
        return
    st = ((plan.get("style") or {}).get("effects") or {})
    kieu = "smooth" if st.get("zoomEase") == "smooth" else "punch"
    co = [e for e in plan.get("elements", []) if e and e.get("type") == "zoom"]
    ung = sorted((x for r in rows for x in r["nhan"] if r["vai"] not in ("KỂ / GIẢI THÍCH",)), key=lambda x: -x["diem"])
    them = []
    for x in ung:
        if len(them) >= toi_da or x["diem"] < 0.6:
            break
        t = x["t"]
        if any(abs(t - e["start"]) < 4 for e in co + them):
            continue
        them.append({"type": "zoom", "start": round(max(0, t - 0.05), 2), "end": round(t + (2.4 if kieu == "smooth" else 1.2), 2),
                     "style": kieu, "scale": 1.18 if kieu == "punch" else 1.12, "_daoDien": x["w"]})
    plan.setdefault("elements", []).extend(them)
    pf.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Đã thêm {len(them)} zoom ({kieu}) ở: " + ", ".join(f"{z['_daoDien']} {z['start']}s" for z in them))


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    folder = Path(a[0]).resolve()
    rows, ngat, _ = phan_tich(folder)
    ghi(folder, rows, ngat)
    if "--zoom" in a:
        them_zoom(folder, rows, int(a[a.index("--toi-da") + 1]) if "--toi-da" in a else 6)


if __name__ == "__main__":
    main()
