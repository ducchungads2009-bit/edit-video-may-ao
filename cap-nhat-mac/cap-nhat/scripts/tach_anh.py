"""TÁCH NGƯỜI TỪ 1 KHUNG HÌNH (mọi tỉ lệ khung, cả 16:9) — nguyên liệu để tự chế dừng hình, chữ sau người, cắt dán…
(huong-dan/muc-chu-dong.md mục 4). Dùng mô hình RVM trong models/ (render tự tải khi tách người lần đầu).
  python scripts/tach_anh.py "<dự án>" <giây> [--video <file>] [--ten <tên>]
Video mặc định: _work/ghep.mp4 → video lớn nhất. → _work/tach/<tên>/: goc.jpg (khung gốc đủ cỡ), alpha.png (mặt nạ người 0–255),
nguoi.png (RGBA), xem.jpg (xem nhanh: ngoài người tối đi). Chọn nhân vật chính / loại người phía trước là việc của bạn (OpenCV)."""
import subprocess
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

sys.path.insert(0, str(Path(__file__).resolve().parent))
from muc import folder, ROOT  # noqa: E402

MODEL = ROOT / "models" / "rvm_mobilenetv3_fp32.onnx"


def opt(name, d=None):
    a = sys.argv
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else d


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    import cv2
    import numpy as np
    f = folder(sys.argv[1])
    t = float(sys.argv[2])
    v = opt("--video")
    v = (Path(v) if Path(v).is_absolute() else f / v) if v else (f / "_work" / "ghep.mp4" if (f / "_work" / "ghep.mp4").exists() else
                                                                 max((x for x in f.iterdir() if x.suffix.lower() in {".mp4", ".mov", ".m4v", ".mkv", ".webm"}),
                                                                     key=lambda x: x.stat().st_size))
    if not MODEL.exists():
        sys.exit(f"Thiếu mô hình {MODEL} — chạy 1 lần `python scripts/tach_nguoi.py` (tự tải) hoặc tải RVM mobilenetv3 fp32 về models/")
    out = f / "_work" / "tach" / (opt("--ten") or f"g{t:g}".replace(".", "_"))
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(v), "-frames:v", "1", "-q:v", "2", str(out / "goc.jpg")], check=True)
    im = cv2.imdecode(np.fromfile(str(out / "goc.jpg"), np.uint8), cv2.IMREAD_COLOR)
    import onnxruntime as ort
    s = ort.InferenceSession(str(MODEL), providers=["CPUExecutionProvider"])
    x = cv2.cvtColor(im, cv2.COLOR_BGR2RGB).astype(np.float32).transpose(2, 0, 1)[None] / 255
    dr = np.array([0.25 if max(im.shape[:2]) > 1200 else 0.4], np.float32)
    r = [np.zeros((1, 1, 1, 1), np.float32)] * 4
    for _ in range(6):  # 1 ảnh tĩnh: chạy lặp cho trạng thái hồi quy ổn định
        _fgr, pha, *r = s.run(None, {"src": x, "r1i": r[0], "r2i": r[1], "r3i": r[2], "r4i": r[3], "downsample_ratio": dr})
    a = (pha[0, 0] * 255).clip(0, 255).astype(np.uint8)

    def wr(name, img):
        ok, buf = cv2.imencode(Path(name).suffix, img)
        buf.tofile(str(out / name))
    wr("alpha.png", a)
    wr("nguoi.png", np.dstack([im, a]))
    pv = im.copy()
    pv[a < 128] = (pv[a < 128] * 0.25).astype(np.uint8)
    wr("xem.jpg", cv2.resize(pv, (960, int(960 * im.shape[0] / im.shape[1]))))
    print(f"Đã tách: {out} (goc.jpg · alpha.png · nguoi.png · xem.jpg) — {im.shape[1]}×{im.shape[0]}")


if __name__ == "__main__":
    main()
