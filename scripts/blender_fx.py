"""HIỆU ỨNG BLENDER — dựng lớp hiệu ứng 3D / vật lý / hạt bằng Blender rồi đè lên video (khối `blenderFx`).

  python scripts/blender_fx.py ds                         danh sách hiệu ứng (blender-fx/*.py)
  python scripts/blender_fx.py xem <hiệu ứng>             thông số data của hiệu ứng
  python scripts/blender_fx.py may                        Blender đã cài chưa, ở đâu
  python scripts/blender_fx.py cai                        tải + cài Blender 4.5 LTS (Mac: vào _cache/blender, ~400MB, 1 lần)
  python scripts/blender_fx.py thu "<folder>" <hiệu ứng> --ten <tên> --giay <s> [--data '{…}'] [--moc 0.5,1.5,2.5]
        dựng THỬ vài khung (nửa cỡ) → fx/<tên>/_thu.jpg (đặt trên nền giả) để xem trước khi dựng thật
  python scripts/blender_fx.py dung "<folder>" <hiệu ứng> --ten <tên> --giay <s> [--data '{…}'] [--nhap] [--seed N]
        dựng đủ khung → <folder>/fx/<tên>/0001.webp… + fx.json. Rồi thêm vào plan.json:
        {"type": "blenderFx", "start": 3, "end": 6, "fx": "fx/<tên>", "z": 35}   (hạt sáng: "blend": "screen")

Việc nặng → chạy qua giao diện: python scripts/nho_may.py blender "<folder>" dung|thu <hiệu ứng> --ten … (cai: nho_may.py blender "<folder>" cai)
Font chữ cho hiệu ứng: data.font = tên font Google có tiếng Việt (mặc định Be Vietnam Pro), data.dam = độ đậm (mặc định 900)
— tự tải .ttf (scripts/font_moi.py ttf). Viết hiệu ứng MỚI: blender-fx/HUONG-DAN.md.
"""
import json, os, platform, re, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
FXDIR = ROOT / "blender-fx"
CACHE = ROOT / "_cache" / "blender"
VER, VER_MM = "4.5.9", "4.5"
FPS = 30


def tim_blender():
    cands = [os.environ.get("BLENDER", "")]
    if sys.platform == "darwin":
        cands += [CACHE / "Blender.app/Contents/MacOS/Blender", "/Applications/Blender.app/Contents/MacOS/Blender",
                  Path.home() / "Applications/Blender.app/Contents/MacOS/Blender"]
    elif os.name == "nt":
        cands += [*sorted(CACHE.glob("blender-*/blender.exe"), reverse=True),
                  *sorted(Path(os.environ.get("ProgramFiles", r"C:\Program Files")).glob("Blender Foundation/Blender*/blender.exe"), reverse=True)]
    else:
        cands += [*sorted(CACHE.glob("blender-*/blender"), reverse=True)]
    cands.append(shutil.which("blender") or "")
    for c in cands:
        if c and Path(c).exists():
            return str(c)
    return None


def cai():
    if tim_blender():
        print("Blender đã có:", tim_blender())
        return 0
    CACHE.mkdir(parents=True, exist_ok=True)
    base = f"https://download.blender.org/release/Blender{VER_MM}/"
    m = platform.machine().lower()
    if sys.platform == "darwin":
        fn = f"blender-{VER}-macos-{'arm64' if m in ('arm64', 'aarch64') else 'x64'}.dmg"
    elif os.name == "nt":
        fn = f"blender-{VER}-windows-x64.zip"
    elif m in ("x86_64", "amd64"):
        fn = f"blender-{VER}-linux-x64.tar.xz"
    else:
        sys.exit("[!] Blender không có bản cho máy Linux ARM — dựng hiệu ứng trên máy thật (Mac/Windows) qua nho_may.")
    dst = CACHE / fn
    if not dst.exists() or dst.stat().st_size < 50_000_000:
        print(f"Tải {fn} từ blender.org (~350–450MB, 1 lần)…", flush=True)
        tmp = dst.with_suffix(".tai")
        with urllib.request.urlopen(base + fn, timeout=60) as r, open(tmp, "wb") as f:
            tong, da, t0 = int(r.headers.get("Content-Length") or 0), 0, time.time()
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                f.write(b)
                da += len(b)
                if time.time() - t0 > 5:
                    t0 = time.time()
                    print(f"  {da >> 20}/{tong >> 20} MB", flush=True)
        tmp.replace(dst)
    print("Giải nén / cài…", flush=True)
    if fn.endswith(".dmg"):
        mnt = CACHE / "_mnt"
        mnt.mkdir(exist_ok=True)
        subprocess.run(["hdiutil", "attach", "-nobrowse", "-readonly", "-mountpoint", str(mnt), str(dst)], check=True)
        try:
            if (CACHE / "Blender.app").exists():
                shutil.rmtree(CACHE / "Blender.app")
            subprocess.run(["ditto", str(mnt / "Blender.app"), str(CACHE / "Blender.app")], check=True)
        finally:
            subprocess.run(["hdiutil", "detach", str(mnt), "-force"])
        subprocess.run(["xattr", "-dr", "com.apple.quarantine", str(CACHE / "Blender.app")])
    elif fn.endswith(".zip"):
        import zipfile
        zipfile.ZipFile(dst).extractall(CACHE)
    else:
        subprocess.run(["tar", "xf", str(dst), "-C", str(CACHE)], check=True)
    dst.unlink(missing_ok=True)
    b = tim_blender()
    if not b:
        sys.exit("[!] Cài xong nhưng không thấy Blender")
    r = subprocess.run([b, "-b", "--factory-startup", "--version"], capture_output=True, text=True)
    print("✓ Đã cài:", (r.stdout or "").splitlines()[0] if r.stdout else b)
    return 0


def _doc(fx):
    p = FXDIR / f"{fx}.py"
    if not p.exists():
        sys.exit(f"[!] Không có hiệu ứng '{fx}'. Xem: blender_fx.py ds")
    m = re.match(r'\s*"""(.*?)"""', p.read_text(encoding="utf-8"), re.S)
    return (m.group(1).strip() if m else "")


def ds():
    for p in sorted(FXDIR.glob("*.py")):
        if p.name.startswith("_"):
            continue
        print(f"{p.stem:<14} {_doc(p.stem).splitlines()[0]}")
    print("\nThông số: blender_fx.py xem <tên>. Viết hiệu ứng mới: blender-fx/HUONG-DAN.md")


def _font(data):
    import font_moi
    ten = data.get("font") or "Be Vietnam Pro"
    try:
        return str(font_moi.ttf(ten, int(data.get("dam", 900)), bool(data.get("nghieng"))))
    except BaseException as e:  # noqa
        print(f"[!] Không lấy được font {ten}: {e} — dùng Be Vietnam Pro")
        return str(font_moi.ttf("Be Vietnam Pro", 900))


def _arg(a, k, d=None):
    return a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d


def dung(folder, fx, a, thu=False):
    b = tim_blender()
    if not b:
        sys.exit("[!] Chưa có Blender. Cài: python scripts/nho_may.py blender \"<folder>\" cai")
    folder = Path(folder)
    ten = _arg(a, "--ten") or fx
    giay = float(_arg(a, "--giay", 3))
    data = json.loads(_arg(a, "--data", "{}"))
    _doc(fx)
    import khung
    W, H = khung.FORMATS.get(khung.get(str(folder)), (1080, 1920))
    out = folder / "fx" / ten
    out.mkdir(parents=True, exist_ok=True)
    N = max(1, round(giay * FPS))
    J = {"fx": fx, "w": W, "h": H, "fps": FPS, "frames": N, "data": data, "seed": int(_arg(a, "--seed", 7)),
         "font": _font(data), "fmt": "WEBP", "quality": 90, "samples": 32, "scale": 100}
    if "--nhap" in a:
        J.update(samples=12, scale=50)
    if thu:
        moc = [float(x) for x in (_arg(a, "--moc") or ",".join(str(round(giay * k, 2)) for k in (0.15, 0.4, 0.65, 0.9))).split(",")]
        J.update(out=str(out / "_thu"), fmt="PNG", samples=12, scale=50, frames_only=[max(1, min(N, 1 + round(t * FPS))) for t in moc])
        shutil.rmtree(out / "_thu", ignore_errors=True)
    else:
        J["out"] = str(out)
        for f in out.glob("[0-9][0-9][0-9][0-9].*"):
            f.unlink()
    jp = out / ("_job-thu.json" if thu else "_job.json")
    jp.write_text(json.dumps(J, ensure_ascii=False, indent=1), encoding="utf-8")
    t0 = time.time()
    print(f"Blender dựng '{fx}' → fx/{ten} ({N} khung{', THỬ ' + str(len(J['frames_only'])) + ' khung' if thu else ''})…", flush=True)
    p = subprocess.Popen([b, "-b", "--factory-startup", "-P", str(FXDIR / f"{fx}.py"), "--", str(jp)],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    loi, last = [], 0
    for line in p.stdout:
        if line.startswith("KHUNG "):
            if time.time() - last > 4:
                last = time.time()
                print("  " + line.strip(), flush=True)
        elif "Error" in line or "Traceback" in line or loi:
            if "EGL" not in line:
                loi.append(line.rstrip())
    p.wait()
    ra = list((out / "_thu" if thu else out).glob("[0-9][0-9][0-9][0-9].*"))
    if p.returncode or not ra:
        print("\n".join(loi[-25:]))
        sys.exit(f"[!] Blender lỗi (mã {p.returncode})")
    if loi:
        print("[cảnh báo Blender]\n" + "\n".join(loi[-8:]))
    dt = time.time() - t0
    if thu:
        _to_sheet(out / "_thu", out / "_thu.jpg", screen=bool(J.get("screen") or fx in ("hat-vang",)))
        print(f"✓ Ảnh thử: fx/{ten}/_thu.jpg ({dt:.0f}s) — xem rồi chỉnh data / dựng thật bằng 'dung'")
        return 0
    ext = "webp"
    n = len(list(out.glob(f"[0-9][0-9][0-9][0-9].{ext}")))
    meta = {"fx": fx, "fps": FPS, "frames": n, "w": W, "h": H, "ext": ext, "screen": fx in ("hat-vang",) or bool(data.get("screen")),
            "data": data, "giay": giay, "luc": time.strftime("%Y-%m-%d %H:%M")}
    (out / "fx.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"✓ Xong {n} khung trong {dt:.0f}s ({dt / max(n, 1):.2f}s/khung). Thêm vào plan.json:")
    print(json.dumps({"type": "blenderFx", "start": 0, "end": round(giay, 2), "fx": f"fx/{ten}", "z": 35,
                      **({"blend": "screen"} if meta["screen"] else {})}, ensure_ascii=False))
    return 0


def _to_sheet(d, dst, screen=False):
    try:
        from PIL import Image
    except Exception:
        return
    fs = sorted(d.glob("*.png"))
    if not fs:
        return
    ims = [Image.open(f).convert("RGBA") for f in fs]
    w, h = ims[0].size
    if screen:
        base = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    else:  # nền giả: dải màu như cảnh quay để thấy rõ phần trong suốt
        g = Image.linear_gradient("L").resize((w, h))
        base = Image.merge("RGB", (g.point(lambda v: 40 + v // 2), g.point(lambda v: 60 + v // 3), g.point(lambda v: 80 + v // 4))).convert("RGBA")
    S = Image.new("RGB", (w * len(ims) + 8 * (len(ims) - 1), h), (255, 255, 255))
    for i, im in enumerate(ims):
        bb = base.copy()
        bb.alpha_composite(im)
        S.paste(bb.convert("RGB"), (i * (w + 8), 0))
    S.save(dst, quality=85)


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    c = a[0]
    if c == "ds":
        return ds()
    if c == "xem" and len(a) > 1:
        print(_doc(a[1]))
        return 0
    if c == "may":
        b = tim_blender()
        print(f"Blender: {b}" if b else "Chưa có Blender — cài: python scripts/nho_may.py blender \"<folder>\" cai")
        return 0
    if c == "cai":
        return cai()
    if c in ("dung", "thu") and len(a) >= 3:
        return dung(a[1], a[2], a[3:], thu=(c == "thu"))
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main() or 0)
