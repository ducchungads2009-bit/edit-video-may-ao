"""BÁM VẬT NÂNG CAO — dò cả HỘP vật (ly, quả bóng, quả cam, ngón tay…) qua từng khung rồi DỰNG HIỆU ỨNG BÁM THEO VẬT
(quả cầu lửa, viền năng lượng, khung ngắm, hơi nóng, mực sáng theo ngón tay). Chạy offline: numpy + opencv (+ mediapipe khi dò tay).
Khác track.py (bám 1 ĐIỂM để dời khối có sẵn): bam_vat.py biết vật to bao nhiêu, mất dấu thì dò lại, và tự vẽ lớp hiệu ứng.

1) DÒ VẬT — kết quả _work/bam/<tên>.json + ảnh soát _work/bam/<tên>.jpg (8 khung có ô xanh — XEM bằng mắt trước khi dựng)
  ./chay.sh bam_vat.py do "<folder>" <tên> --tu 7 --den 15.8 --hop 795,555,250,280 [--luc 7]
        --hop x,y,rộng,cao: ô quanh vật (px trên khung xuất) ở giây --luc (mặc định --tu). Bám hai chiều từ --luc.
  ./chay.sh bam_vat.py do "<folder>" <tên> --tu 51.7 --den 62 --mau cam [--vung x0,y0,x1,y1]
        dò theo MÀU (vật màu nổi rõ): cam | kem | vang | do | xanh-la | xanh-duong | hong | trang  — hoặc "h1-h2,s,v[,smax]" (HSV opencv).
        --vung: chỉ tìm trong vùng này (bỏ chữ / thẻ màu trùng ở chỗ khác).
  ./chay.sh bam_vat.py do "<folder>" <tên> --tu 27 --den 40 --tay
        dò ĐẦU NGÓN TRỎ (MediaPipe, tay giơ cao nhất) — dùng cho viết chữ trên không, chỉ tay.
  ./chay.sh bam_vat.py do "<folder>" <tên> --tu 88 --den 100 --mat
        dò KHUÔN MẶT: hộp + 478 điểm (lưới mặt, quét biểu cảm, mặt nạ ánh sáng…).
  Chưa biết vật nào / lúc nào? -> ./chay.sh san_vfx.py "<folder>" (tự săn khoảnh khắc + in sẵn lệnh).
  Mọi giây là giây VIDEO GỐC (_work/info.json "video"), không phải giây sau khi cắt.

2) DỰNG HIỆU ỨNG — chuỗi khung nền đen fx/bam-<tên>-<kiểu>/ (+ fx.json, blend screen) cho khối blenderFx
  ./chay.sh bam_vat.py ve "<folder>" <tên> <kiểu> [--tu s --den s] [--mau-lua cam|xanh|tim] [--vung x0,y0,x1,y1] [--lat]
        kiểu: lua       quả cầu lửa + đuôi sao chổi + tia lửa (vật bay: bóng tung, đồ ném)
              nangluong viền lửa / năng lượng quanh vật đang cầm + hạt bốc lên (cầm trên tay, "nạp năng lượng")
              ngam      khung ngắm 4 góc + vòng quay quanh vật ("đang bám", giới thiệu món đồ)
              hoi       hơi nóng bốc lên từ miệng vật (ly cà phê, tô phở, nồi)
              muc       (sau --tay) ngón tay thành que pháo sáng + nét mực sáng; --vung + --lat: chép nét ra vùng đó, LẬT NGANG cho
                        đọc được (người viết trước máy quay thì chữ bị ngược)
              + hiệu ứng TỰ VIẾT trong bam-fx/<kiểu>.py (có sẵn: set = tia sét, holo = vòng hologram quét, bang = băng giá,
                luoi-mat = lưới mặt quét (sau --mat)). Viết mới: bam-fx/HUONG-DAN.md.
  ./chay.sh bam_vat.py thu "<folder>" <tên> <kiểu> [--tu --den …] -> _work/bam/thu-<tên>-<kiểu>.jpg (4 khung ghép sẵn — XEM trước)
  In ra dòng khối gợi ý (start/end theo giây VIDEO XUẤT nếu plan.json có segments). Đặt khối:
    {"type": "blenderFx", "fx": "fx/bam-bong-lua", "start": 5.2, "end": 9.8, "fadeOut": 0.2, "z": 36}
  Chữ / thẻ đi theo vật: dùng khối chip / text / sticker bình thường + lệnh 3.

3) GẮN KHỐI CÓ SẴN VÀO VẬT ĐÃ DÒ (thay cho track.py khi vật to / xoay / bị che một lúc)
  ./chay.sh bam_vat.py gan "<folder>" <tên> <số thứ tự khối> [--diem 0.5,0.0]
        ghi trackPts vào khối; --diem = điểm trong hộp vật (0,0 = góc trên trái, 0.5,0 = giữa mép trên).
"""
import json
import math
import random
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

PRESET = {  # HSV opencv (H 0-179): [(h1, h2)], s tối thiểu, v tối thiểu[, s tối đa]
    "cam": ([(8, 24)], 150, 140), "kem": ([(15, 35)], 45, 100, 140), "vang": ([(20, 35)], 120, 120),
    "do": ([(0, 7), (170, 179)], 140, 90), "xanh-la": ([(40, 85)], 90, 70), "xanh-duong": ([(95, 128)], 110, 70),
    "hong": ([(150, 172)], 80, 120), "trang": ([(0, 179)], 0, 215),
}
FX_FPS = 30
ROOT = Path(__file__).resolve().parent.parent
FXDIR = ROOT / "bam-fx"   # hiệu ứng tự viết: bam-fx/<kiểu>.py có hàm ve(c) — bam-fx/HUONG-DAN.md
BUILTIN = ("lua", "nangluong", "ngam", "hoi", "muc")
FACE_URL = "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/face_landmarker.task"


def load_plugin(kind):
    import importlib.util
    f = FXDIR / f"{kind}.py"
    if not f.is_file():
        have = sorted(x.stem for x in FXDIR.glob("*.py")) if FXDIR.is_dir() else []
        raise SystemExit(f"Kiểu không có: {kind}. Có sẵn: {', '.join(BUILTIN)}" + (f" | tự viết: {', '.join(have)}" if have else "")
                         + " — viết mới: bam-fx/HUONG-DAN.md")
    spec = importlib.util.spec_from_file_location(f"bamfx_{kind.replace('-', '_')}", f)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    if not hasattr(m, "ve"):
        raise SystemExit(f"bam-fx/{kind}.py thiếu hàm ve(c)")
    return m


# ---------------------------------------------------------------- chung
def imwrite_u(path, img, params=()):
    """cv2.imwrite an toàn với đường dẫn có dấu tiếng Việt (Windows: cv2.imwrite không mở được đường dẫn Unicode)"""
    import cv2
    ok, buf = cv2.imencode(Path(str(path)).suffix or ".jpg", img, list(params))
    if ok:
        Path(str(path)).write_bytes(buf.tobytes())
    return ok


def imread_u(path, flags=None):
    import cv2
    try:
        data = np.fromfile(str(path), np.uint8)
    except OSError:
        return None
    return cv2.imdecode(data, cv2.IMREAD_COLOR if flags is None else flags) if data.size else None


def frame_size(folder: Path):
    try:
        import khung
        return khung.FORMATS[khung.get(folder)]
    except Exception:
        return 1080, 1920


def main_video(folder: Path) -> Path:
    try:
        info = json.loads((folder / "_work" / "info.json").read_text(encoding="utf-8"))
        v = folder / info.get("video", "")
        if v.is_file():
            return v
    except Exception:
        pass
    raise SystemExit("Không thấy video chính (_work/info.json) — chạy prepare trước")


def probe(video: Path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:stream_side_data=rotation",
                          "-of", "json", str(video)], capture_output=True, text=True).stdout
    s = json.loads(out)["streams"][0]
    w, h = int(s["width"]), int(s["height"])
    rot = 0
    for sd in s.get("side_data_list") or []:
        rot = int(sd.get("rotation", 0) or 0)
    if abs(rot) in (90, 270):
        w, h = h, w
    a, b = s.get("r_frame_rate", "30/1").split("/")
    return w, h, float(a) / max(1.0, float(b))


def mapper(folder: Path, video: Path):
    """khung video -> khung xuất (cover, căn giữa — như video chính phủ kín khung)"""
    W, H = frame_size(folder)
    vw, vh, fps = probe(video)
    k = max(W / vw, H / vh)
    ox, oy = (W - vw * k) / 2, (H - vh * k) / 2
    return W, H, vw, vh, fps, k, ox, oy


def read_frames(video: Path, t0: float, t1: float, w: int, h: int, fps=None):
    vf = f"scale={w}:{h}" + (f",fps={fps}" if fps else "")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-i", str(video), "-t", f"{max(0.05, t1 - t0):.3f}",
                          "-vf", vf, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    n = w * h * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape(h, w, 3).copy()
    p.stdout.close()
    p.wait()


def opt(a, k, cast=str, default=None):
    return cast(a[a.index(k) + 1]) if k in a and a.index(k) + 1 < len(a) else default


def nums(s):
    return [float(x) for x in str(s).split(",")]


# ---------------------------------------------------------------- 1) DÒ
def _track_box(frames, seed_i, box):
    """CSRT nếu opencv có (bản contrib), không thì bám điểm đặc trưng trong hộp (Lucas–Kanade, trung vị dịch + co giãn)."""
    import cv2
    res = [None] * len(frames)
    mk = None
    for name in ("TrackerCSRT_create", "TrackerKCF_create"):
        if hasattr(cv2, name):
            mk = getattr(cv2, name)
            break
        if hasattr(cv2, "legacy") and hasattr(cv2.legacy, name):
            mk = getattr(cv2.legacy, name)
            break

    def run(order):
        x, y, w, h = box
        res[order[0]] = [x, y, w, h, 1]
        if mk:
            tr = mk()
            tr.init(frames[order[0]], tuple(int(v) for v in box))
            last = list(box)
            for i in order[1:]:
                ok, b = tr.update(frames[i])
                if ok:
                    last = [b[0], b[1], b[2], b[3]]
                res[i] = last + [int(ok)]
            return
        lk = dict(winSize=(21, 21), maxLevel=3, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))
        g0 = cv2.cvtColor(frames[order[0]], cv2.COLOR_BGR2GRAY)

        def feats(g, x, y, w, h):
            m = np.zeros_like(g)
            cv2.rectangle(m, (int(x + w * .1), int(y + h * .1)), (int(x + w * .9), int(y + h * .9)), 255, -1)
            p = cv2.goodFeaturesToTrack(g, 80, 0.01, 4, mask=m, blockSize=5)
            return p if p is not None else np.empty((0, 1, 2), np.float32)
        pts = feats(g0, x, y, w, h)
        for i in order[1:]:
            g1 = cv2.cvtColor(frames[i], cv2.COLOR_BGR2GRAY)
            ok = 0
            if len(pts) >= 4:
                p1, st, _ = cv2.calcOpticalFlowPyrLK(g0, g1, pts, None, **lk)
                pb, st2, _ = cv2.calcOpticalFlowPyrLK(g1, g0, p1, None, **lk)
                good = (st.ravel() == 1) & (st2.ravel() == 1) & (np.linalg.norm((pts - pb).reshape(-1, 2), axis=1) < 1.5)
                if good.sum() >= 4:
                    a, b = pts.reshape(-1, 2)[good], p1.reshape(-1, 2)[good]
                    d = np.median(b - a, axis=0)
                    ca, cb = a.mean(0), b.mean(0)
                    da, db = np.linalg.norm(a - ca, axis=1), np.linalg.norm(b - cb, axis=1)
                    s = float(np.clip(np.median(db / np.maximum(da, 1e-3)), 0.9, 1.1))
                    cx, cy = x + w / 2 + d[0], y + h / 2 + d[1]
                    w, h = w * s, h * s
                    x, y = cx - w / 2, cy - h / 2
                    pts = b.reshape(-1, 1, 2).astype(np.float32)
                    ok = 1
            if len(pts) < 10:
                pts = feats(g1, x, y, w, h)
            g0 = g1
            res[i] = [x, y, w, h, ok]
    run(list(range(seed_i, len(frames))))
    if seed_i > 0:
        run(list(range(seed_i, -1, -1)))
    return res


def _track_color(frames, spec, vung):
    import cv2
    smax = 255
    if spec in PRESET:
        hues, smin, vmin, *rest = PRESET[spec]
        smax = rest[0] if rest else 255
    else:
        hh, smin, vmin, *rest = spec.split(",")
        h1, h2 = hh.split("-")
        hues, smin, vmin = [(int(h1), int(h2))], int(smin), int(vmin)
        smax = int(rest[0]) if rest else 255
    res, prev = [], None
    for fr in frames:
        hsv = cv2.cvtColor(cv2.GaussianBlur(fr, (5, 5), 0), cv2.COLOR_BGR2HSV)
        m = np.zeros(fr.shape[:2], np.uint8)
        for h1, h2 in hues:
            m |= cv2.inRange(hsv, (h1, smin, vmin), (h2, smax, 255))
        if vung:
            keep = np.zeros_like(m)
            keep[int(vung[1]):int(vung[3]), int(vung[0]):int(vung[2])] = 255
            m &= keep
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        n, lb, st, ce = cv2.connectedComponentsWithStats(m)
        best = None
        for k in range(1, n):
            x, y, w, h, ar = st[k]
            if ar < 120:
                continue
            sc = ar
            if prev is not None:  # ưu tiên khối gần chỗ cũ; khối lạ ở xa mà nhỏ hơn hẳn -> coi như mất dấu
                d = math.hypot(ce[k][0] - (prev[0] + prev[2] / 2), ce[k][1] - (prev[1] + prev[3] / 2))
                if d > 4 * max(prev[2], prev[3], 30) and ar < 0.5 * prev[2] * prev[3]:
                    continue
                sc = ar / (1 + d / max(40, prev[2]))
            if best is None or sc > best[0]:
                best = (sc, [float(x), float(y), float(w), float(h)])
        if best:
            if prev is None or best[1][2] * best[1][3] > 0.15 * prev[2] * prev[3]:
                prev = best[1]
            res.append(best[1] + [1])
        else:
            res.append((prev or [0, 0, 0, 0]) + [0])
    return res


def _track_hand(video, t0, t1, mp_):
    import tay
    tay.ensure()
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision
    W, H, vw, vh, fps, k, ox, oy = mp_
    sw, sh = int(vw * 960 / max(vw, vh)) // 2 * 2, int(vh * 960 / max(vw, vh)) // 2 * 2
    lm = vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(tay.MODEL)), num_hands=2, running_mode=vision.RunningMode.VIDEO,
        min_hand_detection_confidence=0.4, min_hand_presence_confidence=0.4, min_tracking_confidence=0.4))
    import cv2
    res = []
    for i, fr in enumerate(read_frames(video, t0, t1, sw, sh)):
        r = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)), int(i * 1000 / fps))
        best = None
        for hlm in r.hand_landmarks:
            p = hlm[8]
            if best is None or p.y < best[1]:
                best = (p.x, p.y, max(q.x for q in hlm) - min(q.x for q in hlm))
        if best:
            x, y = best[0] * vw * k + ox, best[1] * vh * k + oy
            s = max(30.0, best[2] * vw * k * 0.5)
            res.append([x - s / 2, y - s / 2, s, s, 1])
        else:
            res.append(None)
    lm.close()
    # lấp khung mất tay bằng nội suy
    idx = [i for i, r in enumerate(res) if r]
    if not idx:
        raise SystemExit("Không thấy bàn tay trong đoạn này")
    arr = np.array([res[i][:4] for i in idx])
    full = np.stack([np.interp(range(len(res)), idx, arr[:, c]) for c in range(4)], 1)
    return [list(map(float, full[i])) + [1 if res[i] else 0] for i in range(len(res))]


def _track_face(video, t0, t1, mp_):
    """khuôn mặt: hộp + 478 điểm (MediaPipe Face Landmarker) mỗi khung"""
    try:
        import mediapipe  # noqa: F401
    except Exception:
        print("Cài thư viện dò mặt (mediapipe, 1 lần)...", flush=True)
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "mediapipe"])
    import cv2
    import urllib.request
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision
    model = ROOT / "models" / "face_landmarker.task"
    if not model.exists():
        print("Tải mô hình dò mặt (~4MB, 1 lần)...", flush=True)
        model.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(FACE_URL, model.with_suffix(".tmp"))
        model.with_suffix(".tmp").replace(model)
    W, H, vw, vh, fps, k, ox, oy = mp_
    sw, sh = int(vw * 960 / max(vw, vh)) // 2 * 2, int(vh * 960 / max(vw, vh)) // 2 * 2
    lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(model)), running_mode=vision.RunningMode.VIDEO, num_faces=1))
    boxes, pts = [], []
    for i, fr in enumerate(read_frames(video, t0, t1, sw, sh)):
        r = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)), int(i * 1000 / fps))
        if r.face_landmarks:
            P = [[int(p.x * vw * k + ox), int(p.y * vh * k + oy)] for p in r.face_landmarks[0]]
            xs, ys = [p[0] for p in P], [p[1] for p in P]
            boxes.append([min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys), 1])
            pts.append(P)
        else:
            boxes.append(None)
            pts.append(None)
    lm.close()
    idx = [i for i, b in enumerate(boxes) if b]
    if not idx:
        raise SystemExit("Không thấy khuôn mặt trong đoạn này")
    for i in range(len(boxes)):
        if not boxes[i]:
            j = min(idx, key=lambda q: abs(q - i))
            boxes[i] = boxes[j][:4] + [0]
            pts[i] = pts[j]
    return boxes, pts


def smooth(boxes, k=5):
    a = np.array([b[:4] for b in boxes], float)
    if len(a) > k:
        ker = np.ones(k) / k
        a = np.stack([np.convolve(np.pad(a[:, c], k // 2, mode="edge"), ker, "valid") for c in range(4)], 1)
    return [[round(float(v), 1) for v in a[i]] + [boxes[i][4]] for i in range(len(boxes))]


def cmd_do(folder: Path, name: str, a):
    import cv2
    video = main_video(folder)
    mp_ = W, H, vw, vh, fps, k, ox, oy = mapper(folder, video)
    t0, t1 = opt(a, "--tu", float), opt(a, "--den", float)
    if t0 is None or t1 is None:
        raise SystemExit("Cần --tu và --den (giây video gốc)")
    S = 0.5  # dò trên ảnh nửa cỡ khung xuất cho nhanh
    fw, fh = int(W * S) // 2 * 2, int(H * S) // 2 * 2
    # khung video -> khung xuất (cover) rồi thu nửa
    vf_w, vf_h = int(round(vw * k * S)), int(round(vh * k * S))
    cx0, cy0 = int(round(-ox * S)), int(round(-oy * S))

    def frames_out():
        for fr in read_frames(video, t0, t1, vf_w // 2 * 2, vf_h // 2 * 2):
            yield fr[cy0:cy0 + fh, cx0:cx0 + fw]
    pts = None
    if "--tay" in a:
        boxes, cach = _track_hand(video, t0, t1, mp_), "tay"
    elif "--mat" in a:
        boxes, pts = _track_face(video, t0, t1, mp_)
        cach = "mat"
    else:
        frs = list(frames_out())
        if not frs:
            raise SystemExit("Không đọc được khung nào (kiểm tra --tu/--den)")
        if opt(a, "--mau"):
            vung = nums(opt(a, "--vung")) if opt(a, "--vung") else None
            boxes = _track_color(frs, opt(a, "--mau"), [v * S for v in vung] if vung else None)
            cach = "mau:" + opt(a, "--mau")
        elif opt(a, "--hop"):
            x, y, w, h = nums(opt(a, "--hop"))
            luc = opt(a, "--luc", float, t0)
            si = max(0, min(len(frs) - 1, int(round((luc - t0) * fps))))
            boxes = _track_box(frs, si, [x * S, y * S, w * S, h * S])
            cach = "hop"
        else:
            raise SystemExit("Cần một cách dò: --hop x,y,w,h | --mau <màu> | --tay")
        boxes = [[b[0] / S, b[1] / S, b[2] / S, b[3] / S, b[4]] for b in boxes]
    boxes = smooth(boxes, 5 if cach != "tay" else 3)
    out = folder / "_work" / "bam"
    out.mkdir(parents=True, exist_ok=True)
    data = {"ten": name, "cach": cach, "t0": t0, "fps": fps, "W": W, "H": H, "box": boxes}
    if pts:
        data["pts"] = pts
    (out / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    # ảnh soát 8 khung
    pick = set(int(i) for i in np.linspace(0, len(boxes) - 1, 8))
    tiles = []
    for i, fr in enumerate(frames_out()):
        if i in pick:
            x, y, w, h, ok = boxes[i]
            fr = fr.copy()
            cv2.rectangle(fr, (int(x * S), int(y * S)), (int((x + w) * S), int((y + h) * S)), (0, 255, 0) if ok else (0, 0, 255), 3)
            cv2.putText(fr, f"{t0 + i / fps:.1f}s", (12, 40), 0, 1.1, (0, 255, 255), 3)
            tiles.append(cv2.resize(fr, (fw // 2, fh // 2)))
    while len(tiles) % 4:
        tiles.append(np.zeros_like(tiles[0]))
    imwrite_u(str(out / f"{name}.jpg"), np.vstack([np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4)]))
    lost = sum(1 for b in boxes if not b[4])
    print(f"Đã dò '{name}' ({cach}): {len(boxes)} khung, {t0:.2f}–{t1:.2f}s gốc, mất dấu {lost} khung (đã nội suy).")
    print(f"XEM ảnh soát: {out / (name + '.jpg')} (ô xanh = bám được, đỏ = mất dấu)")


# ---------------------------------------------------------------- 2) DỰNG HIỆU ỨNG
def load_track(folder: Path, name: str):
    f = folder / "_work" / "bam" / f"{name}.json"
    if not f.is_file():
        raise SystemExit(f"Chưa dò '{name}' — chạy: bam_vat.py do \"{folder.name}\" {name} …")
    return json.loads(f.read_text(encoding="utf-8"))


def box_at(d, t):
    i = (t - d["t0"]) * d["fps"]
    i0 = int(max(0, min(len(d["box"]) - 1, math.floor(i))))
    i1 = min(len(d["box"]) - 1, i0 + 1)
    f = max(0.0, min(1.0, i - i0))
    a, b = d["box"][i0], d["box"][i1]
    return [a[c] * (1 - f) + b[c] * f for c in range(4)]


def pts_at(d, t):
    """điểm mốc (dò mặt: 478 điểm khuôn mặt; dò tay: 21 điểm bàn tay) ở giây t, hoặc None"""
    P = d.get("pts")
    if not P:
        return None
    i = int(round((t - d["t0"]) * d["fps"]))
    i = max(0, min(len(P) - 1, i))
    return P[i]


def seen_at(d, t, win=0.1):
    """tỉ lệ khung bám được quanh t (0..1) — vật ra khỏi khung / bị che thì hiệu ứng tắt dần"""
    i = int(round((t - d["t0"]) * d["fps"]))
    k = max(1, int(win * d["fps"]))
    seg = d["box"][max(0, i - k):i + k + 1]
    return sum(b[4] for b in seg) / max(1, len(seg))


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


COLORS = {"cam": ((0, 60, 230), (30, 150, 255), (90, 210, 255), (200, 245, 255)),
          "xanh": ((230, 90, 0), (255, 170, 40), (255, 220, 120), (255, 250, 220)),
          "tim": ((200, 0, 140), (255, 60, 200), (255, 160, 240), (255, 235, 255))}


def cmd_ve(folder: Path, name: str, kind: str, a, dst=None, quiet=False):
    import cv2
    from types import SimpleNamespace
    d = load_track(folder, name)
    plug = None if kind in BUILTIN else load_plugin(kind)
    W, H = d["W"], d["H"]
    T0 = d["t0"]
    T1 = T0 + (len(d["box"]) - 1) / d["fps"]
    t0, t1 = opt(a, "--tu", float, T0), opt(a, "--den", float, T1)
    t0, t1 = max(T0, t0), min(T1, t1)
    pal = COLORS.get(opt(a, "--mau-lua", str, "cam"), COLORS["cam"])
    vung = nums(opt(a, "--vung")) if opt(a, "--vung") else None
    lat = "--lat" in a
    dst = dst or folder / "fx" / f"bam-{name}-{kind}"
    dst.mkdir(parents=True, exist_ok=True)
    for f in dst.glob("[0-9][0-9][0-9][0-9].jpg"):
        f.unlink()
    rnd = random.Random(7)
    parts, hist, ink = [], [], []
    state = {}
    mau_chu = opt(a, "--chu", str, "")
    n = int(round((t1 - t0) * FX_FPS)) + 1
    dt = 1 / FX_FPS
    # đường đi ngón tay cho chép mực (--vung)
    if kind == "muc" and vung:
        ts = np.arange(n) * dt + t0
        P = np.array([[-(box_at(d, t)[0] + box_at(d, t)[2] / 2) if lat else (box_at(d, t)[0] + box_at(d, t)[2] / 2),
                       box_at(d, t)[1] + box_at(d, t)[3] / 2] for t in ts])
        mn, mx = P.min(0), P.max(0)
        s = min((vung[2] - vung[0]) / max(1, mx[0] - mn[0]), (vung[3] - vung[1]) / max(1, mx[1] - mn[1]))
        off = np.array([(vung[0] + vung[2]) / 2, (vung[1] + vung[3]) / 2]) - (mn + mx) / 2 * s
        copy_pts = P * s + off
    else:
        copy_pts = None

    def emit(x, y, k, spd, life, size, kind_="spark", up=0.0):
        for _ in range(k):
            ang = rnd.uniform(-math.pi, math.pi)
            sp = rnd.uniform(.3, 1) * spd
            parts.append([x, y, math.cos(ang) * sp, math.sin(ang) * sp - up, 0, life * rnd.uniform(.6, 1), size, kind_])

    for fi in range(n):
        t = t0 + fi * dt
        x, y, w, h = box_at(d, t)
        cx, cy = x + w / 2, y + h / 2
        R = max(20.0, max(w, h) / 2)
        q = np.zeros((H // 4, W // 4, 3), np.uint8)
        hq = np.zeros((H // 2, W // 2, 3), np.uint8)
        sp = np.zeros((H, W, 3), np.uint8)
        fl = 1 + 0.08 * math.sin(t * 47) + 0.05 * math.sin(t * 83)
        intro = ease((t - t0) / 0.3)
        vis = ease((seen_at(d, t) - 0.2) / 0.6) if kind in ("lua", "nangluong", "ngam") or (plug and getattr(plug, "TAT_KHI_MAT", True)) else 1.0
        if vis < 0.05:
            kind_now = None
        else:
            kind_now = kind
        if kind_now == "lua":
            hist.append((cx, cy))
            del hist[:-16]
            vx = (hist[-1][0] - hist[0][0]) / max(1, len(hist) - 1)
            vy = (hist[-1][1] - hist[0][1]) / max(1, len(hist) - 1)
            L = len(hist)
            for j, (px, py) in enumerate(hist):
                kk = (j + 1) / L
                cv2.circle(q, (int(px / 4), int(py / 4)), max(1, int(R * (.35 + .75 * kk) / 4)), tuple(int(c * kk) for c in pal[0]), -1, cv2.LINE_AA)
                cv2.circle(hq, (int(px / 2), int(py / 2)), max(1, int(R * (.15 + .55 * kk) / 2)), tuple(int(c * kk) for c in pal[1]), -1, cv2.LINE_AA)
            cv2.circle(q, (int(cx / 4), int(cy / 4)), int(R * 1.9 * fl / 4), pal[0], -1, cv2.LINE_AA)
            cv2.circle(q, (int(cx / 4), int(cy / 4)), int(R * 1.4 * fl / 4), pal[1], -1, cv2.LINE_AA)
            for _ in range(10):
                an = math.atan2(-vy, -vx) + rnd.uniform(-.9, .9)
                dd = R * rnd.uniform(.5, 1.3)
                cv2.circle(hq, (int((cx + math.cos(an) * dd) / 2), int((cy + math.sin(an) * dd) / 2)), int(R * rnd.uniform(.25, .5) / 2), pal[1], -1, cv2.LINE_AA)
            cv2.circle(hq, (int(cx / 2), int(cy / 2)), int(R * 1.05 * fl / 2), pal[2], -1, cv2.LINE_AA)
            cv2.circle(hq, (int(cx / 2), int(cy / 2)), int(R * .8 / 2), pal[3], -1, cv2.LINE_AA)
            emit(cx, cy, 7, 260, .55, 2.6, up=120)
            emit(cx, cy, 3, 90, .5, 9, "ember", 60)
        elif kind_now == "nangluong":
            ch = ease((t - t0) / max(.5, t1 - t0))
            cv2.circle(q, (int(cx / 4), int(cy / 4)), int(R * (1.3 + .5 * ch) * fl / 4), tuple(int(c * (.6 + .4 * ch)) for c in pal[0]), -1, cv2.LINE_AA)
            cv2.circle(hq, (int(cx / 2), int(cy / 2)), int(R * 1.02 / 2), pal[1], max(2, int(6 * (.4 + ch))), cv2.LINE_AA)
            for _ in range(int(3 + 6 * ch)):
                an = rnd.uniform(-math.pi, 0)
                parts.append([cx + math.cos(an) * R, cy + math.sin(an) * R, rnd.uniform(-40, 40), -rnd.uniform(150, 320), 0,
                              rnd.uniform(.14, .26), rnd.uniform(5, 10) * (.6 + ch), "flame"])
            emit(cx, cy, int(1 + 2 * ch), 160, .6, 2.2, up=140)
        elif kind_now == "ngam":
            s = 1 + .35 * (1 - intro)
            pw, ph = (w / 2 + 22) * s, (h / 2 + 22) * s
            col = tuple(int(c * intro) for c in (255, 255, 255))
            Lb = int(min(40, pw * .5))
            for (bx, by, dx, dy) in [(cx - pw, cy - ph, 1, 1), (cx + pw, cy - ph, -1, 1), (cx - pw, cy + ph, 1, -1), (cx + pw, cy + ph, -1, -1)]:
                cv2.line(sp, (int(bx), int(by)), (int(bx + dx * Lb), int(by)), col, 4, cv2.LINE_AA)
                cv2.line(sp, (int(bx), int(by)), (int(bx), int(by + dy * Lb)), col, 4, cv2.LINE_AA)
            rr = int(max(pw, ph) - 6)
            for k3 in range(3):
                a0 = math.degrees(t * 2.2) + k3 * 120
                cv2.ellipse(sp, (int(cx), int(cy)), (rr, rr), 0, a0, a0 + 70, tuple(int(c * intro) for c in pal[1]), 3, cv2.LINE_AA)
            cv2.circle(sp, (int(cx), int(cy)), 6, tuple(int(c * intro) for c in pal[2]), -1, cv2.LINE_AA)
        elif kind_now == "hoi":
            for _ in range(2):
                parts.append([x + w * rnd.uniform(.25, .75), y + 8, rnd.uniform(-12, 12), -rnd.uniform(70, 120), 0, rnd.uniform(1.2, 1.8),
                              rnd.uniform(0, 6.28), "steam"])
        elif kind_now == "muc":
            ink.append((cx, cy))
            pts = np.array(ink, np.int32)
            if copy_pts is not None:
                cp = copy_pts[:fi + 1].astype(np.int32)
                if len(cp) > 1:
                    cv2.polylines(hq, [cp // 2], False, pal[1], 7, cv2.LINE_AA)
                    cv2.polylines(sp, [cp], False, pal[3], 4, cv2.LINE_AA)
                hx, hy = copy_pts[fi]
                cv2.circle(q, (int(hx / 4), int(hy / 4)), 9, pal[0], -1, cv2.LINE_AA)
                emit(hx, hy, 2, 200, .35, 2)
            else:
                if len(pts) > 1:
                    cv2.polylines(hq, [pts // 2], False, pal[1], 7, cv2.LINE_AA)
                    cv2.polylines(sp, [pts], False, pal[3], 4, cv2.LINE_AA)
            cv2.circle(q, (int(cx / 4), int(cy / 4)), 12, pal[0], -1, cv2.LINE_AA)
            cv2.circle(hq, (int(cx / 2), int(cy / 2)), 7, pal[3], -1, cv2.LINE_AA)
            emit(cx, cy, 3, 300, .4, 2)
        elif kind_now is not None and plug:
            c = SimpleNamespace(t=t, t0=t0, t1=t1, fi=fi, dt=dt, x=x, y=y, w=w, h=h, cx=cx, cy=cy, R=R, W=W, H=H, q=q, hq=hq, sp=sp,
                                emit=emit, parts=parts, rnd=rnd, pal=pal, state=state, vis=vis, intro=intro, chu=mau_chu,
                                box_at=lambda tt: box_at(d, tt), pts_at=lambda tt: pts_at(d, tt), cv2=cv2, np=np, math=math, ease=ease)
            plug.ve(c)
        alive = []
        for p in parts:
            p[4] += dt
            if p[4] >= p[5]:
                continue
            lf = 1 - p[4] / p[5]
            ox_, oy_ = p[0], p[1]
            if p[7] == "flame":
                p[2] *= .9
                p[3] *= .94
            elif p[7] == "steam":
                p[0] += 25 * math.sin(p[6] + t * 3) * dt
            elif p[7] == "ember":
                p[3] -= 40 * dt
            else:
                p[3] += 500 * dt
                p[2] *= .97
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            if p[7] == "spark":
                cv2.line(sp, (int(ox_), int(oy_)), (int(p[0] + (p[0] - ox_) * .7), int(p[1] + (p[1] - oy_) * .7)),
                         (int(120 * lf), int(220 * lf), int(255 * min(1, lf * 3))), max(1, int(p[6] * lf)), cv2.LINE_AA)
            elif p[7] == "steam":
                e = p[4] / p[5]
                v = math.sin(math.pi * e) * 75
                cv2.circle(hq, (int(p[0] / 2), int(p[1] / 2)), int((8 + 30 * e) / 2), (v, v, v), -1, cv2.LINE_AA)
            elif p[7] == "ember":
                cv2.circle(hq, (int(p[0] / 2), int(p[1] / 2)), max(1, int(p[6] * lf / 2)), tuple(int(c * lf) for c in pal[0]), -1, cv2.LINE_AA)
            else:
                cv2.circle(hq, (int(p[0] / 2), int(p[1] / 2)), max(1, int(p[6] * (.4 + lf) / 2)),
                           (int(5 * lf), int((50 + 110 * lf * lf) * lf), int(230 * lf ** .7)), -1, cv2.LINE_AA)
            alive.append(p)
        parts = alive
        img = np.zeros((H, W, 3), np.uint8)
        if q.any():
            img = cv2.add(img, cv2.resize(cv2.GaussianBlur(q, (0, 0), 9 if kind != "muc" else 6), (W, H)))
        if hq.any():
            sig = 5 if kind == "hoi" else getattr(plug, "MO", 3.5) if plug else 3.5
            img = cv2.add(img, cv2.resize(cv2.add(cv2.GaussianBlur(hq, (0, 0), sig), cv2.GaussianBlur(hq, (0, 0), 1.2)), (W, H)))
        if sp.any():
            img = cv2.add(img, cv2.add(sp, cv2.GaussianBlur(sp, (0, 0), 3)))
        if vis < 1:
            img = (img.astype(np.float32) * max(vis, 0.0) + 0.5).astype(np.uint8) if kind == "ngam" or plug else img
        imwrite_u(str(dst / f"{fi + 1:04d}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
    (dst / "fx.json").write_text(json.dumps({"fps": FX_FPS, "w": W, "h": H, "ext": "jpg", "screen": True,
                                             "bam": name, "kieu": kind, "tu": t0, "den": t1}, ensure_ascii=False), encoding="utf-8")
    if quiet:
        return dst, t0, t1
    s_out, e_out = src2out(folder, t0), src2out(folder, t1)
    rel = dst.relative_to(folder).as_posix()
    print(f"Đã dựng {n} khung → {rel} ({t0:.2f}–{t1:.2f}s gốc).")
    if s_out is None:
        print(f'Khối: {{"type": "blenderFx", "fx": "{rel}", "start": <giây video xuất ứng với {t0:.2f}s gốc>, "end": …, "fadeOut": 0.2, "z": 36}}')
    else:
        print(f'Khối: {{"type": "blenderFx", "fx": "{rel}", "start": {s_out:.2f}, "end": {e_out:.2f}, "fadeOut": 0.2, "z": 36}}')


def src2out(folder: Path, t):
    try:
        plan = json.loads((folder / "plan.json").read_text(encoding="utf-8"))
    except Exception:
        return None
    segs = [s for s in plan.get("segments") or [] if s[1] - s[0] > 0.05]
    if not segs:
        return t
    acc = 0.0
    for s0, s1 in segs:
        if s0 - 1e-3 <= t <= s1 + 1e-3:
            return acc + (t - s0)
        acc += s1 - s0
    return None


def cmd_thu(folder: Path, name: str, kind: str, a):
    """xem thử nhanh: dựng hiệu ứng vào thư mục tạm, ghép (screen) lên 4 khung video -> _work/bam/thu-<tên>-<kiểu>.jpg"""
    import cv2
    tmp = folder / "_work" / "bam" / f"_thu-{name}-{kind}"
    dst, t0, t1 = cmd_ve(folder, name, kind, a, dst=tmp, quiet=True)
    video = main_video(folder)
    W, H, vw, vh, fps, k, ox, oy = mapper(folder, video)
    tiles = []
    for t in np.linspace(t0 + (t1 - t0) * .15, t1 - 0.05, 4):
        fw_, fh_ = int(round(vw * k)) // 2 * 2, int(round(vh * k)) // 2 * 2
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", "-vf", f"scale={fw_}:{fh_}",
                              "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
        if len(raw) < fw_ * fh_ * 3:
            continue
        fr = np.frombuffer(raw, np.uint8)[:fw_ * fh_ * 3].reshape(fh_, fw_, 3)
        fr = fr[int(-oy):int(-oy) + H, int(-ox):int(-ox) + W]
        i = int(round((t - t0) * FX_FPS)) + 1
        fx = imread_u(str(dst / f"{i:04d}.jpg"))
        if fx is not None and fx.shape == fr.shape:
            fr = (255 - ((255 - fr.astype(np.uint16)) * (255 - fx.astype(np.uint16)) // 255)).astype(np.uint8)
        cv2.putText(fr, f"{t:.2f}s", (20, 50), 0, 1.4, (0, 255, 255), 3)
        tiles.append(cv2.resize(fr, (W // 2, H // 2)))
    out = folder / "_work" / "bam" / f"thu-{name}-{kind}.jpg"
    imwrite_u(str(out), np.vstack([np.hstack(tiles[i:i + 2]) for i in range(0, len(tiles) - 1, 2)]))
    print(f"Xem thử: {out} (4 khung, {t0:.2f}–{t1:.2f}s gốc). Ưng thì chạy: bam_vat.py ve … {kind}")


# ---------------------------------------------------------------- 3) GẮN KHỐI
def cmd_gan(folder: Path, name: str, idx: int, a):
    d = load_track(folder, name)
    px, py = nums(opt(a, "--diem", str, "0.5,0.5"))
    plan = json.loads((folder / "plan.json").read_text(encoding="utf-8"))
    els = plan.get("elements") or []
    if not (0 <= idx < len(els)) or not els[idx]:
        raise SystemExit(f"Không có khối #{idx}")
    pts = []
    step = max(1, int(round(d["fps"] / 30)))
    for i in range(0, len(d["box"]), step):
        x, y, w, h, _ = d["box"][i]
        pts.append([round(d["t0"] + i / d["fps"], 3), round(x + w * px, 1), round(y + h * py, 1)])
    els[idx]["trackPts"] = pts
    (folder / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Đã gắn khối #{idx} ({els[idx].get('type')}) vào '{name}': {len(pts)} mẫu. Khối dời theo vật từ vị trí lúc bắt đầu.")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 3 or a[0] not in ("do", "ve", "gan", "thu"):
        sys.exit(__doc__)
    folder = Path(a[1]).resolve()
    try:
        from tiendo import stop_guard
        stop_guard(folder)
    except ImportError:
        pass
    if a[0] == "do":
        cmd_do(folder, a[2], a[3:])
    elif a[0] in ("ve", "thu"):
        if len(a) < 4:
            sys.exit(__doc__)
        (cmd_ve if a[0] == "ve" else cmd_thu)(folder, a[2], a[3], a[4:])
    else:
        if len(a) < 4:
            sys.exit(__doc__)
        cmd_gan(folder, a[2], int(a[3]), a[4:])
