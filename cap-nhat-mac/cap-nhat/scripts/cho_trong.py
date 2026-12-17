"""TÌM CHỖ TRỐNG trên khung hình thật để đặt chữ (thẻ tên, từ khoá trên phần MC — chốt 16/12: "thẻ tên khi đặt thì phải phân tích
màn hình, xem trống chỗ nào thì đặt").

Cách làm: lấy vài khung của video chính trong khoảng chữ hiện (đã áp đúng góc máy / zoom lúc đó), dò MẶT (YuNet, như mat.py) → suy ra
vùng NGƯỜI (mặt + vai + thân xuống đáy khung), đo độ RỐI của nền (cạnh Canny + độ lệch sáng) rồi thử mọi vị trí của khối chữ trong vùng
an toàn (chừa mép, trên phụ đề), chọn chỗ: không chạm người, nền phẳng nhất, gần vị trí ưu tiên của kiểu chữ.

  python scripts/cho_trong.py "<folder>" <giây> <rộng> <cao> [--zoom k,x,y]   (thử tay — in left, top và ghi _work/cho-trong.jpg)
Dùng trong video_dai.py (dòng `mc` có `chu`): tim(...).
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
W, H = 1920, 1080
SW, SH = 480, 270          # khung nhỏ để phân tích (1/4)
F = W / SW
YUNET = ROOT / "models" / "face_detection_yunet_2023mar.onnx"
_yn = {}


def _cv():
    try:
        from beauty import ensure_cv2
        ensure_cv2()
    except Exception:  # noqa
        pass
    import cv2
    import numpy as np
    return cv2, np


def _frame(video: Path, t: float, zoom=None):
    """khung nhỏ BGR ở giây t, đã áp góc máy zoom=(k, ox, oy) như Remotion (scale quanh điểm gốc ox·W, oy·H)"""
    cv2, np = _cv()
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0.0, t):.3f}", "-i", str(video), "-frames:v", "1",
                        "-vf", f"scale={SW}:{SH}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True)
    if len(r.stdout) < SW * SH * 3:
        return None
    img = np.frombuffer(r.stdout[:SW * SH * 3], np.uint8).reshape(SH, SW, 3).copy()
    if zoom and zoom[0] and abs(zoom[0] - 1) > 1e-3:
        k, ox, oy = float(zoom[0]), float(zoom[1]) * SW, float(zoom[2]) * SH
        M = np.float32([[k, 0, ox * (1 - k)], [0, k, oy * (1 - k)]])
        img = cv2.warpAffine(img, M, (SW, SH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return img


def _faces(img):
    cv2, np = _cv()
    out = []
    if YUNET.exists() and hasattr(cv2, "FaceDetectorYN"):
        if "yn" not in _yn:
            _yn["yn"] = cv2.FaceDetectorYN.create(str(YUNET), "", (SW, SH), 0.6, 0.3, 20)
        n, fs = _yn["yn"].detect(img)
        for f in (fs if fs is not None else []):
            out.append([float(v) for v in f[:4]])
    else:
        c = cv2.CascadeClassifier(str(ROOT / "models" / "haarcascade_frontalface_default.xml"))
        for (x, y, w, h) in c.detectMultiScale(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), 1.1, 5, minSize=(16, 16)):
            out.append([float(x), float(y), float(w), float(h)])
    return out


def _nguoi(np, faces):
    """mặt -> mặt nạ VÙNG NGƯỜI trên khung nhỏ: đầu (nới tóc / cằm) + vai + thân xuống đáy khung"""
    m = np.zeros((SH, SW), np.float32)
    for x, y, w, h in faces:
        x0, y0 = int(max(0, x - w * 0.35)), int(max(0, y - h * 0.45))          # đầu, tóc
        x1 = int(min(SW, x + w * 1.35))
        m[y0:int(min(SH, y + h * 1.4)), x0:x1] = 1
        bx0, bx1 = int(max(0, x - w * 1.5)), int(min(SW, x + w * 2.5))         # vai, thân, tay, micro
        m[int(min(SH, y + h * 1.0)):, bx0:bx1] = 1
    return m


def tim(video: Path, a: float, b: float, rong: float, cao: float, zoom=None, uu_tien=None, tranh=None,
        vung=(70, 60, W - 70, 860), anh_xem: Path = None):
    """-> (left, top) px trên khung 1920×1080 cho khối chữ rong×cao, hoặc None (không đọc được khung / không có OpenCV).
    uu_tien = (left, top) muốn đặt nếu ở đó trống; tranh = [(x0, y0, x1, y1)] khối khác đang hiện cùng lúc."""
    try:
        cv2, np = _cv()
    except Exception:  # noqa
        return None
    ts = [a + 0.6, (a + b) / 2, b - 0.6] if b - a > 2.5 else [(a + b) / 2]
    imgs = [i for i in (_frame(video, t, zoom) for t in ts) if i is not None]
    if not imgs:
        return None
    nguoi = np.zeros((SH, SW), np.float32)
    roi = np.zeros((SH, SW), np.float32)
    co_mat = False
    for img in imgs:
        fs = _faces(img)
        co_mat = co_mat or bool(fs)
        nguoi = np.maximum(nguoi, _nguoi(np, fs))
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        e = cv2.Canny(cv2.GaussianBlur(g, (3, 3), 0), 50, 140).astype(np.float32) / 255
        mu = cv2.blur(g.astype(np.float32), (9, 9))
        sd = np.sqrt(np.maximum(0, cv2.blur(g.astype(np.float32) ** 2, (9, 9)) - mu ** 2)) / 64
        roi += cv2.blur(e, (5, 5)) + np.minimum(sd, 1) * 0.5
    roi /= len(imgs)
    for (x0, y0, x1, y1) in (tranh or []):
        nguoi[int(y0 / F):int(y1 / F) + 1, int(x0 / F):int(x1 / F) + 1] = np.maximum(
            nguoi[int(y0 / F):int(y1 / F) + 1, int(x0 / F):int(x1 / F) + 1], 0.8)
    ii_n = cv2.integral(nguoi)
    ii_r = cv2.integral(roi)
    bw, bh = max(4, int(round(rong / F))), max(4, int(round(cao / F)))
    pad = 3  # chừa ~12px quanh chữ
    best = None
    vx0, vy0, vx1, vy1 = [v / F for v in vung]
    for top in range(int(vy0), int(vy1 - bh) + 1, 4):
        for left in range(int(vx0), int(vx1 - bw) + 1, 4):
            x0, y0, x1, y1 = max(0, left - pad), max(0, top - pad), min(SW, left + bw + pad), min(SH, top + bh + pad)
            area = (x1 - x0) * (y1 - y0)
            dn = (ii_n[y1, x1] - ii_n[y0, x1] - ii_n[y1, x0] + ii_n[y0, x0]) / area
            dr = (ii_r[y1, x1] - ii_r[y0, x1] - ii_r[y1, x0] + ii_r[y0, x0]) / area
            s = dn * 20 + dr
            if uu_tien:
                s += 0.15 * (abs(left * F - uu_tien[0]) / W + abs(top * F - uu_tien[1]) / H)
            if best is None or s < best[0]:
                best = (s, left, top, dn)
    if best is None:
        return None
    _, left, top, dn = best
    if anh_xem:
        v = imgs[len(imgs) // 2].copy()
        v[nguoi > 0.5] = (v[nguoi > 0.5] * 0.5 + np.array([0, 0, 120])).astype(np.uint8)
        cv2.rectangle(v, (left, top), (left + bw, top + bh), (0, 220, 255), 2)
        cv2.imwrite(str(anh_xem), cv2.resize(v, (960, 540)))
    return (round(left * F), round(top * F), round(dn, 3), co_mat)


if __name__ == "__main__":
    a = sys.argv[1:]
    fo = Path(a[0])
    t, rw, rh = float(a[1]), float(a[2]), float(a[3])
    z = None
    if "--zoom" in a:
        z = [float(v) for v in a[a.index("--zoom") + 1].split(",")]
    r = tim(fo / "_work" / "ghep.mp4", t - 2, t + 2, rw, rh, zoom=z, anh_xem=fo / "_work" / "cho-trong.jpg")
    print(json.dumps(r))
