"""XEM CẢNH — ảnh tổng hợp có mốc giờ để AI XEM HẾT nội dung trước khi dựng (mức chủ động 4–5, huong-dan/muc-chu-dong.md).
  python scripts/xem_canh.py "<dự án>" [--moi 2] [--tu 0 --den 60] [--video <file>] [--cot 6 --hang 5]
--moi = mấy giây 1 khung (mặc định 2; mức 5: 1; cảnh đắt: 0.2). Video mặc định: _work/ghep.mp4 (đã prepare) → final.mp4 → video lớn nhất.
→ _work/xem-canh/trang-01.jpg, trang-02.jpg… (mỗi trang cot×hang khung, mốc giờ vàng = giây trong video đó). Mở XEM từng trang."""
import json
import subprocess
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

sys.path.insert(0, str(Path(__file__).resolve().parent))
from muc import folder  # noqa: E402

VEXT = {".mp4", ".mov", ".m4v", ".mkv", ".webm"}


def opt(name, d=None):
    a = sys.argv
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else d


def dur(p: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(p)], capture_output=True, text=True)
    return float(json.loads(r.stdout or "{}").get("format", {}).get("duration") or 0)


def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
        sys.exit(__doc__)
    f = folder(sys.argv[1])
    v = opt("--video")
    if v:
        v = Path(v) if Path(v).is_absolute() else f / v
    else:
        cands = [f / "_work" / "ghep.mp4", f / "final.mp4"]
        v = next((c for c in cands if c.exists()), None) or max((x for x in f.iterdir() if x.suffix.lower() in VEXT),
                                                             key=lambda x: x.stat().st_size, default=None)
    if not v or not v.exists():
        sys.exit("Không thấy video để xem")
    moi = float(opt("--moi", 2))
    D = dur(v)
    t0, t1 = float(opt("--tu", 0)), min(float(opt("--den", D)), D)
    cot, hang = int(opt("--cot", 6)), int(opt("--hang", 5))
    n = cot * hang
    out = f / "_work" / "xem-canh"
    out.mkdir(parents=True, exist_ok=True)
    times = []
    t = t0
    while t < t1 - 0.01:
        times.append(round(t, 2))
        t += moi
    pages = [times[i:i + n] for i in range(0, len(times), n)]
    for k, ts in enumerate(pages, 1):
        # đoạn [mốc đầu, mốc cuối + moi]; -copyts để mốc giờ in ra = giây thật trong video
        a, b = ts[0], ts[-1] + moi
        vf = (f"fps=1/{moi},scale=320:-2,drawtext=text='%{{pts\\:hms}}':x=6:y=6:fontsize=20:fontcolor=yellow:box=1:boxcolor=black@0.7,"
              f"tile={cot}x{hang}:padding=4:color=black")
        p = out / f"trang-{k:02d}.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-copyts", "-i", str(v), "-vf", vf,
                        "-frames:v", "1", "-q:v", "4", str(p)], check=True)
        print(f"{p}  ({ts[0]:.1f}–{ts[-1]:.1f} s, {len(ts)} khung)")
    print(f"{len(pages)} trang · {len(times)} khung · {v.name} · mỗi {moi:g} s — MỞ XEM HẾT rồi ghi _work/so-canh.md")


if __name__ == "__main__":
    main()
