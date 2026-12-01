"""BẢN ĐỒ BĐS KỂ CHUYỆN (khối "mapBds") — tìm toạ độ, đường đi, RANH GIỚI PHƯỜNG nét mịn, hình TRỤC ĐƯỜNG, rồi ra sẵn khối.

  python scripts/nho_may.py bando "<folder>" --bds "Nhà phố Tân Định@10.7915,106.6895" "Sân bay Tân Sơn Nhất" "Chợ Bến Thành@10.7725,106.6980"
        [--phuong "Phường Tân Định, Thành phố Hồ Chí Minh"] [--duong "Điện Biên Phủ|Đường Điện Biên Phủ, Thành phố Hồ Chí Minh"]…
        [--ban-kinh 1,3,5] [--radar] [--anh "assets/nha.jpg"] [--ten-phuong "TÂN ĐỊNH"]
  (chạy thẳng: python scripts/ban_do.py "<folder>" --bds …)

Điểm ĐẦU = căn nhà / dự án, các điểm sau = địa điểm nổi bật (viết như ban_do.py: "Tên", "Tên|câu tìm", "Tên@lat,lng", "Tên@<link Google Maps>").
  --phuong   ranh giới phường / xã / khu (OpenStreetMap, nét mịn) -> tô màu + chữ tên phường to nghiêng
  --duong    trục đường làm sáng + bảng tên (lặp lại cho nhiều đường; "Tên hiện|câu tìm")
  --ban-kinh vòng bán kính km (mặc định 1,3,5 khi có --radar)   --radar  radar quét quanh nhà
  --anh      ảnh căn nhà (trong dự án) cho thẻ ảnh trên ghim
Kết quả: _work/ban-do-bds-khoi.json (khối mapBds dựng sẵn — dán vào plan.json, sửa start/end, thêm "img" ảnh từng địa điểm).
Cần mạng (Nominatim + OSRM). ĐỌC dòng "tìm được:" xem đúng chỗ chưa.
"""
import json
import math
import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ban_do  # noqa: E402

ROOT = ban_do.ROOT
BCACHE = ROOT / "_cache" / "vung-bds.json"


def _cache():
    try:
        return json.loads(BCACHE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save(c):
    BCACHE.parent.mkdir(parents=True, exist_ok=True)
    BCACHE.write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")


def _nomi(prm: dict):
    w = 1.1 - (time.time() - ban_do._last[0])
    if w > 0:
        time.sleep(w)
    ban_do._last[0] = time.time()
    return ban_do._get("https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(prm), timeout=40) or []


def _r5(c):
    return [_r5(x) for x in c] if isinstance(c, list) and c and isinstance(c[0], list) else [round(c[0], 5), round(c[1], 5)]


def phuong(q: str) -> dict:
    """ranh giới phường / xã (Polygon | MultiPolygon) nét mịn ~5 m"""
    c = _cache()
    k = "p|" + q.lower().strip()
    if k not in c:
        res = None
        for cc in ("vn", None):
            prm = {"q": q, "format": "jsonv2", "limit": 6, "polygon_geojson": 1, "polygon_threshold": 0.00005}
            if cc:
                prm["countrycodes"] = cc
            r = _nomi(prm)
            poly = [x for x in r if (x.get("geojson") or {}).get("type") in ("Polygon", "MultiPolygon")]
            poly.sort(key=lambda x: (x.get("category") != "boundary", -float(x.get("importance") or 0)))
            if poly:
                g = poly[0]["geojson"]
                res = {"name": poly[0].get("name") or q, "full": poly[0].get("display_name", ""), "geo": {"type": g["type"], "coordinates": _r5(g["coordinates"])}}
                break
        c[k] = res
        _save(c)
    return c[k]


def duong(q: str, near: tuple, km: float = 6) -> dict:
    """hình trục đường (MultiLineString) — gom các đoạn cùng tên quanh nhà"""
    c = _cache()
    k = "d|%s|%.3f,%.3f" % (q.lower().strip(), near[0], near[1])
    if k not in c:
        lines, full = [], ""
        d = km / 111.0
        vb = f"{near[0] - d},{near[1] + d},{near[0] + d},{near[1] - d}"
        for prm in ({"q": q, "format": "jsonv2", "limit": 40, "polygon_geojson": 1, "polygon_threshold": 0.00003, "viewbox": vb, "bounded": 1},
                    {"q": q, "format": "jsonv2", "limit": 40, "polygon_geojson": 1, "polygon_threshold": 0.00003, "countrycodes": "vn"}):
            r = _nomi(prm)
            for x in r:
                g = x.get("geojson") or {}
                if x.get("category") != "highway" and x.get("class") != "highway":
                    continue
                segs = [g["coordinates"]] if g.get("type") == "LineString" else g.get("coordinates") if g.get("type") == "MultiLineString" else []
                for s in segs:
                    if any(math.hypot((p[0] - near[0]) * 109, (p[1] - near[1]) * 111) < km for p in s):
                        lines.append(_r5(s))
                        full = full or x.get("display_name", "")
            if lines:
                break
        c[k] = {"full": full, "geo": {"type": "MultiLineString", "coordinates": lines}} if lines else None
        _save(c)
    return c[k]


def _opts(args):
    o = {"duong": [], "rest": []}
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("--phuong", "--duong", "--ban-kinh", "--anh", "--ten-phuong") and i + 1 < len(args):
            if a == "--duong":
                o["duong"].append(args[i + 1])
            else:
                o[a[2:]] = args[i + 1]
            i += 2
            continue
        if a == "--radar":
            o["radar"] = True
        elif a != "--bds":
            o["rest"].append(a)
        i += 1
    return o


def main(folder: Path, args: list) -> list:
    o = _opts(args)
    res = ban_do.run(folder, o["rest"])
    pts = [p for p in res["places"] if "lat" in p]
    log = []
    for i, p in enumerate(res["places"]):
        tag = "NHÀ " if i == 0 else f"#{i} "
        if "error" in p:
            log.append(f"[!] {tag}{p['name']}: {p['error']}")
        else:
            extra = f" — {p['minutes']} phút / {p['km']} km" if p.get("minutes") else ""
            log.append(f"{tag}{p['name']}: {p['lat']:.5f}, {p['lng']:.5f}{extra}\n    tìm được: {p['full']}")
    home = pts[0]
    el = {"type": "mapBds", "start": 0, "basemap": "esri", "dim": 0.3, "sfx": "whoosh",
          "places": [{"name": p["name"], "lng": p["lng"], "lat": p["lat"], **({"label": f"{p['minutes']} phút"} if p.get("minutes") else {})} for p in pts],
          "paths": res["paths"]}
    if o.get("anh"):
        el["places"][0]["img"] = o["anh"]
    if o.get("phuong"):
        b = phuong(o["phuong"])
        if b and b.get("geo"):
            nm = o.get("ten-phuong") or b["name"]
            for pre in ("Phường ", "Xã ", "Thị trấn ", "Đặc khu "):
                if nm.startswith(pre):
                    nm = nm[len(pre):]
            el["area"] = {"name": nm.upper(), "geo": b["geo"]}
            log.append(f"Phường: {b['full'][:100]}")
        else:
            log.append(f"[!] không tìm thấy ranh giới “{o['phuong']}” — bỏ phần tô phường")
    roads = []
    for dq in o["duong"]:
        nm, q = (dq.split("|", 1) + [""])[:2] if "|" in dq else (dq, dq)
        r = duong(q or nm, (home["lng"], home["lat"]))
        if r:
            show = nm.strip()
            for pre in ("Đường ", "đường "):
                if show.startswith(pre):
                    show = show[len(pre):]
            roads.append({"name": show, "geo": r["geo"]})
            log.append(f"Đường {show}: {len(r['geo']['coordinates'])} đoạn — {r['full'][:80]}")
        else:
            log.append(f"[!] không tìm thấy đường “{dq}” quanh nhà")
    if roads:
        el["roads"] = roads
    if o.get("radar"):
        el["radar"] = True
    if o.get("ban-kinh") or o.get("radar"):
        el["rings"] = [float(x) if "." in x else int(x) for x in (o.get("ban-kinh") or "1,3,5").replace(";", ",").split(",") if x.strip()]
    n = len(pts) - 1
    el["end"] = round(1.5 + (2.1 if "area" in el else 0) + 1.7 + 2.1 * n + (2.2 if roads else 0) + (2.4 if el.get("radar") else 0) + (2.6 if el.get("rings") else 0) + 0.5, 1)
    out = folder / "_work" / "ban-do-bds-khoi.json"
    out.write_text(json.dumps(el, ensure_ascii=False), encoding="utf-8")
    log.append(f"\nKhối mapBds dựng sẵn ({el['end']} giây): {out}\n  -> dán vào plan.json, sửa start/end; thêm \"img\" (ảnh) / \"sub\" (dòng nhỏ) cho từng địa điểm.")
    return log


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    print("\n".join(main(Path(sys.argv[1]).resolve(), sys.argv[2:])))
