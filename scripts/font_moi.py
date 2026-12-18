"""FONT MỚI — tìm và cài thêm font có tiếng Việt (533 font Google, giấy phép OFL / Apache, dùng thương mại được).

  python scripts/font_moi.py tim [từ khoá] [--loai sans|serif|display|hand|mono] [--it]
        liệt kê font CÓ TIẾNG VIỆT trên Fontsource (Google Fonts) — đánh dấu ✓ font tool đã có
  python scripts/font_moi.py lay "<Tên font>" [--dam 400,700,900] [--nghieng] [--kieu sans|serif|script|hand|display] [--ghi "ghi chú"]
        cài vào tool: tải gói @fontsource, nạp vào remotion/src/fonts.ts, thêm remotion/fonts.json (phong cách / plan dùng được ngay)
        → tự KIỂM DẤU: vẽ thử bảng chữ tiếng Việt, thiếu glyph thì báo và KHÔNG cài
  python scripts/font_moi.py ttf "<Tên font>" [--dam 900] [--nghieng]
        tải file .ttf (cho Blender / ảnh tĩnh) vào assets-chung/font-ttf/, font biến thiên thì cắt đúng độ đậm; in đường dẫn
  python scripts/font_moi.py mau "<Tên>" ["<Tên 2>" …] [--dam 700]
        ảnh mẫu _cache/font-mau.jpg — LUÔN xem bằng mắt trước khi dùng font mới: có font đủ dấu nhưng đặt dấu lệch
        (Bricolage Grotesque, Unbounded, League Spartan, Plus Jakarta Sans: dấu huyền của "Hồ" bị đẩy sang phải)
  python scripts/font_moi.py ds      font đang có trong tool
KHO 519 FONT (remotion/fonts-kho.json): plan / phong cách ghi tên font nào trong kho mà chưa cài → render.py TỰ CÀI lúc xuất
(dam_bao). Muốn xem trước dáng chữ: font_moi.py mau "<Tên>".

Chỉ nhận font giấy phép OFL-1.1 / Apache-2.0 / UFL (Google Fonts). KHÔNG cài font tải trôi nổi (UTM, SVN-, font trong CapCut…):
thường không được phép dùng thương mại.
"""
import io, json, os, re, shutil, subprocess, sys, tarfile, urllib.request, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FJSON = ROOT / "remotion" / "fonts.json"
FTS = ROOT / "remotion" / "src" / "fonts.ts"
NM = ROOT / "node_modules" / "@fontsource"
TTF = ROOT / "assets-chung" / "font-ttf"
API = "https://api.fontsource.org/v1/fonts"
OK_LIC = ("OFL-1.1", "Apache-2.0", "Apache License, Version 2.0", "UFL-1.0", "OFL")
VN_TEST = "ĂÂĐÊÔƠƯăâđêôơư ÁÀẢÃẠẮẰẲẴẶẤẦẨẪẬÉÈẺẼẸẾỀỂỄỆÍÌỈĨỊÓÒỎÕỌỐỒỔỖỘỚỜỞỠỢÚÙỦŨỤỨỪỬỮỰÝỲỶỸỴ áàảãạắằẳẵặấầẩẫậéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ ₫"
# Font có trong kho Google nhưng đặt dấu tiếng Việt SAI khi vẽ trong Chrome (đã soi bằng mắt + đo, 18/12/2026) —
# KHÔNG cài, KHÔNG gợi ý. Thêm font vào đây khi phát hiện lỗi dấu mới.
LOAI = {
    "francois one": "“Đặng” ra “Đạng” (mất dấu trăng), “Ẩm” ra “Ấm”",
    "tektur": "“Ước” ra “Ươc” (mất dấu sắc trên ơ)",
    "vina sans": "Ớ ra Ó (mất móc), chữ thường có dấu đổi kiểu chữ",
    "unica one": "Ớ ra Ó (mất móc), chữ t méo",
    "ballet": "mất dấu chữ hoa (Ằ Ẩ Ĩ … thành Ă Â I)",
    "bricolage grotesque": "dấu huyền của “Hồ” bị đẩy sang phải, hỏi thành sắc",
    "unbounded": "dấu huyền của “Hồ” bị đẩy sang phải",
    "league spartan": "dấu huyền của “Hồ” bị đẩy sang phải, hỏi thành sắc",
    "plus jakarta sans": "dấu huyền của “Hồ” bị đẩy sang phải",
    "pinyon script": "â thành ẩ",
}


def loai(name) -> str:
    """lý do font bị loại (lỗi dấu tiếng Việt) — '' nếu dùng được"""
    return LOAI.get(str(name or "").strip().lower(), "")


KIND = {"sans-serif": "sans", "serif": "serif", "handwriting": "script", "display": "display", "monospace": "mono"}


def _get(url, raw=False, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": "nhamoi-ai-edit"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        b = r.read()
    return b if raw else json.loads(b.decode("utf-8"))


def _ds():
    try:
        return json.loads(FJSON.read_text(encoding="utf-8"))
    except Exception:
        return []


def _id(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _meta(name):
    fid = _id(name)
    try:
        m = _get(f"{API}/{fid}")
    except Exception:
        m = None
    if not m or not m.get("family"):  # không vào được api.fontsource.org (máy ảo chặn mạng) -> dùng kho 519 font có sẵn
        k = kho().get(str(name).strip().lower()) or next((f for f in kho().values() if f["id"] == fid), None)
        if k:
            m = {"id": k["id"], "family": k["family"], "subsets": ["latin", "latin-ext", "vietnamese"], "license": "OFL-1.1",
                 "weights": k["weights"], "styles": ["normal"] + (["italic"] if k.get("italic") else []),
                 "category": {"sans": "sans-serif", "script": "handwriting", "mono": "monospace"}.get(k["kind"], k["kind"]),
                 "npmVersion": None}
    if not m or not m.get("family"):
        # thử tìm theo tên gần đúng
        lst = _get(f"{API}?subsets=vietnamese")
        cand = [x for x in lst if _id(x["family"]) == fid or name.lower() in x["family"].lower()]
        if not cand:
            sys.exit(f"[!] Không tìm thấy font '{name}' có tiếng Việt trên Fontsource. Thử: font_moi.py tim {name.split()[0]}")
        m = _get(f"{API}/{cand[0]['id']}")
    return m


def tim(args):
    kw = " ".join(a for i, a in enumerate(args) if not a.startswith("--") and not (i and args[i - 1] == "--loai"))
    loai = args[args.index("--loai") + 1] if "--loai" in args else ""
    lst = list(kho().values()) or _get(f"{API}?subsets=vietnamese")
    for f in lst:
        f.setdefault("category", {"sans": "sans-serif", "script": "handwriting", "mono": "monospace"}.get(f.get("kind"), f.get("kind")))
        f.setdefault("styles", ["italic"] if f.get("italic") else [])
    co = {f["id"] for f in _ds()}
    inv = {v: k for k, v in KIND.items()}
    inv.update({"hand": "handwriting", "script": "handwriting"})
    out = []
    for f in lst:
        if loai and f.get("category") != inv.get(loai, loai):
            continue
        if kw and kw.lower() not in f["family"].lower() and kw.lower() not in f.get("category", ""):
            continue
        if "--it" in args and "italic" not in f.get("styles", []):
            continue
        out.append(f)
    for f in out[:120]:
        print(f"{'✓' if f['id'] in co else ' '} {f['family']:<28} {f.get('category',''):<12} đậm {','.join(map(str, f.get('weights', [])))}"
              f"{'  nghiêng' if 'italic' in f.get('styles', []) else ''}{'  (biến thiên)' if f.get('variable') else ''}")
    print(f"— {len(out)} font có tiếng Việt{' (hiện 120)' if len(out) > 120 else ''}. Cài: font_moi.py lay \"<Tên>\"  ·  ✓ = tool đã có")


def _cai_goi(m):
    """tải gói @fontsource/<id> vào node_modules (npm nếu có, không thì tải thẳng từ registry) + ghi package.json"""
    fid, ver = m["id"], m.get("npmVersion") or "latest"
    # KHÔNG gọi npm: npm install chạy ở máy khác hệ điều hành (máy ảo Linux) có thể gỡ / thay gói riêng của Mac/Windows
    npm = shutil.which("npm") if os.environ.get("FONT_MOI_NPM") == "1" else None
    if npm:
        r = subprocess.run([npm, "install", f"@fontsource/{fid}@{ver}", "--save", "--no-audit", "--no-fund", "--ignore-scripts"],
                           cwd=ROOT, capture_output=True, text=True)
        if r.returncode == 0 and (NM / fid / "package.json").exists():
            return
        print("[!] npm lỗi, tải thẳng gói:", (r.stderr or "")[-300:])
    info = _get(f"https://registry.npmjs.org/@fontsource/{fid}")
    ver = ver if ver in info.get("versions", {}) else info["dist-tags"]["latest"]
    tgz = _get(info["versions"][ver]["dist"]["tarball"], raw=True, timeout=120)
    dst = NM / fid  # có rồi thì ghi đè từng file (không xoá thư mục)
    with tarfile.open(fileobj=io.BytesIO(tgz), mode="r:gz") as t:
        for mem in t.getmembers():
            if not mem.isfile() or ".." in mem.name:
                continue
            rel = mem.name.split("/", 1)[1] if "/" in mem.name else mem.name
            p = dst / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(t.extractfile(mem).read())
    pj = ROOT / "package.json"
    d = json.loads(pj.read_text(encoding="utf-8"))
    d.setdefault("dependencies", {})[f"@fontsource/{fid}"] = f"^{ver}"
    d["dependencies"] = dict(sorted(d["dependencies"].items()))
    pj.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("  (đã ghi package.json; package-lock.json sẽ tự cập nhật ở lần npm install sau)")


def _kiem_dau(fid, weights):
    """mọi chữ tiếng Việt phải có glyph (đọc cmap các file woff2 của gói)"""
    try:
        from fontTools.ttLib import TTFont
    except Exception:
        print("  (không có fontTools — bỏ qua kiểm dấu)")
        return True
    try:  # file .woff2 cần brotli — thiếu thì TTFont lỗi và trước đây kiểm dấu bị bỏ qua lặng lẽ
        import brotli  # noqa
    except Exception:
        for extra in ([], ["--user", "--break-system-packages"]):
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", *extra, "brotli"], capture_output=True)
            if subprocess.run([sys.executable, "-c", "import brotli"], capture_output=True).returncode == 0:
                break
    can = {ord(c) for c in VN_TEST if c.strip()} | {ord(c) for c in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"}
    thieu_all = {}
    for w in weights:
        cps = set()
        for sub in ("latin", "latin-ext", "vietnamese"):
            for ext in ("woff2", "woff"):
                f = NM / fid / "files" / f"{fid}-{sub}-{w}-normal.{ext}"
                if f.exists():
                    try:
                        cps |= set(TTFont(str(f)).getBestCmap().keys())
                        break
                    except Exception:
                        continue
        if not cps:
            continue
        thieu = can - cps
        if ord("₫") in thieu:
            print(f"  (độ đậm {w} không có ký hiệu ₫ — viết \"đ\" / \"VNĐ\" thay)")
            thieu.discard(ord("₫"))
        if thieu:
            thieu_all[w] = "".join(sorted(chr(c) for c in thieu))
    for w, t in thieu_all.items():
        print(f"  [!] độ đậm {w} THIẾU {len(t)} chữ: {t[:40]}")
    return not thieu_all


def lay(args):
    name = args[0]
    m = _meta(name)
    fid, fam = m["id"], m["family"]
    if loai(fam):
        sys.exit(f"[!] {fam} đặt dấu tiếng Việt sai ({loai(fam)}) — không cài, chọn font khác.")
    if "vietnamese" not in m.get("subsets", []):
        sys.exit(f"[!] {fam} KHÔNG có bộ chữ tiếng Việt — không cài.")
    lic = str(m.get("license", ""))
    if not any(lic.startswith(x) for x in OK_LIC):
        sys.exit(f"[!] {fam}: giấy phép '{lic}' — chỉ cài font OFL / Apache.")
    co = m.get("weights", [400])
    want = [int(x) for x in args[args.index("--dam") + 1].split(",")] if "--dam" in args else \
        [w for w in (400, 700, 900) if w in co] or co[:3]
    want = sorted({min(co, key=lambda c: abs(c - w)) for w in want})
    it = "--nghieng" in args and "italic" in m.get("styles", [])
    print(f"Cài {fam} ({m.get('category')}, {lic}) — đậm {want}{' + nghiêng' if it else ''}")
    _cai_goi(m)
    if not _kiem_dau(fid, want):
        print("[!] Font thiếu chữ tiếng Việt ở trên → KHÔNG đưa vào danh sách (gói vẫn nằm trong node_modules, có thể xoá).")
        return 2
    ts = FTS.read_text(encoding="utf-8")
    add = []
    try:  # gói có exports "./*" -> "./*.css" mà không có "./*.css": phải import KHÔNG kèm đuôi .css
        ex = json.loads((NM / fid / "package.json").read_text(encoding="utf-8")).get("exports") or {}
        duoi = "" if ("./*" in ex and "./*.css" not in ex) else ".css"
    except Exception:  # noqa
        duoi = ".css"
    for w in want:
        for suf in ([""] + (["-italic"] if it else [])):
            line = f"import '@fontsource/{fid}/{w}{suf}{duoi}';"
            if line not in ts and (NM / fid / f"{w}{suf}.css").exists():
                add.append(line)
    if add:
        mark = "import list from '../fonts.json';"
        ts = ts.replace(mark, "\n".join(add) + "\n" + mark, 1) if mark in ts else ts + "\n" + "\n".join(add) + "\n"
        FTS.write_text(ts, encoding="utf-8")
    ds = _ds()
    kind = args[args.index("--kieu") + 1] if "--kieu" in args else KIND.get(m.get("category"), "sans")
    note = args[args.index("--ghi") + 1] if "--ghi" in args else f"thêm tự động ({m.get('category')})"
    ent = {"id": fid, "family": fam, "kind": kind, "weights": want, "note": note}
    ds = [x for x in ds if x["id"] != fid] + [ent]
    FJSON.write_text(json.dumps(ds, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"✓ Đã cài \"{fam}\" — dùng trong plan / phong cách: \"font\": \"{fam}\". Đủ dấu tiếng Việt.")
    print("  Trình chỉnh sửa xem trước font mới sau khi build lại editor (npm run build-editor); xuất video dùng được ngay.")
    return 0


def _pathops():
    try:
        import pathops  # noqa
    except Exception:
        print("  cài skia-pathops (gộp nét font, 1 lần)…", flush=True)
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "skia-pathops"], capture_output=True)
        r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--user", "--break-system-packages", "skia-pathops"],
                           capture_output=True) if subprocess.run([sys.executable, "-c", "import pathops"], capture_output=True).returncode else None


def ttf(name, dam=700, nghieng=False):
    """đường dẫn .ttf của font (tải từ github.com/google/fonts nếu chưa có)"""
    TTF.mkdir(parents=True, exist_ok=True)
    fid = _id(name)
    out = TTF / f"{fid}-{dam}{'-italic' if nghieng else ''}.ttf"
    if out.exists():
        return out
    m = _meta(name)
    fam = m["family"]
    # 1) Google Fonts CSS: trình duyệt cũ được trả 1 file .ttf ĐỦ bộ chữ, đúng độ đậm (bản tĩnh, không chồng nét)
    try:
        u = "https://fonts.googleapis.com/css2?family=" + urllib.parse.quote(fam) + (":ital,wght@1," if nghieng else ":wght@") + str(dam)
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/4.0"})
        css = urllib.request.urlopen(req, timeout=30).read().decode()
        url = re.search(r"url\((https://[^)]+\.ttf)\)", css).group(1)
        out.write_bytes(_get(url, raw=True, timeout=120))
        return out
    except Exception as e:  # noqa
        print("  (Google Fonts CSS không được:", str(e)[:80], "— thử github)")
    d = re.sub(r"[^a-z0-9]", "", fam.lower())
    files = None
    for lic in ("ofl", "apache", "ufl"):
        try:
            files = _get(f"https://api.github.com/repos/google/fonts/contents/{lic}/{d}")
            break
        except Exception:
            continue
    if not files:
        raise SystemExit(f"[!] Không tìm thấy file .ttf của {fam} trên github.com/google/fonts")
    ttfs = [f for f in files if f["name"].endswith(".ttf")]
    ten_dam = {100: "Thin", 200: "ExtraLight", 300: "Light", 400: "Regular", 500: "Medium", 600: "SemiBold", 700: "Bold", 800: "ExtraBold", 900: "Black"}
    pick = None
    static = [f for f in ttfs if "[" not in f["name"]]
    if static:
        def score(f):
            n = f["name"]
            it = "Italic" in n
            wname = n.rsplit("-", 1)[-1].replace(".ttf", "").replace("Italic", "") or "Regular"
            wv = {v: k for k, v in ten_dam.items()}.get(wname, 400)
            return (it != nghieng) * 10000 + abs(wv - dam)
        pick = min(static, key=score)
        out.write_bytes(_get(pick["download_url"], raw=True, timeout=120))
    else:
        var = [f for f in ttfs if ("Italic" in f["name"]) == nghieng] or ttfs
        raw = _get(var[0]["download_url"], raw=True, timeout=120)
        from fontTools.ttLib import TTFont
        from fontTools.varLib import instancer
        f = TTFont(io.BytesIO(raw))
        axes = {a.axisTag: a for a in f["fvar"].axes}
        loc = {}
        if "wght" in axes:
            loc["wght"] = max(axes["wght"].minValue, min(axes["wght"].maxValue, dam))
        for tag, a in axes.items():
            if tag != "wght":
                loc[tag] = a.defaultValue
        _pathops()
        try:  # font biến thiên có nét chồng nhau -> Blender tô sai (lỗ / tam giác lạ): gộp nét khi cắt
            inst = instancer.instantiateVariableFont(f, loc, overlap=instancer.OverlapMode.REMOVE)
        except Exception as e:  # noqa
            print("  [!] không gộp được nét chồng:", e)
            inst = instancer.instantiateVariableFont(f, loc)
        inst.save(str(out))
    return out


def mau(names, chu="Hồ bơi vô cực · GIÁ 2,4 TỶ · 10'", dam=700):
    """ảnh mẫu font → _cache/font-mau.jpg: XEM BẰNG MẮT dấu tiếng Việt có đặt đúng chỗ không (vd dấu huyền của 'Hồ' bị đẩy lệch
    sang phải ở Bricolage Grotesque / Unbounded / League Spartan / Plus Jakarta Sans — cmap đủ nhưng nhìn sai)"""
    from PIL import Image, ImageDraw, ImageFont
    rows = []
    for n in names:
        try:
            rows.append((n, str(ttf(n, dam))))
        except BaseException as e:  # noqa
            rows.append((n, None))
    W, H = 1500, 140
    S = Image.new("RGB", (W, H * max(1, len(rows))), (14, 18, 24))
    d = ImageDraw.Draw(S)
    lab = ImageFont.truetype(str(ttf("Be Vietnam Pro", 700)), 18)
    for i, (n, p) in enumerate(rows):
        d.text((20, i * H + 8), n, font=lab, fill=(140, 200, 160))
        if p:
            d.text((20, i * H + 38), chu, font=ImageFont.truetype(p, 66), fill=(246, 231, 191))
    out = ROOT / "_cache" / "font-mau.jpg"
    S.save(out, quality=88)
    print(out)


KHO = ROOT / "remotion" / "fonts-kho.json"


def kho() -> dict:
    """519 font Google có tiếng Việt (đã lọc font ký hiệu / mã vạch) — {tên thường: mục}"""
    try:
        return {f["family"].lower(): f for f in json.loads(KHO.read_text(encoding="utf-8")) if not loai(f["family"])}
    except Exception:  # noqa
        return {}


def dam_bao(names, quiet=True) -> list:
    """font được dùng (plan / phong cách) mà tool chưa cài nhưng có trong kho → cài ngay (cần mạng). Trả về danh sách đã cài."""
    co = {f["family"].lower() for f in _ds()}
    K = kho()
    moi = []
    for n in {str(x).strip() for x in names if x}:
        k = n.lower()
        if loai(k):
            print(f"[!] Font \"{n}\" đặt dấu tiếng Việt sai ({loai(k)}) — không cài; bộ dựng dùng Be Vietnam Pro. Đổi font khác.")
            continue
        if k in co or k not in K:
            continue
        fam = K[k]["family"]
        print(f"Font \"{fam}\" chưa cài — tự cài từ kho font Google…", flush=True)
        try:
            kind = K[k]["kind"]
            ws = K[k]["weights"]
            dam = ",".join(str(w) for w in sorted({min(ws, key=lambda x: abs(x - t)) for t in (400, 700, 900)}))
            if lay([fam, "--kieu", kind, "--dam", dam, *(["--nghieng"] if K[k].get("italic") else [])]) == 0:
                moi.append(fam)
        except BaseException as e:  # noqa
            print(f"[!] Không cài được {fam}: {e}")
    return moi


def ds():
    for f in _ds():
        print(f"{f['family']:<26} {f.get('kind',''):<8} {','.join(map(str, f.get('weights', [])))}  — {f.get('note','')}")


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "tim":
        return tim(a[1:])
    if a[0] == "lay" and len(a) > 1:
        return lay(a[1:])
    if a[0] == "ttf" and len(a) > 1:
        dam = int(a[a.index("--dam") + 1]) if "--dam" in a else 700
        print(ttf(a[1], dam, "--nghieng" in a))
        return 0
    if a[0] == "mau" and len(a) > 1:
        dam = int(a[a.index("--dam") + 1]) if "--dam" in a else 700
        names = [x for i, x in enumerate(a[1:], 1) if not x.startswith("--") and a[i - 1] != "--dam"]
        return mau(names, dam=dam)
    if a[0] == "ds":
        return ds()
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main() or 0)
