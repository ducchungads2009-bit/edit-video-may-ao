"""CHUYỂN CẢNH BẰNG CHÍNH HÌNH giữa 2 ảnh/video trám (broll) liền nhau — cảnh cũ và cảnh mới tự chuyển động nối vào nhau.

plan.json: ở broll ĐẾN (cảnh mới):  "noi": "<tên>"   ("noiDur": giây, mặc định theo file mô tả, thường 0.5–0.8)
  <tên> = file mô tả JSON, tìm theo thứ tự: <dự án>/noi/<tên>.json (AI tự viết cho video này) > <dự án>/_mau/noi/<tên>.json (học
  từ video mẫu — scripts/hoc_noi.py) > phong-cach/<bộ đang dùng>/noi-<tên>.json (lưu kèm bộ phong cách) > noi-mau/<tên>.json (thư viện).
  python scripts/noi.py ds [<dự án>]           danh sách (tên · nguồn · mô tả)
  python scripts/noi.py xem <tên> [<dự án>]    in file mô tả
Cách viết kiểu mới + ví dụ: noi-mau/HUONG-DAN.md.

FILE MÔ TẢ:
{
 "mo_ta": "…", "dur": 0.6,
 "ra":  [[p, {thông số}, "đường cong"], ...],   cảnh CŨ — các mốc p ∈ [0, 1] trong cửa sổ chuyển
 "vao": [[p, {thông số}, "đường cong"], ...],   cảnh MỚI
   thông số (thiếu = mặc định): tx, ty (tỉ lệ khung: -1 = trôi hết 1 bề ngang / dọc; 0) · sc (1) · rot (độ, 0) · bx, by (nhoè ngang /
   dọc px, 0) · op (độ hiện 0–1, 1). Tâm phóng / xoay: "tamRa" / "tamVao" [x, y] tỉ lệ khung (mặc định [0.5, 0.5]).
   đường cong của đoạn TỚI mốc đó: lin | in | out | io (bậc 3) | in5 | out5 | io5 | back (vượt rồi về) | step (nhảy ở cuối đoạn)
 "tren": "vao" | "ra"     lớp nào nằm trên (mặc định vao)
 "mat":  {"hinh": "tron" | "chu-nhat" | "thoi" | "sao" | "da-giac", "kf": [[p, {x, y, r, w, h, rot, n}, "cong"], ...]}
         MẶT NẠ cho lớp TRÊN: chỉ thấy lớp trên bên trong hình (x, y, w, h theo tỉ lệ khung; r theo bề NGANG; rot độ; n = số cạnh /
         số cánh sao). Hình to dần = cảnh mới lộ ra qua lỗ.
 "manh": {"so": 6, "huong": "doc" | "ngang", "tre": 0.4, "dao": false}
         CHIA lớp TRÊN thành <so> dải, dải i chạy trễ i·tre/(so−1) (tre = tỉ lệ cửa sổ), dao = đảo thứ tự
 "chop": [[p, {"op": 0–1, "mau": "#FFFFFF"}, "cong"], ...]   lớp màu phủ cả khung (chớp sáng / tối) trên cùng
}

render.py gọi ap(plan, folder) trước khi dựng: kéo dài broll cũ thêm dur/2, cho broll mới vào sớm dur/2 (2 cảnh chồng quanh điểm nối,
mốc theo lưới khung 30 fps), ghi "noiRa" / "noiVao" = {"kieu", "t0", "d", "spec"}, đặt z để lớp "tren" nằm trên.
Cả 2 bộ dựng đọc spec: remotion/src/Media.tsx (noiKf / noiLop / noiMat / noiManh / noiChop) và scripts/ve_nhanh.py (BrollEl dùng các
hàm dưới) — SỬA CÔNG THỨC THÌ SỬA CẢ HAI.
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAU = ROOT / "noi-mau"
W, H = 1080, 1920
DEF = {"tx": 0.0, "ty": 0.0, "sc": 1.0, "rot": 0.0, "bx": 0.0, "by": 0.0, "op": 1.0}


def cong(name, x):
    x = max(0.0, min(1.0, x))
    if name == "in":
        return x ** 3
    if name == "out":
        return 1 - (1 - x) ** 3
    if name == "io":
        return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2
    if name == "in5":
        return x ** 5
    if name == "out5":
        return 1 - (1 - x) ** 5
    if name == "io5":
        return 16 * x ** 5 if x < 0.5 else 1 - (-2 * x + 2) ** 5 / 2
    if name == "back":
        c = 1.70158
        return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
    if name == "step":
        return 1.0 if x >= 1 else 0.0
    return x


def kf_at(kf, p, defaults):
    """các mốc [[p, {..}, cong], ...] -> giá trị tại p (thiếu thông số = mặc định)"""
    if not kf:
        return dict(defaults)
    pts = sorted(kf, key=lambda k: float(k[0]))
    vals = [{**defaults, **(k[1] if len(k) > 1 and isinstance(k[1], dict) else {})} for k in pts]
    if p <= float(pts[0][0]):
        return vals[0]
    if p >= float(pts[-1][0]):
        return vals[-1]
    for i in range(1, len(pts)):
        a, b = float(pts[i - 1][0]), float(pts[i][0])
        if p <= b:
            u = (p - a) / (b - a) if b > a else 1.0
            e = cong(pts[i][2] if len(pts[i]) > 2 else "lin", u)
            out = {}
            for k, v0 in vals[i - 1].items():
                v1 = vals[i].get(k, v0)
                out[k] = v0 + (v1 - v0) * e if isinstance(v0, (int, float)) and isinstance(v1, (int, float)) else (v1 if e >= 1 else v0)
            return out
    return vals[-1]


def lop(spec, p, vai):
    """biến đổi của 1 lớp: tx, ty (px), sc, rot, bx, by, op + tâm cx, cy (px)"""
    v = kf_at(spec.get(vai) or [], p, DEF)
    tam = spec.get("tamRa" if vai == "ra" else "tamVao") or [0.5, 0.5]
    return {"tx": v["tx"] * W, "ty": v["ty"] * H, "sc": v["sc"], "rot": v["rot"], "bx": max(0.0, v["bx"]), "by": max(0.0, v["by"]),
            "op": max(0.0, min(1.0, v["op"])), "cx": float(tam[0]) * W, "cy": float(tam[1]) * H}


def mat(spec, p):
    """mặt nạ lớp trên -> None | {"k": "c", x, y, r} | {"k": "p", "pts": "x,y x,y …"} (px)"""
    m = spec.get("mat")
    if not m:
        return None
    hinh = m.get("hinh", "tron")
    v = kf_at(m.get("kf") or [], p, {"x": 0.5, "y": 0.5, "r": 0.0, "w": 0.0, "h": 0.0, "rot": 0.0, "n": 5})
    x, y = v["x"] * W, v["y"] * H
    if hinh == "tron":
        return {"k": "c", "x": round(x, 2), "y": round(y, 2), "r": round(max(0.0, v["r"]) * W, 2)}
    a = math.radians(v["rot"])
    ca, sa = math.cos(a), math.sin(a)
    if hinh in ("chu-nhat", "thoi"):
        hw, hh = max(0.0, v["w"]) * W / 2, max(0.0, v["h"]) * H / 2
        loc = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)] if hinh == "chu-nhat" else [(0, -hh), (hw, 0), (0, hh), (-hw, 0)]
    else:  # sao | da-giac
        n = max(3, int(round(v["n"])))
        r = max(0.0, v["r"]) * W
        if hinh == "sao":
            loc = [((r if i % 2 == 0 else r * 0.45) * math.sin(math.pi * i / n), -(r if i % 2 == 0 else r * 0.45) * math.cos(math.pi * i / n))
                   for i in range(2 * n)]
        else:
            loc = [(r * math.sin(2 * math.pi * i / n), -r * math.cos(2 * math.pi * i / n)) for i in range(n)]
    pts = [(x + px * ca - py * sa, y + px * sa + py * ca) for px, py in loc]
    return {"k": "p", "pts": " ".join(f"{a_:.1f},{b_:.1f}" for a_, b_ in pts)}


def manh(spec, p):
    """chia lớp trên thành dải -> None | [(p_i, x, y, w, h)]"""
    m = spec.get("manh")
    if not m:
        return None
    n = max(2, int(m.get("so", 6)))
    tre = max(0.0, min(0.9, float(m.get("tre", 0.4))))
    doc = (m.get("huong") or "doc") == "doc"
    out = []
    for i in range(n):
        j = n - 1 - i if m.get("dao") else i
        pi = max(0.0, min(1.0, (p - j * tre / (n - 1)) / (1 - tre)))
        if doc:
            w = W / n
            out.append((pi, i * w - 0.5, 0.0, w + 1.0, float(H)))
        else:
            h = H / n
            out.append((pi, 0.0, i * h - 0.5, float(W), h + 1.0))
    return out


def chop(spec, p):
    c = spec.get("chop")
    if not c:
        return None
    v = kf_at(c, p, {"op": 0.0, "mau": "#FFFFFF"})
    return (v.get("mau") or "#FFFFFF", max(0.0, min(1.0, v["op"])))


def _bo_cua(folder):
    """các bộ phong cách dự án đang dùng (phong-cach/<bộ>/noi-<tên>.json = chuyển cảnh học từ video mẫu / AI viết, lưu kèm bộ)"""
    try:
        import phongcach
        return [v for v in dict.fromkeys(phongcach.mix_of(Path(folder)).values()) if v and not v.startswith("_")]
    except Exception:  # noqa
        return []


def cho_tim(folder=None):
    """các file mô tả theo thứ tự ưu tiên: dự án noi/ > dự án _mau/noi/ (học từ video mẫu) > bộ phong cách > noi-mau/"""
    ds = []
    if folder:
        f = Path(folder)
        ds += [(f / "noi", ""), (f / "_mau" / "noi", "")]
        ds += [(ROOT / "phong-cach" / b, "noi-") for b in _bo_cua(f)]
    return ds + [(MAU, "")]


def nap(ten, folder=None):
    for d, tien in cho_tim(folder):
        f = d / f"{tien}{ten}.json"
        if f.exists():
            return json.loads(f.read_text(encoding="utf-8"))
    return None


def ap(plan: dict, folder=None) -> int:
    els = [e for e in plan.get("elements") or [] if isinstance(e, dict)]
    br = [e for e in els if e.get("type") == "broll" and not e.get("hidden")]
    z0 = {id(e): e.get("z") for e in br}  # z gốc (ap() nâng z từng cặp — so cặp sau theo z gốc)
    n = 0
    for e in br:
        k = e.get("noi")
        if not k or e.get("noiVao"):
            continue
        spec = nap(k, folder)
        if not spec:
            print(f"[!] chuyển cảnh '{k}' không có (noi/{k}.json hoặc noi-mau/{k}.json) — bỏ qua", flush=True)
            continue
        s = float(e.get("start", 0))
        z = z0[id(e)]
        prev = [p for p in br if p is not e and abs(float(p.get("end", 0)) - s) < 0.06 and z0[id(p)] == z
                and not p.get("noiRa")]
        if not prev:
            print(f"[!] chuyển cảnh '{k}' ở {s:.2f}s: không có broll liền trước (kết thúc đúng {s:.2f}s, cùng z) — bỏ qua", flush=True)
            continue
        p = prev[0]
        d = max(0.2, min(1.5, float(e.get("noiDur") or spec.get("dur") or 0.5)))
        d = min(d, (float(e["end"]) - s) * 1.6, (s - float(p.get("start", 0))) * 1.6)
        # mốc cửa sổ đúng lưới khung (30 fps) — lệch nửa khung là 2 cảnh hở / chồng nhau khi đang trượt nhanh
        f0, nd = round((s - d / 2) * 30), max(6, round(d * 30))
        t0, d = f0 / 30, nd / 30
        info = {"kieu": k, "t0": round(t0, 5), "d": round(d, 5), "spec": spec}
        p["end"] = round((f0 + nd) / 30, 5)
        p["noiRa"] = info
        e["start"] = round(t0, 5)
        e["noiVao"] = info
        zb = z if isinstance(z, (int, float)) else 10
        if (spec.get("tren") or "vao") == "ra":
            p["z"], e["z"] = max(float(p.get("z") or zb), zb + 0.02), zb + 0.01
        else:
            e["z"] = max(float(e.get("z") or zb), zb + 0.01)
            if float(p.get("z") or zb) >= e["z"]:  # cảnh cũ đã được nâng ở cặp trước -> cảnh mới phải cao hơn nữa
                e["z"] = float(p["z"]) + 0.01
        n += 1
    return n


def main():
    a = sys.argv[1:]
    if not a or a[0] == "ds":  # ds [<dự án>]: cả kiểu riêng của dự án / học từ mẫu / của bộ phong cách
        seen = set()
        for d, tien in cho_tim(a[1] if len(a) > 1 else None):
            for f in sorted(d.glob(f"{tien}*.json")) if d.is_dir() else []:
                if f.name == "phong-cach.json":
                    continue
                k = f.stem[len(tien):]
                if k in seen:
                    continue
                seen.add(k)
                nguon = "mẫu" if d == MAU else d.name if tien else str(d.relative_to(Path(a[1])) if len(a) > 1 else d)
                try:
                    print(f"{k:<16} [{nguon}] {json.loads(f.read_text(encoding='utf-8')).get('mo_ta', '')}")
                except Exception as ex:  # noqa
                    print(f"{k:<16} [lỗi JSON: {ex}]")
        return 0
    if a[0] == "xem" and len(a) > 1:
        s = nap(a[1], a[2] if len(a) > 2 else None)
        print(json.dumps(s, ensure_ascii=False, indent=1) if s else "không có")
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
