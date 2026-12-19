"""QUY TẮC BẢN ĐỒ VIỆT NAM + QUỐC HUY / QUỐC HIỆU (người dùng chốt 19/12/2026) — mọi AI, mọi bản (Mac / Windows / máy ảo).

1. Bản đồ LIÊN QUAN ĐẾN VIỆT NAM (cả nước, Biển Đông, Đông Dương, Đông Nam Á, châu Á có Việt Nam…) PHẢI có quần đảo HOÀNG SA và
   TRƯỜNG SA thuộc Việt Nam (cùng màu lãnh thổ VN, ghi tên). Không có -> KHÔNG DÙNG bản đồ đó. Bản đồ tỉnh / thành phố / phường và
   bản đồ nước khác KHÔNG bị quy tắc này (dùng bình thường).
   - mapTour cả nước: bo_sung_tour() TỰ THÊM vùng Hoàng Sa + Trường Sa (ban_do.py --vung / giao diện gọi qua fill_tour).
   - Ảnh / video bản đồ VN tự tìm (Pixabay, Openverse): loai_nguon() LOẠI — chỉ dùng bản đồ người dùng cung cấp hoặc tool tự vẽ đúng.
   - Cảnh AI (canhAI) vẽ bản đồ VN: phải có chữ "Hoàng Sa" + "Trường Sa" trong cảnh, tô cùng màu VN.
2. KHÔNG tự vẽ lại QUỐC HUY, QUỐC HIỆU (CỘNG HOÀ XÃ HỘI CHỦ NGHĨA VIỆT NAM – Độc lập – Tự do – Hạnh phúc) bằng bất kỳ cách nào
   (HTML, SVG, Blender, ảnh AI…). Cần thì xin ảnh người dùng, dùng nguyên ảnh đó.
3. Video có BẤT KỲ hình bản đồ nào: sau khi dựng xong, báo người dùng MỐC THỜI GIAN có bản đồ (bao_cao()) để họ hậu kiểm.

Chạy riêng: python scripts/ban_do_vn.py "<folder>"   (in vi phạm + mốc bản đồ). soat.py / chat_luong.py / render.py / video_dai kiem tự gọi.
"""
import json
import math
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def bo_dau(s) -> str:
    s = unicodedata.normalize("NFD", str(s or "")).replace("đ", "d").replace("Đ", "D")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"[-_]+", " ", s)  # "ban-do_vietnam" -> "ban do vietnam"


# vùng / tên gọi mang tính CẢ NƯỚC hoặc rộng hơn có Việt Nam (tỉnh, thành phố không nằm trong đây)
VN_RONG = re.compile(r"(viet ?nam|\bvn\b|bien dong|east sea|south china sea|dong duong|indochin|dong nam a|south ?east asia|"
                     r"\bchau a\b|\basia\b|asean|hoang sa|truong sa|paracel|spratly)")
BAN_DO = re.compile(r"(ban do|\bmaps?\b|atlas|cartograph|\bglobe\b|dia cau|lanh tho|territor|geojson|topojson)")
# trong mã cảnh AI ".map(" có khắp nơi -> dấu hiệu bản đồ phải chặt hơn
BAN_DO_MA = re.compile(r"(ban do|geojson|topojson|maplibre|leaflet|geopath|geomercator|geoequirect|geoorthographic|geonaturalearth|"
                       r"d3\.geo|world-?atlas|countries-?\d|natural ?earth|lanh tho|\batlas\b|cartograph)")
HS = re.compile(r"hoang sa")
TS = re.compile(r"truong sa")
QUOC_HUY = re.compile(r"(quoc huy|quoc-huy|quoc_huy|national emblem|emblem of viet|coat of arms|cong hoa xa hoi chu nghia|"
                      r"doc lap\W+tu do\W+hanh phuc)")

# toạ độ tâm (lng, lat) + bán kính khung bát giác (km) — vẽ như mọi quần đảo khác trong mapTour (ban_do._octagon)
HOANG_SA = (111.95, 16.45, 95)
TRUONG_SA = (114.30, 9.70, 200)


def _octagon(lng, lat, km):
    dy = km / 111.32
    dx = km / (111.32 * max(0.2, math.cos(math.radians(lat))))
    pts = [[round(lng + dx * math.cos(math.pi / 8 + i * math.pi / 4), 4), round(lat + dy * math.sin(math.pi / 8 + i * math.pi / 4), 4)] for i in range(8)]
    return {"type": "Polygon", "coordinates": [pts + [pts[0]]]}


def _ten(x) -> str:
    if not isinstance(x, dict):
        return ""
    return " ".join(str(v) for v in [x.get("name"), x.get("label"), x.get("query"), *(x.get("parts") or [])] if v)


def tour_ca_nuoc(e: dict) -> bool:
    """mapTour nói về Việt Nam ở tầm cả nước / khu vực (viền phát sáng hoặc vùng là VN, Biển Đông, Đông Dương…)"""
    ten = " ".join([_ten(e.get("glow"))] + [_ten(r) for r in e.get("regions") or []] + [str(e.get("title") or "")])
    return bool(VN_RONG.search(bo_dau(ten)))


def tour_co_hsts(e: dict):
    ten = bo_dau(" ".join(_ten(r) for r in e.get("regions") or []))
    return bool(HS.search(ten)), bool(TS.search(ten))


def bo_sung_tour(e: dict, log: list = None) -> bool:
    """mapTour cả nước thiếu Hoàng Sa / Trường Sa -> thêm 2 vùng (cùng màu VN, không bay tới) + gộp vào viền phát sáng VN.
    Trả về True nếu có thêm."""
    if not isinstance(e, dict) or e.get("type") != "mapTour" or not tour_ca_nuoc(e):
        return False
    co_hs, co_ts = tour_co_hsts(e)
    if co_hs and co_ts:
        return False
    regs = e.setdefault("regions", [])
    g = e.get("glow") if isinstance(e.get("glow"), dict) else {}
    vn = next((r for r in regs if isinstance(r, dict) and re.search(r"viet ?nam", bo_dau(_ten(r)))), None)
    mau = (vn or {}).get("color") or g.get("color") or "#d7ff3a"
    at = (vn or {}).get("at", g.get("at", 0.3))
    them = []
    for co, ten, (lng, lat, km) in ((co_hs, "Hoàng Sa", HOANG_SA), (co_ts, "Trường Sa", TRUONG_SA)):
        if co:
            continue
        geo = _octagon(lng, lat, km)
        regs.append({"name": f"Quần đảo {ten}", "label": f"QĐ. {ten} (Việt Nam)", "geo": geo, "color": mau,
                     "opacity": (vn or {}).get("opacity", 0.55), "at": at, "focus": False, "labelSize": 30,
                     "hsts": True, "keep": True})
        if g.get("geo") and re.search(r"viet ?nam", bo_dau(_ten(g))):  # viền phát sáng cả nước ôm luôn 2 quần đảo
            gg = g["geo"]
            polys = [gg["coordinates"]] if gg["type"] == "Polygon" else list(gg["coordinates"])
            g["geo"] = {"type": "MultiPolygon", "coordinates": polys + [geo["coordinates"]]}
        them.append(ten)
    if them and log is not None:
        log.append(f"  QUY TẮC BẢN ĐỒ VN: tự thêm quần đảo {' + '.join(them)} (thuộc Việt Nam, màu {mau})")
    return bool(them)


def loai_nguon(*text) -> bool:
    """ảnh / video tự tìm (thẻ, tiêu đề, từ khoá) là BẢN ĐỒ liên quan Việt Nam -> True = loại (không biết có HS/TS hay không)
    hoặc QUỐC HUY / QUỐC HIỆU tìm từ nguồn ngoài -> True = loại."""
    s = bo_dau(" ".join(str(t or "") for t in text))
    if QUOC_HUY.search(s) and re.search(r"viet ?nam|cong hoa", s):
        return True
    return bool(BAN_DO.search(s) and VN_RONG.search(s))


def _mmss(t: float) -> str:
    t = max(0, int(round(float(t or 0))))
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60:02d}:{t % 60:02d}"


def _doc(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="ignore")
    except Exception:  # noqa
        return ""


def _canh_text(folder: Path, canh: str) -> str:
    d = folder / canh
    if not d.exists():
        return ""
    out = []
    for p in sorted(d.rglob("*")):
        if p.is_file() and p.suffix.lower() in (".html", ".js", ".json", ".md", ".svg", ".css", ".txt") and p.stat().st_size < 3_000_000:
            out.append(_doc(p))
    return bo_dau("\n".join(out))


def _nguon_tu_tim(folder: Path, e: dict, chon: dict) -> str:
    """thẻ / từ khoá của ảnh tự tìm (stock _pick, video dài chon.json); rỗng nếu là file người dùng"""
    src = str(e.get("src") or "")
    bits = []
    c = chon.get(e.get("daiId")) if e.get("daiId") else None
    if c and c.get("loai") != "tulieu" and not str(c.get("cid", "")).startswith("kho"):
        bits += [c.get("tags"), c.get("q"), c.get("tu_khoa"), " ".join(c.get("tk2") or [])]
    if src.startswith("assets/stock/"):
        p = folder / src
        bits += [_doc(p.parent / f"_chon_{p.stem}.json")[:2000], p.stem]  # stock.get ghi ứng viên đã chọn
    return " ".join(str(b) for b in bits if b)


def _la_cua_ban(src: str) -> bool:
    return any(k in src for k in ("assets/cua-ban/", "assets/thumbnail/", "assets/ban-do/", "/tl/")) or "cua-ban" in src


def quet(folder: Path, plan: dict = None):
    """-> (vi_pham: [str], moc: [(start, end, mô tả)]) — mốc là giây theo plan.json"""
    folder = Path(folder)
    if plan is None:
        try:
            plan = json.loads((folder / "plan.json").read_text(encoding="utf-8"))
        except Exception:  # noqa
            return [], []
    try:
        chon = json.loads((folder / "_work" / "dai" / "chon.json").read_text(encoding="utf-8"))
    except Exception:  # noqa
        chon = {}
    loi, moc = [], []
    for e in plan.get("elements") or []:
        if not isinstance(e, dict) or e.get("hidden"):
            continue
        t, a, b = e.get("type"), float(e.get("start") or 0), float(e.get("end") or e.get("start") or 0)
        o = f"{_mmss(a)}–{_mmss(b)}"
        if t == "mapTour":
            vn = tour_ca_nuoc(e)
            moc.append((a, b, "bản đồ vùng (mapTour)" + (" — Việt Nam cả nước" if vn else "")))
            if vn:
                hs, ts = tour_co_hsts(e)
                if not (hs and ts):
                    loi.append(f"BẢN ĐỒ VN {o}: mapTour cả nước THIẾU {'Hoàng Sa' if not hs else ''}{' + ' if not hs and not ts else ''}"
                               f"{'Trường Sa' if not ts else ''} → chạy `ban_do.py \"<folder>\" --vung` (máy tính: `nho_may.py bando \"<folder>\" --vung`) để tự thêm, hoặc bỏ bản đồ")
        elif t == "map":
            moc.append((a, b, "bản đồ vị trí (map)"))
            pl = [p for p in e.get("places") or [] if isinstance(p, dict) and p.get("lng") is not None]
            in_vn = any(102 <= float(p["lng"]) <= 118 and 6 <= float(p["lat"]) <= 24 for p in pl)
            if e.get("camera") == "globe" and in_vn:
                loi.append(f"BẢN ĐỒ VN {o}: khối map camera 'globe' bay qua bản đồ cả nước / châu Á (nền OpenStreetMap, không đảm bảo "
                           f"Hoàng Sa, Trường Sa) → đổi camera zoomin / fly / orbit")
        elif t == "mapBds":
            moc.append((a, b, "bản đồ khu vực (mapBds)"))
        elif t == "canhAI" and e.get("canh"):
            s = _canh_text(folder, e["canh"])
            if BAN_DO_MA.search(s):
                vn = bool(VN_RONG.search(s))
                moc.append((a, b, f"cảnh AI có bản đồ ({e['canh']})" + (" — Việt Nam" if vn else "")))
                if vn and not (HS.search(s) and TS.search(s)):
                    loi.append(f"BẢN ĐỒ VN {o}: cảnh AI {e['canh']} vẽ bản đồ liên quan Việt Nam nhưng không có chữ Hoàng Sa / Trường Sa "
                               f"→ vẽ thêm 2 quần đảo cùng màu VN + ghi tên, hoặc bỏ bản đồ")
            if QUOC_HUY.search(s):
                loi.append(f"QUỐC HUY / QUỐC HIỆU {o}: cảnh AI {e['canh']} có quốc huy / quốc hiệu tự vẽ → bỏ; cần thì xin ảnh người dùng")
        elif t == "text":
            if QUOC_HUY.search(bo_dau(e.get("text"))):
                loi.append(f"QUỐC HIỆU {o}: khối chữ “{str(e.get('text'))[:40]}” tự gõ quốc hiệu → bỏ; cần thì dùng ảnh người dùng cung cấp")
        if t in ("broll", "pip", "image", "photo", "video") and e.get("src"):
            src = str(e["src"])
            tu_tim = _nguon_tu_tim(folder, e, chon)
            ten = bo_dau(" ".join([Path(src).stem, str(e.get("note") or ""), str(e.get("label") or ""), tu_tim,
                                   str(((chon.get(e.get("daiId")) or {}).get("tl") or {}).get("ten") or "")]))
            if BAN_DO.search(ten):
                moc.append((a, b, f"hình bản đồ {Path(src).name}" + (" (người dùng cung cấp)" if _la_cua_ban(src) else "")))
                if tu_tim and not _la_cua_ban(src) and loai_nguon(tu_tim):
                    loi.append(f"BẢN ĐỒ VN {o}: {Path(src).name} là bản đồ liên quan Việt Nam TỰ TÌM (không chắc có Hoàng Sa, Trường Sa) "
                               f"→ thay cảnh khác hoặc dùng bản đồ người dùng cung cấp")
            if tu_tim and not _la_cua_ban(src) and QUOC_HUY.search(bo_dau(tu_tim)):
                loi.append(f"QUỐC HUY {o}: {Path(src).name} là quốc huy / quốc hiệu tự tìm → bỏ; chỉ dùng ảnh người dùng cung cấp")
    moc.sort()
    return list(dict.fromkeys(loi)), moc


def kiem(folder: Path, plan: dict = None) -> list:
    return quet(folder, plan)[0]


def bao_cao(folder: Path, plan: dict = None) -> list:
    """dòng in cuối khi dựng xong — Claude chép NGUYÊN mục mốc bản đồ vào tin nhắn báo kết quả cho người dùng"""
    loi, moc = quet(folder, plan)
    out = []
    if moc:
        out.append("BẢN ĐỒ TRONG VIDEO (báo người dùng các mốc này để hậu kiểm):")
        out += [f"  - {_mmss(a)}–{_mmss(b)}: {m}" for a, b, m in moc]
    for x in loi:
        out.append("[!] VI PHẠM QUY TẮC " + x)
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    r = bao_cao(Path(sys.argv[1]).resolve())
    print("\n".join(r) or "Không có bản đồ trong video.")
