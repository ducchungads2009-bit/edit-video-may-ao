"""Giao diện quản lý video (chạy trên trình duyệt, không cần API).
Chạy:  python scripts/gui.py      -> mở http://localhost:8765
"""
import json
import os
import re
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import khong_cua_so  # noqa: E402,F401 — Windows: tiến trình con chạy ẩn, không chớp cửa sổ đen
from prepare import AUDIO_EXT, MUSIC_NAMES, VOICE_NAMES, find_music, find_voice, list_clips  # noqa: E402
import tiendo  # noqa: E402
import phongcach  # noqa: E402
import sfx as sfxmod  # noqa: E402
import thuong_hieu  # noqa: E402
import khung as khungmod  # noqa: E402
import claude_api  # noqa: E402 — chat với Claude qua API ngay trong tool
from flask import Flask, abort, jsonify, request, send_file, send_from_directory

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parent.parent
SETTINGS = ROOT / "settings.json"
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".webm"}
IMG_EXT = {".jpg", ".jpeg", ".png", ".webp"}
PY = sys.executable
if os.name == "nt" and Path(PY).name.lower() == "pythonw.exe" and (Path(PY).parent / "python.exe").exists():
    # app mở bằng biểu tượng chạy pythonw (không có cửa sổ dòng lệnh): việc nặng chạy bằng python.exe ẩn (CREATE_NO_WINDOW,
    # khong_cua_so.py) để ffmpeg / node nó gọi dùng chung cửa sổ ẩn đó — không chớp cửa sổ đen
    PY = str(Path(PY).parent / "python.exe")

app = Flask(__name__, static_folder=None)


# ---------- cài đặt ----------
def settings() -> dict:
    s = json.loads(SETTINGS.read_text(encoding="utf-8")) if SETTINGS.exists() else {}
    s.setdefault("workspace", str(ROOT / "cho-edit"))
    return s


def save_settings(s: dict):
    SETTINGS.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")


def ws() -> Path:
    p = Path(settings()["workspace"])
    p.mkdir(parents=True, exist_ok=True)
    return p


def vdir(name: str) -> Path:
    p = (ws() / name).resolve()
    if p.parent != ws().resolve() or not p.is_dir():
        abort(404)
    return p


def safe(folder: Path, rel: str) -> Path:
    p = (folder / rel).resolve()
    if folder.resolve() not in p.parents and p != folder.resolve():
        abort(400)
    return p


def main_video(folder: Path):
    vids = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXT and p.stem != "final")
    return vids[0] if vids else None


def read(p: Path, default=""):
    return p.read_text(encoding="utf-8") if p.exists() else default


def needed(folder: Path):
    items = []
    for line in read(folder / "can-tim.md").splitlines():
        m = re.match(r"\s*[-*]\s*`?(assets/\S+?\.[A-Za-z0-9]+)`?\s*[—–:-]*\s*(.*)", line)
        if m:
            fp = folder / m.group(1)
            if not fp.exists() and fp.parent.exists():
                alt = sorted(fp.parent.glob(fp.stem + ".*"))
                fp = alt[0] if alt else fp
            items.append({"path": m.group(1), "desc": m.group(2).strip(), "ok": fp.exists(),
                          "file": fp.relative_to(folder).as_posix() if fp.exists() else None})
    return items


def status(folder: Path):
    if job["running"] and job["folder"] == folder.name:
        return "dang-lam", "Đang chạy · " + tiendo.LABEL.get(job["action"], job["action"])
    c = claude_prog(folder)
    if c:
        return "dang-lam", f"Claude: {c['buoc']}"
    if (folder / "final.mp4").exists():
        miss = [n for n in needed(folder) if not n["ok"]]
        return ("thieu-anh", "Xong (còn thiếu ảnh)") if miss else ("xong", "Đã xong")
    if (folder / "plan.json").exists():
        return "co-plan", "Có kịch bản, chưa render"
    if (folder / "outline.md").exists():
        return "co-dan-y", "Có dàn ý"
    if (folder / "_work" / "words.json").exists():
        return "da-chuan-bi", "Đã chuẩn bị"
    if find_voice(folder):
        return "moi", "Mới · có voice"
    return "moi", "Mới"


# ---------- tiến độ ----------
def _json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def may_prog(folder: Path):
    """tiến độ việc máy đang chạy cho dự án này (None nếu không chạy)."""
    if not (job["running"] and job["folder"] == folder.name):
        return None
    d = _json(folder / "_work" / "tien-do-may.json")
    if not d or not d.get("running") or time.time() - d.get("updated", 0) > 120 or d.get("action") != job["action"]:
        # script chưa kịp ghi (hoặc việc không tự báo): ước lượng theo thời gian
        el = time.time() - job.get("t0", time.time())
        est = tiendo.estimate(job["action"], tiendo._video_sec(folder))
        return {"action": job["action"], "label": tiendo.LABEL.get(job["action"], job["action"]),
                "pct": round(min(0.95, el / max(1, est)), 3), "eta": round(max(5, est - el)), "elapsed": round(el), "msg": ""}
    # bù khoảng thời gian từ lần ghi cuối
    d["eta"] = max(1, round(d.get("eta", 0) - (time.time() - d["updated"])))
    return d


def claude_prog(folder: Path):
    d = _json(folder / "_work" / "tien-do.json")
    if not d or not d.get("dang_lam") or time.time() - d.get("cap_nhat", 0) > 45 * 60:
        return None
    k = d["buoc_so"]
    vs = tiendo._video_sec(folder)
    in_step = time.time() - d.get("bat_dau_buoc", time.time())
    cur = tiendo.step_estimate(k, vs)
    rest = sum(tiendo.step_estimate(j, vs) for j in range(k + 1, len(tiendo.STEPS) + 1))
    m = may_prog(folder)
    if m and k == len(tiendo.STEPS):  # đang xuất: dùng số thật của bộ dựng
        left = m["eta"]
    else:
        left = max(cur * 0.15, cur - in_step) + rest
    done = sum(tiendo.step_estimate(j, vs) for j in range(1, k)) + min(in_step, cur * 0.9)
    return {"buoc_so": k, "buoc": d["buoc"], "cac_buoc": d.get("cac_buoc", tiendo.STEPS), "con_lai": round(left),
            "pct": round(done / max(1, done + left), 3), "da_chay": round(time.time() - d.get("bat_dau", time.time()))}


def batch_prog():
    d = _json(ws() / "_tien-do-chung.json")
    if not d or not d.get("dang_lam") or time.time() - d.get("cap_nhat", 0) > 3 * 3600:
        return None
    # trừ phần dự án hiện tại đã làm
    cur = claude_prog(ws() / d["du_an"]) if d.get("du_an") and (ws() / d["du_an"]).is_dir() else None
    per = sum(tiendo.step_estimate(j, 60) for j in range(1, len(tiendo.STEPS) + 1))
    left = (cur["con_lai"] if cur else per) + per * max(0, d["tong"] - d["so"])
    return {"so": d["so"], "tong": d["tong"], "du_an": d.get("du_an"), "con_lai": round(left),
            "pct": round(((d["so"] - 1) + (cur["pct"] if cur else 0)) / max(1, d["tong"]), 3)}


# ---------- hàng đợi lệnh ----------
job = {"running": False, "folder": None, "action": None, "log": "", "ok": None, "queue": [], "proc": None, "stopped": False}
lock = threading.Lock()


def _run(folder: str, action: str, args: list, cb=None):
    with lock:
        job.update(running=True, folder=folder, action=action, log="", ok=None, stopped=False, t0=time.time())
    f = str(ws() / folder)
    cmds = {
        "prepare": [PY, "scripts/prepare.py", f, *(["--tho"] if args[:1] == ["--tho"] else [])],  # --tho: chỉ ghép để dựng thô
        "xongtho": [PY, "scripts/xong_tho.py", f, *(["--cat-lang"] if "--cat-lang" in args else [])],  # xong dựng thô -> xuất bản thô + chuẩn bị đầy đủ
        "check": [PY, "scripts/render.py", f, "--check", ",".join(args) or "2,10,20"],
        # render: chỉ nhận thêm --copy-to "<file.mp4>" (lưu thêm 1 bản ra thư mục người dùng chọn)
        "render": [PY, "scripts/render.py", f, *(args[:2] if args[:1] == ["--copy-to"] and len(args) >= 2 else []),
                   *[a for a in args if a in ("--nhap", "--cham")]],  # --nhap: bản nháp 540p (_work/nhap.mp4)
        "stock": [PY, "scripts/stock.py", "get", f, *args],
        "stockurl": [PY, "scripts/stock.py", "url", f, *args],
        "stocksearch": [PY, "scripts/stock.py", "search", f, *args],  # tìm stock bằng mạng của máy thật (Openverse: --ov)
        "bando": [PY, "scripts/ban_do.py", f, *args],  # toạ độ + đường đi cho khối bản đồ (cần mạng của máy thật)
        "nhac": [PY, "scripts/nhac.py", f, *args],  # tìm / tải nhạc nền (Openverse, mạng của máy thật)
        "trim": [PY, "scripts/trim.py", f],
        "assemble": [PY, "scripts/assemble.py", f],
        "style": [PY, "scripts/style.py", f],
        "stylepreview": [PY, "scripts/phongcach.py", "anh", *(args[:1] or [""])],  # vẽ ảnh minh họa bộ phong cách
        "tachnguoi": [PY, "scripts/tach_nguoi.py", f, *(args[:2] if args[:1] == ["--plan"] else [])],  # tách người cho các khối "sau người"
        "mat": [PY, "scripts/mat.py", f],  # dò vùng mặt (xếp chữ tránh mặt)
        "tts": [PY, "scripts/tts.py", f, *args],  # giọng đọc AI (VieNeu "vn:<tên>", giọng mẫu "mau:<file>")
        "videoai": [PY, "scripts/video_ai.py", "moi", f, *args],  # video không cần clip: kịch bản -> giọng -> prepare
        "dofont": [PY, "scripts/do_font.py", f, *args],  # dò font + màu chữ từ video mẫu (học phong cách)
        "hoc": [PY, "scripts/hoc_chuyen_dong.py", *args],  # học chuyển động: tach / web / chup / so / easing (đường dẫn tính từ thư mục tool)
        "canhai": [PY, "scripts/canh_ai.py", *(args[:1] or ["kiem"]), f, *args[1:]],  # cảnh AI: moi / thu / kiem
        # hiệu ứng Blender: cai (tải Blender 1 lần) | thu / dung <hiệu ứng> --ten … --giay … --data '{…}'
        "blender": [PY, "scripts/blender_fx.py", "cai"] if args[:1] == ["cai"] else [PY, "scripts/blender_fx.py", *(args[:1] or ["may"]), *([f, *args[1:]] if args[:1] in (["thu"], ["dung"]) else [])],
        "fontmoi": [PY, "scripts/font_moi.py", *args],  # cài font Google có tiếng Việt (lay "<Tên>") / tải .ttf
        "dai": [PY, "scripts/video_dai.py", *(args[:1] if args[:1] and args[0] in ("ghep", "de", "nhap", "thay", "soat", "kiem", "kho", "xem", "ungvien", "tulieu", "khonhac") else ["kiem"]), f,
                *[a for a in args[1:2] if not a.startswith("-") and ".." not in a]],  # VIDEO DÀI NGANG: ghép MC + voice / nhập bảng dựng / thay cảnh
        "bamvat": [PY, "scripts/bam_vat.py", args[0] if args[:1] and args[0] in ("do", "ve", "gan", "thu") else "do", f, *args[1:]],  # bám vật + hiệu ứng theo vật
        "doiao": [PY, "scripts/doi_ao.py", f, *args],  # đổi áo người nói (tách vùng áo, giữ nếp vải)
        "sanvfx": [PY, "scripts/san_vfx.py", f, *args],
        "chuvfx": [PY, "scripts/chu_vfx.py", f, *args],  # chữ VFX (cháy, điện, hạt, neon, quét, glitch)  # tự săn khoảnh khắc VFX cho chế độ sáng tạo
        "raea": [PY, "scripts/raea_thu.py", *(args[:1] or ["may"]), *([f] if args[:1] == ["do"] else [])],  # thử engine raea (GPU): cai / may / do
        "tay": [PY, "scripts/tay.py", f, *[x for k, x in enumerate(args) if x in ("--khoi", "--tu", "--den") or (k and args[k - 1] in ("--khoi", "--tu", "--den"))]],  # dò tay cho màn hình 3D
        "chemo": [PY, "scripts/che_mo.py", f, *[a for a in args if a in ("--khong-ghi",)],  # dò biển số / mã QR để che mờ
                  *(["--fps", str(max(1, min(12, int(float(args[args.index("--fps") + 1])))))] if "--fps" in args and args.index("--fps") + 1 < len(args) else [])],
    }
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    grp = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    p = subprocess.Popen(cmds[action], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,
                         text=True, encoding="utf-8", errors="replace", bufsize=1, **grp)
    with lock:
        job["proc"] = p
    for line in p.stdout:
        with lock:
            # Remotion in tiến độ liên tục -> chỉ giữ dòng cuối của mỗi loại
            job["log"] = (job["log"] + line)[-20000:]
    p.wait()
    with lock:
        if job["stopped"]:
            job["log"] += "\n⏹ Đã dừng theo yêu cầu.\n"
        job.update(running=False, ok=p.returncode == 0 and not job["stopped"], proc=None)
        nxt = job["queue"].pop(0) if job["queue"] else None
        res = (job["ok"], job["log"])
    if cb:
        try:
            cb(*res)
        except Exception:  # noqa
            pass
    if nxt:
        _run(*nxt)


def stop_job():
    """Dừng việc đang chạy (cả các tiến trình con: node, trình duyệt dựng hình, ffmpeg)."""
    with lock:
        p = job.get("proc")
        if not (job["running"] and p):
            return False
        job["stopped"] = True
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
        else:
            import signal
            os.killpg(p.pid, signal.SIGTERM)
    except Exception:  # noqa
        p.kill()
    return True


def enqueue(folder, action, args, cb=None, front=False):
    """front=True: chen lên đầu hàng chờ (xuất video từ trình chỉnh sửa — người dùng đang chờ đúng video này)"""
    with lock:
        if job["running"]:
            # bỏ trùng: cùng dự án + cùng việc đã chờ sẵn -> thay bằng yêu cầu mới (không xuất 2 lần)
            job["queue"] = [q for q in job["queue"] if not (q[0] == folder and q[1] == action and q[3] is None)]
            if front:
                job["queue"].insert(0, (folder, action, args, cb))
            else:
                job["queue"].append((folder, action, args, cb))
            return "queued"
    threading.Thread(target=_run, args=(folder, action, args, cb), daemon=True).start()
    return "started"


# ---------- "nhờ máy chạy": Claude (chạy trong máy ảo / nơi khác) gửi việc nặng cho giao diện chạy thẳng trên máy ----------
# Claude ghi _cache/nho-may/<id>.json {"folder": tên dự án, "action", "args"}; giao diện chạy bằng hàng đợi như nút bấm,
# xong ghi <id>.xong.json {"ok", "log"}. _cache/may.json = nhịp sống của giao diện (để scripts/nho_may.py biết có máy nhận việc).
RELAY = ROOT / "_cache" / "nho-may"
RELAY_OK = ("prepare", "check", "render", "stock", "stocksearch", "stockurl", "bando", "nhac", "trim", "assemble", "style", "tachnguoi", "mat", "xongtho", "chemo", "tay", "tts", "videoai", "canhai", "hoc", "dofont", "blender", "fontmoi", "raea", "dai", "bamvat", "doiao", "sanvfx", "chuvfx")


def _relay_loop():
    import platform as _pf
    RELAY.mkdir(parents=True, exist_ok=True)
    beat = ROOT / "_cache" / "may.json"
    while True:
        try:
            with lock:
                busy = {"running": job["running"], "folder": job["folder"], "action": job["action"], "queue": len(job["queue"])}
            beat.write_text(json.dumps({"t": time.time(), "os": _pf.system(), "pid": os.getpid(), **busy}), encoding="utf-8")
            for rq in sorted(RELAY.glob("*.json")):
                if rq.name.endswith((".xong.json", ".nhan.json")):
                    continue
                rid = rq.stem
                try:
                    d = json.loads(rq.read_text(encoding="utf-8"))
                except Exception:
                    continue  # đang ghi dở
                rq.replace(RELAY / f"{rid}.nhan.json")
                name, action = Path(str(d.get("folder", ""))).name, d.get("action")
                out = RELAY / f"{rid}.xong.json"
                if action not in RELAY_OK or not name or not (ws() / name).is_dir():
                    out.write_text(json.dumps({"ok": False, "log": f"Yêu cầu không hợp lệ: {action} / {name}"}, ensure_ascii=False), encoding="utf-8")
                    continue

                def done(ok, log, out=out, rid=rid):
                    out.write_text(json.dumps({"ok": ok, "log": log[-6000:]}, ensure_ascii=False), encoding="utf-8")
                    (RELAY / f"{rid}.nhan.json").unlink(missing_ok=True)

                enqueue(name, action, [str(a) for a in d.get("args", [])], done)
            # dọn kết quả cũ (> 1 ngày)
            for old in RELAY.glob("*.xong.json"):
                if time.time() - old.stat().st_mtime > 86400:
                    old.unlink(missing_ok=True)
        except Exception as e:  # noqa
            print("[nho-may]", e)
        time.sleep(1)


# ---------- bản quyền: mã kích hoạt ----------
import kich_hoat  # noqa: E402
_kh = {"t": 0, "s": None}


def kh_status(force=False):
    if force or not _kh["s"] or time.time() - _kh["t"] > 120:
        _kh.update(t=time.time(), s=kich_hoat.status())
    return _kh["s"]


_KH_OPEN = ("/api/license", "/brand/", "/gui-fonts/", "/favicon")


@app.before_request
def _kh_guard():
    pth = request.path
    if pth == "/" or pth.startswith(_KH_OPEN):
        return None
    if not kh_status()["ok"]:
        if pth.startswith("/api/") or pth.startswith("/file/"):
            return jsonify(error="Chưa kích hoạt bản quyền: " + kh_status()["msg"], license=False), 403
        from flask import redirect
        return redirect("/")
    return None


@app.get("/api/license")
def license_get():
    s = dict(kh_status(force=True))
    s["owner"] = s.get("chu", False)
    return jsonify(s)


@app.post("/api/license/activate")
def license_activate():
    r = kich_hoat.activate((request.json or {}).get("ma", ""))
    _kh.update(t=time.time(), s=kich_hoat.status() if r.get("ok") else _kh["s"])
    return jsonify(r)


@app.post("/api/license/issue")
def license_issue():
    """CHỈ máy người bán (có _ban-quyen/khoa-rieng.pem): cấp mã cho 1 mã máy"""
    if not kich_hoat.OWNER_KEY.exists():
        abort(403)
    import datetime as _dt
    import cap_ma
    d = request.json or {}
    han = None if d.get("vinhVien") else (_dt.date.fromisoformat(d["den"]) if d.get("den") else _dt.date.today() + _dt.timedelta(days=int(d.get("ngay") or 30)))
    try:
        code = cap_ma.cap(d.get("may", ""), han, d.get("ten", ""))
    except Exception as e:  # noqa
        return jsonify(error=str(e)), 400
    return jsonify(ma=code, han=han.isoformat() if han else None)


@app.get("/api/license/issued")
def license_issued():
    if not kich_hoat.OWNER_KEY.exists():
        abort(403)
    import csv
    import cap_ma
    rows = list(csv.DictReader(cap_ma.LOG.open(encoding="utf-8"))) if cap_ma.LOG.exists() else []
    return jsonify(rows=rows[::-1][:200])


# ---------- API ----------
@app.get("/")
def index():
    r = send_from_directory(ROOT / "gui", "index.html")
    r.headers["Cache-Control"] = "no-store"  # cập nhật tool xong mở lại là thấy giao diện mới, không lấy bản cũ
    return r


@app.get("/api/settings")
def get_settings():
    s = settings()
    brand = json.loads(read(ROOT / "brand.json", "{}") or "{}")
    hwinfo = None
    try:
        import hw
        n = hw.cores()
        hwinfo = {"cores": n, "enc": hw.encoder(), "conc": s.get("renderConcurrency") or (n if n <= 4 else min(n - 1, 10))}
    except Exception:
        pass
    return jsonify({"workspace": s["workspace"], "pixabayKey": s.get("pixabayKey", ""), "theme": brand.get("theme", {}),
                    "hwEncode": s.get("hwEncode", True), "renderGl": s.get("renderGl"), "renderConcurrency": s.get("renderConcurrency"), "xuatHQ": s.get("xuatHQ", True) is not False,
                    "hw": hwinfo, "defaultStyle": s.get("defaultStyle", ""), "mucChuDong": s.get("mucChuDong", 3), "ttsApi": _tts_public(s) if features()["voiceClone"] else None, "features": features(), "claudeApi": claude_api.public_cfg(), "selfUpdate": _self_update_info(), "styles": [[x["name"], x["ten"]] for x in phongcach.list_styles()]})


@app.post("/api/settings")
def post_settings():
    d = request.json
    s = settings()
    for k in ("workspace", "pixabayKey"):
        if k in d:
            s[k] = d[k].strip()
    if "mucChuDong" in d:  # mức chủ động mặc định 1–5 (huong-dan/muc-chu-dong.md)
        try:
            s["mucChuDong"] = max(1, min(5, int(d["mucChuDong"])))
        except (TypeError, ValueError):
            pass
    if "defaultStyle" in d:  # phong cách dùng khi dự án không chọn gì
        if d["defaultStyle"]:
            s["defaultStyle"] = d["defaultStyle"]
        else:
            s.pop("defaultStyle", None)
    for k in ("hwEncode", "renderGl", "renderConcurrency"):  # tăng tốc
        if k in d:
            if d[k] is None:
                s.pop(k, None)
            else:
                s[k] = d[k]
    if "xuatHQ" in d:  # xuất chất lượng cao (mặc định bật -> chỉ ghi khi tắt)
        if d["xuatHQ"] is False:
            s["xuatHQ"] = False
        else:
            s.pop("xuatHQ", None)
    if "hwEncode" in d:
        (ROOT / "_cache" / "hw.json").unlink(missing_ok=True)
    if isinstance(d.get("ttsApi"), dict) and features()["voiceClone"]:  # giọng đọc AI qua API — key để trống = giữ key cũ
        t, n = dict(s.get("ttsApi") or {}), d["ttsApi"]
        if (n.get("key") or "").strip():
            t["key"] = n["key"].strip()
        if n.get("clearKey"):
            t.pop("key", None)
        if isinstance(n.get("voices"), list):
            t["voices"] = [{"id": str(v.get("id", "")).strip()[:80], "name": str(v.get("name", "")).strip()[:60]} for v in n["voices"] if str(v.get("id", "")).strip()][:30]
        for k in ("mode", "default"):
            if k in n:
                t[k] = str(n[k] or "")
        s["ttsApi"] = t
    if isinstance(d.get("claudeApi"), dict):  # Claude API — key để trống = giữ key cũ
        t, n = dict(s.get("claudeApi") or {}), d["claudeApi"]
        if (n.get("key") or "").strip():
            t["key"] = n["key"].strip()
        if n.get("clearKey"):
            t.pop("key", None)
        if n.get("mode") in ("app", "api", "codex", "antigravity"):
            t["mode"] = n["mode"]
        if n.get("model") in [m for m, _ in claude_api.MODELS]:
            t["model"] = n["model"]
        if "maxRunUsd" in n:
            try:
                t["maxRunUsd"] = max(0.0, min(100.0, float(n["maxRunUsd"] or 0)))
            except (TypeError, ValueError):
                pass
        s["claudeApi"] = t
    save_settings(s)
    if "theme" in d:
        (ROOT / "brand.json").write_text(json.dumps({"theme": d["theme"]}, ensure_ascii=False, indent=1), encoding="utf-8")
    return jsonify(ok=True)


def organize():
    """Video để thẳng trong thư mục gốc -> tự tạo folder riêng cho từng file."""
    import shutil
    for f in list(ws().iterdir()):
        if f.is_file() and f.suffix.lower() in VIDEO_EXT:
            d = ws() / f.stem
            n = 2
            while d.exists() and main_video(d):
                d = ws() / f"{f.stem}-{n}"; n += 1
            (d / "assets").mkdir(parents=True, exist_ok=True)
            shutil.move(str(f), str(d / ("video" + f.suffix.lower())))


def split_folder(folder: Path):
    """Folder chứa nhiều video -> tách mỗi file ra 1 folder (giữ file đầu tiên tại chỗ)."""
    import shutil
    vids = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXT and p.stem != "final")
    made = []
    for v in vids[1:]:
        d = ws() / f"{folder.name}-{v.stem}"
        (d / "assets").mkdir(parents=True, exist_ok=True)
        shutil.move(str(v), str(d / ("video" + v.suffix.lower())))
        if (folder / "brief.txt").exists():
            shutil.copyfile(folder / "brief.txt", d / "brief.txt")
        made.append(d.name)
    return made


@app.post("/api/video/<name>/split")
def split(name):
    return jsonify(ok=True, made=split_folder(vdir(name)))


@app.get("/api/videos")
def videos():
    organize()
    out = []
    for f in sorted(p for p in ws().iterdir() if p.is_dir() and not p.name.startswith((".", "_"))):
        code, label = status(f)
        try:  # sửa lần cuối (để sắp "gần đây" trên trang chủ)
            mt = max([f.stat().st_mtime] + [(f / x).stat().st_mtime for x in ("plan.json", "final.mp4", "brief.txt", "outline.md") if (f / x).exists()])
        except OSError:
            mt = 0
        out.append({"name": f.name, "status": code, "label": label, "path": str(f), "mtime": mt,
                    "thumb": "_work/sheet.jpg" if (f / "_work" / "sheet.jpg").exists() else None,
                    "final": (f / "final.mp4").exists(), "plan": (f / "plan.json").exists(),
                    "needed": sum(1 for n in needed(f) if not n["ok"]), "may": may_prog(f), "claude": claude_prog(f)})
    return jsonify(workspace=str(ws()), videos=out, batch=batch_prog(), styles=phongcach.list_styles(),
                   components=[[c[0], c[1]] for c in phongcach.COMPONENTS])


def exports_of(f: Path) -> list:
    """các bản đã xuất ra ngoài dự án (mới nhất trước), chỉ những file còn tồn tại"""
    L = json.loads(read(f / "_work" / "da-xuat.json", "[]") or "[]")
    return [x for x in reversed(L) if x.get("path") and Path(x["path"]).exists()]


DAI_AUD = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".opus"}


def dai_info(f: Path) -> dict:
    """VIDEO DÀI NGANG (scripts/video_dai.py): kịch bản / giọng đọc (+ .srt) / video MC đang có trong dự án + tình trạng ghép, nhập bảng"""
    fs = [p for p in sorted(f.iterdir()) if p.is_file() and not p.name.startswith((".", "_"))]
    kb = next((p.name for p in fs if p.suffix.lower() in (".txt", ".docx", ".md") and p.stem.lower().startswith(("kich-ban", "kichban", "kich_ban", "script"))), None)
    srt = {p.stem.lower(): p.name for p in fs if p.suffix.lower() == ".srt"}
    giong = [{"f": p.name, "srt": srt.get(p.stem.lower()) or srt.get(p.name.lower())} for p in fs
             if p.suffix.lower() in DAI_AUD and not p.stem.lower().startswith(("nhac", "music", "bgm"))]
    mc = [{"f": p.name, "srt": srt.get(p.stem.lower()) or srt.get(p.name.lower())} for p in fs
          if p.suffix.lower() in VIDEO_EXT and not p.stem.lower().startswith(("final", "nhap"))]
    d = {"kb": kb, "giong": giong, "mc": mc}
    if kb and kb.lower().endswith(".txt"):
        try:
            d["kbText"] = (f / kb).read_text(encoding="utf-8", errors="replace")[:300000]
        except Exception:  # noqa
            pass
    doan = f / "_work" / "dai" / "doan.json"
    if doan.exists():
        try:
            ds = json.loads(doan.read_text(encoding="utf-8"))
            d["ghep"] = {"tong": round(ds[-1]["e"], 1), "mc": round(sum(x["e"] - x["s"] for x in ds if x["loai"] == "mc"), 1)}
        except Exception:  # noqa
            pass
    d["bang"] = (f / "_work" / "dai" / "bang.txt").exists()
    try:  # tư liệu riêng của dự án (assets/cua-ban/ + thư mục ngoài đã đặt)
        ds_ = [f / "assets" / "cua-ban"]
        gp = f / "_work" / "dai" / "tu-lieu-goc.json"
        if gp.exists():
            ds_.append(Path(json.loads(gp.read_text(encoding="utf-8")).get("goc") or ""))
        d["tuLieu"] = sum(1 for x in ds_ if str(x) and x.is_dir() for p in x.rglob("*") if p.is_file() and not p.name.startswith((".", "_"))
                          and p.suffix.lower() in IMG_EXT | VIDEO_EXT | {".heic", ".heif"})
        d["tuLieuNgoai"] = str(ds_[1]) if len(ds_) > 1 else ""
    except Exception:  # noqa
        pass
    try:
        d["phongCach"] = json.loads((f / "_work" / "dai" / "phong-cach.json").read_text(encoding="utf-8")).get("ten", "")
    except Exception:  # noqa
        pass
    return d


@app.get("/api/video/<name>")
def video(name):
    f = vdir(name)
    mv = main_video(f)
    assets = []
    if (f / "assets").exists():
        for p in sorted((f / "assets").rglob("*")):
            if p.is_file() and p.suffix.lower() in IMG_EXT | VIDEO_EXT and not p.name.startswith("_pick_"):
                assets.append(p.relative_to(f).as_posix())
    picks = []
    stock = f / "assets" / "stock"
    if stock.exists():
        for pj in sorted(stock.glob("_pick_*.json")):
            n = pj.stem[len("_pick_"):]
            picks.append({"name": n, "sheet": f"assets/stock/_pick_{n}.jpg", "count": len(json.loads(pj.read_text(encoding="utf-8")))})
    info = json.loads(read(f / "_work" / "info.json", "{}") or "{}")
    code, label = status(f)
    clips = [c.relative_to(f).as_posix() for c in list_clips(f)]
    cut = json.loads(read(f / "cut.json", "{}") or "{}").get("cut", [])
    voice, music = find_voice(f), find_music(f)
    footage = [p.relative_to(f).as_posix() for p in sorted((f / "_work").glob("footage_*.jpg"))] if (f / "_work").exists() else []
    return jsonify({
        "clips": clips, "clipNotes": clip_notes(f), "clipInfo": clip_info(f) if len(clips) > 1 else [], "cut": cut, **ref_info(f),
        "mine": [p.relative_to(f).as_posix() for p in sorted((f / "assets" / "cua-ban").iterdir())
                 if p.is_file() and p.suffix.lower() in IMG_EXT | VIDEO_EXT] if (f / "assets" / "cua-ban").is_dir() else [],
        "mineNotes": mine_notes(f), "kieuChu": _kieu_chu(f), "brandMark": _brand_state(f), "kichBanVoice": read(f / "kich-ban-voice.txt", ""), "viTri": json.loads(read(f / "vi-tri.json", "null") or "null"), "format": khungmod.get(f), "durFull": json.loads(read(f / "_work" / "info_full.json", "{}") or "{}").get("durationSec"),
        "srcVideo": info.get("video") if info.get("video") and (f / info["video"]).exists() else (clips[0] if clips else None),
        "name": name, "status": code, "label": label, "info": info,
        "video": mv.name if mv else None, "final": (f / "final.mp4").exists(),
        "finalPath": str(f / "final.mp4"), "exports": exports_of(f), "nhap": (f / "_work" / "nhap.mp4").exists(),
        "exportDir": settings().get("exportDir") or str(ROOT / "da-xuat"),
        "check": (f / "_work" / "check.jpg").exists(), "sheet": (f / "_work" / "sheet.jpg").exists(),
        "brief": read(f / "brief.txt"), "muc": (json.loads(read(f / "muc.json", "null") or "null") or {}).get("muc"), "outline": read(f / "outline.md"), "plan": read(f / "plan.json"),
        "dungNhip": json.loads(read(f / "dung-nhip.json", "null") or "null"),
        "musicFiles": _music_files(f), "dai": dai_info(f),
        "nhac": json.loads(read(f / "nhac.json", "null") or "null"),
        "transcript": read(f / "_work" / "transcript.txt"), "needed": needed(f), "assets": assets, "picks": picks,
        "path": str(f), "voice": voice.name if voice else None, "music": music.name if music else None,
        "mode": info.get("mode"), "assembled": info.get("video") == "_work/edit.mp4",
        "canh": read(f / "canh.json"), "footage": footage, "report": read(f / "bao-cao.md"), "moTa": read(f / "mo-ta-youtube.txt"),
        "may": may_prog(f), "claude": claude_prog(f),
    })


def _music_files(f: Path) -> list:
    """file nhạc trong dự án (nhac.* + assets/, trừ giọng đọc / tiếng hiệu ứng) — cho ô chọn nhạc khi dựng theo nhịp"""
    out = [p.name for p in sorted(f.glob("nhac.*")) if p.suffix.lower() in AUD_EXT]
    if (f / "assets").is_dir():
        for p in sorted((f / "assets").rglob("*")):
            if p.is_file() and p.suffix.lower() in AUD_EXT and not ({"giong-doc", "sfx", "_xu-ly"} & set(p.parts)):
                out.append(p.relative_to(f).as_posix())
    return out


@app.get("/file/<name>/<path:rel>")
def file(name, rel):
    p = safe(vdir(name), rel)
    if not p.exists():
        abort(404)
    r = send_file(p, conditional=True)
    r.headers["Cache-Control"] = "no-store"
    return r


@app.post("/api/video/<name>/save")
def save(name):
    f = vdir(name)
    d = request.json
    if d["file"] not in ("brief.txt", "outline.md", "plan.json", "can-tim.md", "thu-tu.txt", "cut.json", "canh.json", "dung-nhip.json", "nhac.json",
                         "kich-ban.txt", "brief.json", "muc.json"):
        abort(400)
    if d["file"] == "kich-ban.txt":  # kịch bản video dài dán tay: chỉ giữ 1 bản kich-ban.*
        for old in f.glob("kich-ban.*"):
            if old.suffix.lower() in (".docx", ".md"):
                old.unlink()
    if d["file"] in ("plan.json", "cut.json", "canh.json", "dung-nhip.json", "brief.json", "muc.json"):
        try:
            json.loads(d["content"])
        except Exception as e:
            return jsonify(ok=False, error=f"plan.json sai cú pháp: {e}"), 400
    tgt = f / d["file"]
    # trình chỉnh sửa gửi kèm "base" = lúc nó nạp plan.json; Claude/tool sửa plan.json sau đó -> báo xung đột, không ghi đè lặng lẽ
    if d["file"] == "plan.json" and d.get("base") is not None and not d.get("force") and tgt.exists() \
            and tgt.stat().st_mtime > float(d["base"]) + 0.5:
        return jsonify(ok=False, conflict=True, mtime=round(tgt.stat().st_mtime, 3),
                       error="plan.json vừa được sửa bên ngoài (Claude) sau khi bạn mở trình chỉnh sửa"), 409
    tgt.write_text(d["content"], encoding="utf-8")
    if d["file"] == "plan.json":
        try:  # người dùng đã dựng thô -> lời thoại bản đã cắt (mốc video xuất ra) cho Claude đọc nhanh
            if json.loads(d["content"]).get("roughCut"):
                import dung_tho  # noqa
                dung_tho.build(f)
        except Exception:  # noqa
            pass
    return jsonify(ok=True, mtime=round(tgt.stat().st_mtime, 3))


@app.post("/api/video/<name>/upload")
def upload(name):
    f = vdir(name)
    rel = request.args["path"]
    p = safe(f, rel)
    p.parent.mkdir(parents=True, exist_ok=True)
    # kịch bản video dài: chỉ giữ 1 file kich-ban.* (xoá bản cũ khác đuôi)
    if p.parent == f.resolve() and p.stem.lower() == "kich-ban" and p.suffix.lower() in (".txt", ".docx", ".md"):
        for old in f.glob("kich-ban.*"):
            if old.resolve() != p and old.suffix.lower() in (".txt", ".docx", ".md"):
                old.unlink()
    # voice / nhạc nền: chỉ giữ 1 file (xóa bản cũ khác đuôi)
    if p.parent == f.resolve() and p.suffix.lower() in AUDIO_EXT and p.stem.lower() in VOICE_NAMES + MUSIC_NAMES:
        names = VOICE_NAMES if p.stem.lower() in VOICE_NAMES else MUSIC_NAMES
        for old in f.iterdir():
            if old.is_file() and old.suffix.lower() in AUDIO_EXT and old.stem.lower() in names and old.resolve() != p:
                old.unlink()
    with open(p, "wb") as out:
        while True:
            chunk = request.stream.read(1 << 20)
            if not chunk:
                break
            out.write(chunk)
    if p.parent == f.resolve() and p.suffix.lower() in IMG_EXT:  # ẢNH thả vào chỗ clip quay -> đổi thành 1 clip 5 giây
        try:
            q = img_to_clip(p)
            return jsonify(ok=True, path=q.name)
        except Exception as e:  # noqa
            return jsonify(error=f"Không đổi được ảnh thành clip: {e}"), 400
    return jsonify(ok=True, path=rel)


def img_to_clip(p: Path, sec: float = 5.0) -> Path:
    """ảnh -> clip <tên ảnh>.mp4 dài `sec` giây (đứng yên, có đường tiếng im lặng để ghép với clip khác); xoá ảnh gốc.
    Trong trình chỉnh sửa có thể cắt ngắn / thêm zoom cho đoạn ảnh như clip thường."""
    from PIL import Image, ImageOps
    out = p.with_name(p.name + ".mp4")  # vd "anh 1.jpg" -> "anh 1.jpg.mp4" (giữ tên để ghi chú clip khớp)
    tmp = p.with_name("_tmp_" + p.stem + ".png")
    im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
    w, h = im.size
    box = (1920, 1080) if w > h else (1080, 1920)
    k = min(box[0] / w, box[1] / h, 1.0) if max(w, h) > 0 else 1.0
    im = im.resize((max(2, int(w * k) // 2 * 2), max(2, int(h * k) // 2 * 2)), Image.LANCZOS)
    im.save(tmp)
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-t", f"{sec}", "-i", str(tmp),
                        "-f", "lavfi", "-t", f"{sec}", "-i", "anullsrc=r=48000:cl=stereo",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30",
                        "-c:a", "aac", "-shortest", "-movflags", "+faststart", str(out)], capture_output=True, text=True)
    tmp.unlink(missing_ok=True)
    if r.returncode or not out.exists():
        raise RuntimeError((r.stderr or "")[-300:])
    p.unlink(missing_ok=True)
    return out


@app.post("/api/video/<name>/delete-asset")
def delete_asset(name):
    p = safe(vdir(name), request.json["path"])
    if p.exists() and ("assets" in p.parts or "_mau" in p.parts):
        p.unlink()
        if p.parent.name == "cua-ban":  # bỏ ghi chú của file đã xoá
            n = mine_notes(vdir(name))
            if n.pop(p.name, None) is not None:
                _save_notes(vdir(name), n)
        if "_mau" in p.parts:  # bỏ video mẫu -> bỏ luôn phần phân tích cũ
            import shutil
            shutil.rmtree(p.parent / "_phan-tich", ignore_errors=True)
    return jsonify(ok=True)


# ---------- ghi chú cho tư liệu minh họa của người dùng ----------
def clip_notes(f: Path) -> dict:
    """ghi-chu-clip.json: {tên clip: "lấy đoạn nào / hiện gì trong clip này"} — Claude đọc ở bước Đọc nội dung"""
    try:
        return json.loads((f / "ghi-chu-clip.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


@app.post("/api/video/<name>/clip-note")
def clip_note(name):
    """{"file": "tên clip", "note": "..."} hoặc {"notes": {clip: note, ...}}"""
    f = vdir(name)
    d = request.json or {}
    n = clip_notes(f)
    for k, v in (d.get("notes") or {d.get("file", ""): d.get("note", "")}).items():
        k = Path(k).name
        if not k:
            continue
        if v and v.strip():
            n[k] = v.strip()
        else:
            n.pop(k, None)
    p = f / "ghi-chu-clip.json"
    if n:
        p.write_text(json.dumps(n, ensure_ascii=False, indent=1), encoding="utf-8")
    elif p.exists():
        p.unlink()
    return jsonify(ok=True, notes=n)


def mine_notes(f: Path) -> dict:
    """assets/cua-ban/_ghi-chu.json: {tên file: "hiện ở đâu / dùng thế nào"}"""
    try:
        return json.loads((f / "assets" / "cua-ban" / "_ghi-chu.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_notes(f: Path, notes: dict):
    d = f / "assets" / "cua-ban"
    d.mkdir(parents=True, exist_ok=True)
    notes = {k: v.strip() for k, v in notes.items() if v and v.strip()}
    (d / "_ghi-chu.json").write_text(json.dumps(notes, ensure_ascii=False, indent=1), encoding="utf-8")


@app.post("/api/video/<name>/mine-note")
def mine_note(name):
    """{"file": "tên file trong assets/cua-ban", "note": "..."}  hoặc {"notes": {file: note, ...}}"""
    f = vdir(name)
    d = request.json or {}
    n = mine_notes(f)
    items = d.get("notes") or {d.get("file", ""): d.get("note", "")}
    for k, v in items.items():
        k = Path(str(k)).name
        if k:
            n[k] = v or ""
    _save_notes(f, n)
    return jsonify(ok=True, notes=mine_notes(f))


@app.post("/api/new")
def new():
    name = re.sub(r'[\\/:*?"<>|]', "", request.json["name"]).strip().strip(".")
    if not name:
        abort(400)
    # DỰ ÁN MỚI không bao giờ ghi vào thư mục đã có (vd tên tự lấy theo file video trùng tên dự án cũ) -> thêm -2, -3…
    base, k = name, 2
    while (ws() / name).exists() and not request.json.get("existing"):
        name = f"{base}-{k}"
        k += 1
    (ws() / name / "assets").mkdir(parents=True, exist_ok=True)
    return jsonify(ok=True, name=name, renamed=name != base)


@app.post("/api/video/<name>/cutout")
def cutout_bg(name):
    """trình chỉnh sửa: tách người cho các khúc còn thiếu theo plan CHƯA LƯU (khi dời / thêm khối "sau người")"""
    f = vdir(name)
    pth = f / "_work" / "plan_tach.json"
    pth.parent.mkdir(exist_ok=True)
    pth.write_text(json.dumps(request.json.get("plan") or {}, ensure_ascii=False), encoding="utf-8")
    with lock:
        if job["running"] and job["folder"] == name and job["action"] == "tachnguoi":
            return jsonify(state="running")
    return jsonify(state=enqueue(name, "tachnguoi", ["--plan", str(pth)]))


@app.post("/api/video/<name>/run")
def run(name):
    vdir(name)
    d = request.json
    if d["action"] not in ("prepare", "check", "render", "stock", "trim", "assemble", "style", "mat", "xongtho", "chemo"):
        abort(400)
    return jsonify(state=enqueue(name, d["action"], [str(a) for a in d.get("args", [])], front=bool(d.get("priority"))))


@app.post("/api/job/drop-others")
def job_drop_others():
    """bỏ các việc đang CHỜ của dự án khác (giữ việc của dự án `keep`) — xuất đúng 1 video từ trình chỉnh sửa"""
    keep = (request.json or {}).get("keep")
    with lock:
        n0 = len(job["queue"])
        job["queue"] = [q for q in job["queue"] if q[0] == keep]
        return jsonify(ok=True, dropped=n0 - len(job["queue"]))


@app.post("/api/job/unqueue")
def job_unqueue():
    """bỏ việc ĐANG CHỜ của 1 dự án (không đụng việc đang chạy của dự án khác)"""
    d = request.json or {}
    with lock:
        n0 = len(job["queue"])
        job["queue"] = [q for q in job["queue"] if not (q[0] == d.get("folder") and (not d.get("action") or q[1] == d.get("action")))]
        return jsonify(ok=True, dropped=n0 - len(job["queue"]))


@app.post("/api/job/stop")
def job_stop():
    if request.json and request.json.get("clearQueue"):
        with lock:
            job["queue"].clear()
    return jsonify(ok=stop_job())


@app.post("/api/pick-folder")
def pick_folder():
    """Mở hộp chọn thư mục của máy (Windows / macOS / Linux) — giao diện chạy trên chính máy người dùng."""
    start = (request.json or {}).get("start") or str(Path.home())
    path = None
    try:
        if os.name == "nt":
            ps = ("Add-Type -AssemblyName System.Windows.Forms;"
                  "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
                  "$f=New-Object System.Windows.Forms.FolderBrowserDialog;"
                  "$f.Description='Chọn thư mục lưu video';$f.ShowNewFolderButton=$true;"
                  f"$f.SelectedPath='{start.replace(chr(39), chr(39) * 2)}';"
                  "$t=New-Object System.Windows.Forms.Form -Property @{TopMost=$true};"
                  "if($f.ShowDialog($t) -eq 'OK'){Write-Output $f.SelectedPath}")
            r = subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", ps], capture_output=True,
                               text=True, encoding="utf-8", errors="replace")
            path = r.stdout.strip()
        elif sys.platform == "darwin":
            r = subprocess.run(["osascript", "-e", 'POSIX path of (choose folder with prompt "Chọn thư mục lưu video")'],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            path = r.stdout.strip()
        else:
            r = subprocess.run(["zenity", "--file-selection", "--directory", f"--filename={start}/"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            path = r.stdout.strip()
    except FileNotFoundError:
        try:
            import tkinter
            from tkinter import filedialog
            root = tkinter.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            path = filedialog.askdirectory(initialdir=start, title="Chọn thư mục lưu video")
            root.destroy()
        except Exception:  # noqa
            return jsonify(error="Máy không mở được hộp chọn thư mục — gõ đường dẫn vào ô."), 500
    return jsonify(path=path.rstrip("/") if path and path != "/" else path or None)


@app.post("/api/open-path")
def open_path():
    p = Path(request.json["path"])
    target = p if p.is_dir() else p.parent
    if not target.exists():
        return jsonify(error="Không thấy thư mục"), 404
    if os.name == "nt":
        if p.is_file():
            subprocess.Popen(["explorer", "/select,", str(p)])
        else:
            os.startfile(target)  # noqa
    elif sys.platform == "darwin":
        subprocess.Popen(["open", "-R", str(p)] if p.is_file() else ["open", str(target)])
    else:
        subprocess.Popen(["xdg-open", str(target)])
    return jsonify(ok=True)


@app.post("/api/export-dir")
def export_dir():
    s = settings()
    s["exportDir"] = request.json.get("dir", "")
    save_settings(s)
    return jsonify(ok=True)


@app.get("/api/job")
def get_job():
    with lock:
        log = job["log"]
        # gộp các dòng tiến độ "Rendered x/y" chỉ giữ dòng mới nhất
        lines = [l for l in log.splitlines() if l.strip()]
        compact = []
        for l in lines:
            key = l.split()[0] if l.split() and l.split()[0] in ("Rendered", "Encoded", "Bundling", "Getting") else None
            if key and compact and compact[-1].split()[0] == key:
                compact[-1] = l
            else:
                compact.append(l)
        prog = may_prog(ws() / job["folder"]) if job["running"] and job["folder"] else None
        q = [{"folder": a, "action": b, "label": tiendo.LABEL.get(b, b),
              "est": round(tiendo.estimate(b, tiendo._video_sec(ws() / a)))} for a, b, *_ in job["queue"]]  # mục hàng đợi có thể kèm cb
        wait = (prog["eta"] if prog else 0) + sum(x["est"] for x in q)
        return jsonify(running=job["running"], folder=job["folder"], action=job["action"], ok=job["ok"],
                       log="\n".join(compact[-60:]), queue=len(job["queue"]), queueList=q, prog=prog, wait=round(wait))


@app.post("/api/open-folder/<name>")
def open_folder(name):
    f = vdir(name)
    if os.name == "nt":
        os.startfile(f)  # noqa
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(f)])
    else:
        subprocess.Popen(["xdg-open", str(f)])
    return jsonify(ok=True)


# ---------- video mẫu (phong cách) ----------
def ref_info(folder: Path) -> dict:
    d = folder / "_mau"
    vids = sorted(p for p in d.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXT) if d.is_dir() else []
    pa = d / "_phan-tich" / "phan-tich.json"
    return {"ref": vids[0].relative_to(folder).as_posix() if vids else None,
            "refStats": json.loads(read(pa, "{}") or "{}") if pa.exists() else None,
            "refSheets": [p.relative_to(folder).as_posix() for p in sorted((d / "_phan-tich").glob("khung_*.jpg"))] if vids else [],
            "refFx": [p.relative_to(folder).as_posix() for p in sorted((d / "_phan-tich").glob("hieu-ung_*.jpg"))] if vids else [],
            "refTrans": [p.relative_to(folder).as_posix() for p in sorted((d / "_phan-tich").glob("chuyen-canh_*.jpg"))] if vids else [],
            "refMap": (d / "_phan-tich" / "ban-do.png").relative_to(folder).as_posix() if vids and (d / "_phan-tich" / "ban-do.png").exists() else None,
            "refReport": read(d / "_phan-tich" / "bao-cao-mau.md") if vids else "",
            "refStyle": read(d / "ghi-chu.md") or read(d / "phong-cach.md"),
            "refHasStyle": (d / "phong-cach.json").exists(),
            "styleChosen": _chosen_all(folder), "styles": phongcach.list_styles(),
            "mix": phongcach.mix_of(folder), "components": [[c[0], c[1]] for c in phongcach.COMPONENTS],
            "mauStyle": _mau_brief(folder)}


def _chosen_all(folder: Path) -> str:
    """tên bộ nếu MỌI thành phần lấy từ cùng 1 bộ; '' nếu mặc định; '*' nếu đang trộn"""
    mix = phongcach.mix_of(folder)
    if not mix:
        return ""
    vals = set(mix.values())
    return vals.pop() if len(vals) == 1 and len(mix) == len(phongcach.COMP_IDS) else "*"


def _mau_brief(folder: Path):
    ms = phongcach.mau_style(folder)
    if not ms:
        return None
    return {"comps": [c for c in phongcach.COMP_IDS if phongcach.has_comp(ms, c)], "thanhPhan": phongcach.descs(ms),
            "byClaude": (folder / "_mau" / "phong-cach.json").exists()}


# ---------- clip: thông tin, ảnh nhỏ, thứ tự ----------
def clip_info(folder: Path) -> list:
    """Độ dài + giờ quay của từng clip (lưu tạm trong _work/clipinfo.json theo kích thước & ngày sửa file)."""
    cache_f = folder / "_work" / "clipinfo.json"
    cache = json.loads(read(cache_f, "{}") or "{}")
    out, changed = [], False
    for c in list_clips(folder):
        rel = c.relative_to(folder).as_posix()
        st = c.stat()
        key = f"{rel}|{st.st_size}|{int(st.st_mtime)}"
        if key not in cache:
            r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:format_tags=creation_time",
                                "-of", "json", str(c)], capture_output=True, text=True, encoding="utf-8", errors="replace")
            try:
                d = json.loads(r.stdout or "{}").get("format", {})
            except Exception:
                d = {}
            cache[key] = {"dur": round(float(d.get("duration", 0) or 0), 2),
                          "created": (d.get("tags") or {}).get("creation_time") or time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(st.st_mtime))}
            changed = True
        out.append({"file": rel, **cache[key]})
    if changed and (folder / "_work").exists():
        cache_f.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    return out


@app.get("/api/video/<name>/clip-thumb")
def clip_thumb(name):
    import hashlib
    f = vdir(name)
    c = safe(f, request.args["f"])
    if not c.exists():
        abort(404)
    st = c.stat()
    d = f / "_work" / "thumbs"
    d.mkdir(parents=True, exist_ok=True)
    out = d / (hashlib.md5(f"{c.name}|{st.st_size}|{st.st_mtime}".encode()).hexdigest()[:12] + ".jpg")
    if not out.exists():
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "1", "-i", str(c), "-frames:v", "1",
                        "-vf", "scale=160:-2", "-q:v", "5", str(out)], capture_output=True)
        if not out.exists():  # clip ngắn hơn 1s
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(c), "-frames:v", "1",
                            "-vf", "scale=160:-2", "-q:v", "5", str(out)], capture_output=True)
    if not out.exists():
        abort(404)
    return send_file(out)


def _main_video(f: Path):
    info = json.loads(read(f / "_work" / "info.json", "{}") or "{}")
    v = f / info.get("video", "")
    return (v, float(info.get("durationSec") or 0)) if info.get("video") and v.is_file() else (None, 0)


_strip_lock = threading.Lock()


@app.get("/api/video/<name>/strip")
def strip(name):
    """dải khung hình của video chính (1 khung/giây, 32x56) cho track video trên timeline — kiểu CapCut"""
    f = vdir(name)
    v, dur = _main_video(f)
    if not v:
        abort(404)
    out = f / "_work" / "strip.jpg"
    with _strip_lock:
        if not out.exists() or out.stat().st_mtime < v.stat().st_mtime:
            n = max(1, int(dur + 0.999))
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(v), "-vf", f"fps=1,scale=32:56:force_original_aspect_ratio=increase,crop=32:56,tile={n}x1",
                            "-frames:v", "1", "-q:v", "6", str(out)], capture_output=True)
    if not out.exists():
        abort(404)
    return send_file(out, max_age=3600)


@app.get("/api/video/<name>/wave")
def wave(name):
    """sóng âm tiếng gốc của video chính (20 px / giây) cho track video trên timeline"""
    f = vdir(name)
    v, dur = _main_video(f)
    if not v:
        abort(404)
    out = f / "_work" / "wave.png"
    with _strip_lock:
        if not out.exists() or out.stat().st_mtime < v.stat().st_mtime:
            w = max(20, min(30000, int(dur * 20)))
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(v), "-filter_complex",
                            f"aformat=channel_layouts=mono,showwavespic=s={w}x40:colors=#7fe3ea:scale=sqrt", "-frames:v", "1", str(out)], capture_output=True)
    if not out.exists():
        abort(404)
    return send_file(out, max_age=3600)


@app.get("/api/video/<name>/frame")
def frame(name):
    """1 khung nhỏ của video chính ở giây t (để xem trước bộ lọc màu)"""
    f = vdir(name)
    v, dur = _main_video(f)
    if not v:
        abort(404)
    t = max(0.0, min(dur - 0.05, float(request.args.get("t", 1))))
    d = f / "_work" / "thumbs"
    d.mkdir(parents=True, exist_ok=True)
    out = d / f"f_{int(t * 2)}.jpg"
    if not out.exists():
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(v), "-frames:v", "1",
                        "-vf", "scale=120:-2", "-q:v", "5", str(out)], capture_output=True)
    if not out.exists():
        abort(404)
    return send_file(out, max_age=3600)


# ---------- bản đồ: tìm địa điểm + tính đường đi (dịch vụ miễn phí của OpenStreetMap, có lưu đệm) ----------
_GEO_UA = {"User-Agent": "VideoTool/1.0 (trinh dung video tren may)", "Accept-Language": "vi"}
_geo_t = [0.0]


def _geo_cache():
    p = ROOT / "_cache" / "ban-do.json"
    try:
        return p, json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return p, {}


def _get_json(url: str, timeout=15):
    import urllib.request
    req = urllib.request.Request(url, headers=_GEO_UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


# ---------- TÌM NHẠC (Openverse — kho nhạc giấy phép mở, không cần API key) ----------
MUSIC_LICENSES = "cc0,pdm,by"  # chỉ loại được dùng thương mại (CC BY phải ghi nguồn — tool tự ghi)


@app.get("/api/music-search")
def music_search():
    """?q=vui tươi&page=1 -> [{id, title, creator, sec, url, license, credit, page}]"""
    import urllib.parse
    q = (request.args.get("q") or "").strip()
    if not q:
        return jsonify([])
    page = max(1, min(12, int(request.args.get("page") or 1)))
    url = ("https://api.openverse.org/v1/audio/?" + urllib.parse.urlencode(
        {"q": q, "license": MUSIC_LICENSES, "category": "music", "page_size": 20, "page": page, "mature": "false"}))
    try:
        d = _get_json(url, timeout=25)
    except Exception as e:  # noqa
        return jsonify(error=f"Không tìm được nhạc (mạng / máy chủ Openverse bận, thử lại sau): {e}"), 502
    out = []
    for r in d.get("results") or []:
        if not r.get("url"):
            continue
        lic = (r.get("license") or "").lower()
        lab = {"cc0": "CC0 (không cần ghi nguồn)", "pdm": "Public domain"}.get(lic, f"CC {lic.upper()} {r.get('license_version') or ''}".strip())
        credit = None if lic in ("cc0", "pdm") else (
            f"Nhạc: \"{r.get('title') or 'không tên'}\" — {r.get('creator') or 'không rõ'} ({lab}) {r.get('foreign_landing_url') or ''}".strip())
        out.append({"id": r.get("id"), "title": r.get("title") or "(không tên)", "creator": r.get("creator") or "",
                    "sec": round((r.get("duration") or 0) / 1000), "url": r["url"], "license": lab, "credit": credit,
                    "page": r.get("foreign_landing_url"), "source": r.get("source") or r.get("provider")})
    return jsonify(out)


@app.post("/api/video/<name>/music-get")
def music_get(name):
    """{url, title, credit} -> tải về assets/nhac/<tên>.mp3, ghi nguồn vào assets/nhac/_nguon.txt -> {path}"""
    import urllib.request
    f = vdir(name)
    d = request.json or {}
    url = d.get("url") or ""
    if not url.startswith("https://"):
        return jsonify(error="Link nhạc không hợp lệ"), 400
    ext = (Path(url.split("?")[0]).suffix.lower() or ".mp3")[:5]
    if ext not in (".mp3", ".ogg", ".wav", ".m4a", ".flac", ".opus"):
        ext = ".mp3"
    slug = re.sub(r"[^\w\-]+", "-", (d.get("title") or "nhac").lower(), flags=re.U).strip("-")[:40] or "nhac"
    out_dir = f / "assets" / "nhac"
    out_dir.mkdir(parents=True, exist_ok=True)
    dst = out_dir / (slug + ext)
    n = 2
    while dst.exists():
        dst = out_dir / f"{slug}-{n}{ext}"
        n += 1
    try:
        req = urllib.request.Request(url, headers=_GEO_UA)
        with urllib.request.urlopen(req, timeout=120) as r, open(dst, "wb") as o:
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                o.write(b)
    except Exception as e:  # noqa
        dst.unlink(missing_ok=True)
        return jsonify(error=f"Không tải được bài nhạc: {e}"), 502
    if d.get("credit"):  # nhạc CC BY: lưu dòng ghi nguồn (dán vào mô tả video)
        with open(out_dir / "_nguon.txt", "a", encoding="utf-8") as o:
            o.write(f"{dst.name}: {d['credit']}\n")
    return jsonify(ok=True, path=dst.relative_to(f).as_posix(), credit=d.get("credit"))


@app.get("/api/geocode")
def geocode():
    """tìm địa điểm: ?q=Vinmec Times City -> [{name, full, lng, lat}] (tối đa 6)"""
    import urllib.parse
    q = (request.args.get("q") or "").strip()
    if not q:
        return jsonify([])
    p, c = _geo_cache()
    k = "g|" + q.lower()
    if k not in c:
        wait = 1.1 - (time.time() - _geo_t[0])  # Nominatim: tối đa 1 lần / giây
        if wait > 0:
            time.sleep(wait)
        _geo_t[0] = time.time()
        try:
            r = _get_json("https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({"q": q, "format": "jsonv2", "limit": 6, "countrycodes": "vn"}))
            if not r:
                r = _get_json("https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({"q": q, "format": "jsonv2", "limit": 6}))
        except Exception as e:  # noqa
            return jsonify(error=f"Không tìm được (cần mạng): {e}"), 502
        c[k] = [{"name": (x.get("name") or x.get("display_name", "").split(",")[0]).strip(), "full": x.get("display_name", ""),
                 "lng": float(x["lon"]), "lat": float(x["lat"])} for x in r]
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")
    return jsonify(c[k])


@app.post("/api/video/<name>/vi-tri")
def vi_tri(name):
    """vị trí dự án + tiện ích cho bản đồ: {"places": [{name, lat, lng, full?, label?}]} (điểm đầu = dự án) -> vi-tri.json"""
    f = vdir(name)
    pl = []
    for x in (request.json or {}).get("places") or []:
        try:
            pl.append({"name": str(x.get("name") or "").strip()[:60], "lat": round(float(x["lat"]), 6), "lng": round(float(x["lng"]), 6),
                       **({"full": str(x["full"])[:200]} if x.get("full") else {}), **({"label": str(x["label"])[:30]} if x.get("label") else {})})
        except (KeyError, TypeError, ValueError):
            continue
    if pl:
        (f / "vi-tri.json").write_text(json.dumps({"places": pl[:12]}, ensure_ascii=False, indent=1), encoding="utf-8")
    else:
        (f / "vi-tri.json").unlink(missing_ok=True)
    return jsonify(places=pl)


@app.post("/api/video/<name>/khung")
def khung_api(name):
    """đổi khung hình dự án: {"format": "9:16" | "4:5" | "1:1" | "16:9"} (plan.json đã có -> dời y các khối theo tỉ lệ)"""
    f = vdir(name)
    try:
        d = request.json or {}
        r = khungmod.set_format(f, d.get("format") or "9:16", rescale=not d.get("noPlan"))  # trình chỉnh sửa tự dời y trong plan đang sửa
    except ValueError as e:
        return jsonify(error=str(e)), 400
    multi = (f / "_work" / "ghep.mp4").exists() or (f / "_work" / "edit.mp4").exists() or (f / "_work" / "chi-tieng.mp4").exists()
    return jsonify(**r, reprepare=bool(multi and r["old"] != r["format"]))


@app.post("/api/vung")
def vung_api():
    """khối bản đồ vệ tinh (mapTour): điền ranh giới vùng + toạ độ nhãn còn thiếu -> {"el": khối đã điền, "log": [...]}"""
    import ban_do
    el = (request.json or {}).get("el") or {}
    log = []
    try:
        ban_do.fill_tour(el, log)
    except Exception as e:  # noqa
        return jsonify({"error": "Không tìm được ranh giới (cần mạng): " + str(e)[:200], "log": log}), 502
    return jsonify({"el": el, "log": log})


@app.post("/api/route")
def route_api():
    """đường đi bằng ô tô: {"from": [lng, lat], "to": [lng, lat]} -> {"coords": [[lng, lat]...], "minutes", "km"}"""
    d = request.json or {}
    a, b = d.get("from"), d.get("to")
    if not (a and b):
        abort(400)
    p, c = _geo_cache()
    k = "r|%.5f,%.5f;%.5f,%.5f" % (a[0], a[1], b[0], b[1])
    if k not in c:
        try:
            r = _get_json("https://router.project-osrm.org/route/v1/driving/%.6f,%.6f;%.6f,%.6f?overview=full&geometries=geojson" % (a[0], a[1], b[0], b[1]), 20)
            rt = r["routes"][0]
        except Exception as e:  # noqa
            return jsonify(error=f"Không tính được đường đi (cần mạng): {e}"), 502
        pts = rt["geometry"]["coordinates"]
        step = max(1, len(pts) // 300)  # giữ tối đa ~300 điểm
        pts = pts[::step] + ([pts[-1]] if (len(pts) - 1) % step else [])
        c[k] = {"coords": [[round(x, 6), round(y, 6)] for x, y in pts], "minutes": max(1, round(rt["duration"] / 60)), "km": round(rt["distance"] / 1000, 1)}
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")
    return jsonify(c[k])


@app.post("/api/video/<name>/cover")
def cover_api(name):
    """ảnh bìa: {"t": giây trên video xuất, "title", "opt": {y, size, look, color, upper, clean}} -> {"path": "anh-bia.jpg"}
    (dùng plan.json đã lưu — trình chỉnh sửa lưu trước khi gọi)"""
    f = vdir(name)
    d = request.json or {}
    r = subprocess.run([PY, "scripts/render.py", str(f), "--cover", str(float(d.get("t", 1))), d.get("title", ""), json.dumps(d.get("opt") or {}, ensure_ascii=False)],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    if r.returncode or not (f / "anh-bia.jpg").exists():
        return jsonify(error="Không tạo được ảnh bìa: " + (r.stdout + r.stderr)[-400:]), 500
    return jsonify(path="anh-bia.jpg", t=time.time())


@app.post("/api/video/<name>/tts")
def tts_api(name):
    """giọng đọc AI: {"text", "voice": nu1|nu2, "speed"} -> {"path", "dur"}"""
    f = vdir(name)
    d = request.json or {}
    try:
        import tts
        return jsonify(tts.say(f, d.get("text", ""), d.get("voice") or "nu1", float(d.get("speed") or 1), d.get("mode")))
    except Exception as e:  # noqa
        return jsonify(error=str(e)), 500


# ---------- HƯỚNG DẪN LẦN ĐẦU + CÓ GÌ MỚI (gui/tour.js, tin-moi.json) ----------
def _ver10() -> str:
    return read(ROOT / "VERSION.txt", "").strip()[:10]  # "2026.11.19" (bản Mac có thêm -giờ)


def _news() -> list:
    try:
        d = json.loads((ROOT / "tin-moi.json").read_text(encoding="utf-8"))
        return sorted([e for e in d if isinstance(e, dict) and e.get("ver")], key=lambda e: e["ver"], reverse=True)
    except Exception:
        return []


def _has_projects() -> bool:
    try:
        return any(p.is_dir() and not p.name.startswith(("_", ".")) for p in ws().iterdir())
    except Exception:
        return False


@app.get("/api/onboard")
def api_onboard():
    s, ver, news = settings(), _ver10(), _news()
    full = read(ROOT / "VERSION.txt", "").strip()
    if request.args.get("all"):
        return jsonify(version=ver, full=full, news=news, tour=False)
    seen = s.get("seenVersion")
    old_user = seen is not None or _has_projects()  # bản cũ chưa có khoá này: đã có dự án = người dùng cũ vừa cập nhật
    tour = not s.get("tourDone") and not old_user
    if tour or not ver:
        show = []
    elif seen is None:
        show = [e for e in news if e["ver"] <= ver][:1]  # người dùng cũ cập nhật lần đầu có mục này: chỉ bản mới nhất
    else:
        show = [e for e in news if seen < e["ver"] <= ver]
    return jsonify(version=ver, full=full, tour=tour, news=show)


@app.post("/api/onboard")
def api_onboard_set():
    d = request.get_json(force=True) or {}
    s = settings()
    if d.get("tourDone"):
        s["tourDone"] = True
    if d.get("seen") or d.get("tourDone"):
        s["seenVersion"] = _ver10() or s.get("seenVersion") or ""
    if d.get("reset"):
        s.pop("tourDone", None)
        s.pop("seenVersion", None)
    save_settings(s)
    return jsonify(ok=True)


@app.get("/tour.js")
def tour_js():
    return send_from_directory(ROOT / "gui", "tour.js", max_age=0)


@app.get("/huong-dan.pdf")
def huong_dan_pdf():
    return send_from_directory(ROOT / "gui", "huong-dan.pdf", max_age=0)


# ---------- TÍNH NĂNG THEO BẢN (tinh-nang.json do dong_goi.py --cong-khai ghi) ----------
def features() -> dict:
    try:
        f = json.loads((ROOT / "tinh-nang.json").read_text(encoding="utf-8"))
    except Exception:
        f = {}
    return {"voiceClone": f.get("voiceClone", True) is not False, "ban": f.get("ban", "")}


# ---------- GIỌNG ĐỌC AI QUA API (scripts/tts_api.py) ----------
def _tts_public(s):
    t = s.get("ttsApi") or {}
    k = t.get("key") or ""
    return {"hasKey": bool(k), "keyHint": ("…" + k[-4:]) if len(k) > 8 else "", "voices": t.get("voices") or [],
            "mode": t.get("mode") or "fast", "default": t.get("default") or ""}


@app.post("/api/tts-key")
def tts_key_show():
    """Hiện lại key giọng đọc đã lưu cho chính người dùng (nút 👁 trong Cài đặt). Chỉ POST kiểu JSON từ giao diện
    127.0.0.1 — trang web khác không đọc được (trình duyệt chặn khác nguồn)."""
    if not request.is_json or request.remote_addr not in ("127.0.0.1", "::1") or not features()["voiceClone"]:
        return jsonify(error="Không cho phép"), 403
    return jsonify(key=(settings().get("ttsApi") or {}).get("key") or "")


# ---------- TỰ CẬP NHẬT TỪ FILE .zip (Mac) — app đã được tin tưởng nên macOS không hỏi lại, không cần Terminal ----------
def _mac_app() -> Path:
    return Path(os.environ.get("NHM_APP") or "/Applications/Nhamoi AI edit.app")


def _self_update_info():
    if os.name == "nt":  # Windows: bản đã cài có runtime\python (máy người phát triển chạy mã nguồn thì không)
        if not (ROOT / "runtime" / "python" / "pythonw.exe").exists():
            return {"ok": False, "why": "dev"}
        return {"ok": True, "kind": "win", "version": read(ROOT / "VERSION.txt", "").strip()}
    if sys.platform != "darwin":
        return {"ok": False, "why": "dev"}
    res = _mac_app() / "Contents" / "Resources" / "payload"
    if not (res / "runtime").is_dir():
        return {"ok": False, "why": "dev"}  # máy chạy bản mã nguồn (máy người phát triển), không phải app đã cài
    return {"ok": True, "version": read(ROOT / "VERSION.txt", "").strip()}


@app.post("/api/self-update")
def self_update():
    """nhận file NhamoiAI-Mac-CapNhat-<ver>.zip -> chép phần tool mới vào app trong Ứng dụng -> tắt và mở lại app.
    Lần mở sau launcher thấy phiên bản mới và tự chép sang thư mục dữ liệu (giữ dự án, cài đặt, mã kích hoạt)."""
    import shutil
    import zipfile
    if request.remote_addr not in ("127.0.0.1", "::1"):
        return jsonify(error="Không cho phép"), 403
    info = _self_update_info()
    if not info.get("ok"):
        return jsonify(error={"win": "Bản Windows: chạy file Nhamoi-AI-edit-CapNhat-….exe để cập nhật.",
                              "dev": "Máy này chạy bản mã nguồn, không phải app đã cài — không cần cập nhật kiểu này."}[info["why"]]), 400
    if info.get("kind") == "win":
        return _self_update_win()
    up = request.files.get("file")
    if not up or not up.filename.lower().endswith(".zip"):
        return jsonify(error="Chọn file NhamoiAI-Mac-CapNhat-….zip"), 400
    appb = _mac_app()
    res = appb / "Contents" / "Resources" / "payload"
    if not os.access(res, os.W_OK) or not os.access(appb / "Contents" / "MacOS", os.W_OK):
        return jsonify(error="App trong Ứng dụng không cho ghi (cài bằng tài khoản khác?). Dùng file Cap-nhat.command trong gói cập nhật "
                             "(có hỏi mật khẩu máy)."), 400
    work = ROOT / "_cache" / "_capnhat"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    zp = work / "goi.zip"
    up.save(zp)
    try:
        with zipfile.ZipFile(zp) as z:
            names = z.namelist()
            top = next((n.split("/")[0] for n in names if n.count("/") >= 2 and n.split("/")[1] == "payload"
                        and n.endswith("/payload/VERSION.txt")), None)
            if not top or not top.startswith("NhamoiAI-Mac-CapNhat-"):
                return jsonify(error="File này không phải gói cập nhật Nhamoi AI edit cho Mac (NhamoiAI-Mac-CapNhat-….zip)."), 400
            base = work.resolve()
            for n in names:  # chống file trong zip trỏ ra ngoài thư mục tạm
                q = (work / n).resolve()
                if base not in q.parents and q != base:
                    return jsonify(error="Gói cập nhật hỏng (đường dẫn lạ)."), 400
            z.extractall(work)
    except zipfile.BadZipFile:
        return jsonify(error="File .zip bị hỏng — tải lại gói cập nhật."), 400
    src = work / top / "payload"
    newv = read(src / "VERSION.txt", "").strip()
    skip = {"runtime", "node_modules", "models", "settings.json", "brand.json", "kich-hoat.json"}
    for p in src.iterdir():
        if p.name in skip:
            continue
        dst = res / p.name
        if p.is_dir():
            shutil.copytree(p, dst, dirs_exist_ok=True)
        else:
            shutil.copy2(p, dst)
    la = work / top / "nhamoi"
    if la.is_file():
        shutil.copyfile(la, appb / "Contents" / "MacOS" / "nhamoi")
        os.chmod(appb / "Contents" / "MacOS" / "nhamoi", 0o755)
    try:
        subprocess.run(["xattr", "-dr", "com.apple.quarantine", str(appb)], capture_output=True, timeout=60)
    except Exception:  # noqa — không có xattr / lỗi nhỏ: không ảnh hưởng (app đã được tin tưởng từ trước)
        pass
    shutil.rmtree(work, ignore_errors=True)

    def _restart():  # trả lời xong mới tắt; 1 tiến trình riêng mở lại app sau khi app cũ tắt hẳn
        time.sleep(1.5)
        subprocess.Popen(["/bin/sh", "-c", f'sleep 3; open "{appb}"'], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os._exit(0)
    threading.Thread(target=_restart, daemon=True).start()
    return jsonify(ok=True, version=newv)


def _self_update_win():
    """Windows: nhận file Nhamoi-AI-edit-CapNhat-<ver>.exe -> app tự tắt (nhả các file đang dùng) -> chạy bộ cập nhật im lặng
    vào đúng thư mục đã cài -> mở lại app. Bộ cập nhật giữ dự án / cài đặt / mã kích hoạt (phat-hanh-win/capnhat.iss)."""
    import tempfile
    up = request.files.get("file")
    name = os.path.basename((up.filename if up else "") or "")
    if not up or not re.match(r"^Nhamoi-AI-edit-CapNhat-[\w.\-]+\.exe$", name, re.I):
        return jsonify(error="Chọn file Nhamoi-AI-edit-CapNhat-….exe (bản cập nhật cho Windows)."), 400
    work = Path(tempfile.gettempdir()) / "nhamoi-capnhat"
    work.mkdir(parents=True, exist_ok=True)
    exe = work / name
    up.save(exe)
    with open(exe, "rb") as fh:
        head = fh.read(2)
    if head != b"MZ" or exe.stat().st_size < 1_000_000:
        exe.unlink(missing_ok=True)
        return jsonify(error="File này không phải bộ cập nhật hợp lệ (hỏng hoặc chưa tải xong) — tải lại file .exe."), 400
    newv = re.sub(r"(?i)^Nhamoi-AI-edit-CapNhat-|\.exe$", "", name)
    pyw = ROOT / "runtime" / "python" / "pythonw.exe"
    bat = work / "cap-nhat.cmd"
    bat.write_text(
        "@echo off\r\nchcp 65001 >nul\r\n"  # đường dẫn có dấu tiếng Việt
        "timeout /t 3 /nobreak >nul\r\n"
        f'start "" /wait "{exe}" /SILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS /DIR="{ROOT}"\r\n'
        f'start "" "{pyw}" "{ROOT / "scripts" / "app.py"}"\r\n', encoding="utf-8")

    def _go():  # trả lời trang xong mới tắt; bộ cập nhật chạy sau khi app tắt hẳn (file .pyd hết bị khoá)
        time.sleep(1.5)
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        subprocess.Popen(["cmd", "/c", str(bat)], creationflags=flags, close_fds=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
        os._exit(0)
    threading.Thread(target=_go, daemon=True).start()
    return jsonify(ok=True, version=newv, win=True)


# ---------- CHAT VỚI CLAUDE QUA API (scripts/claude_api.py) ----------
def _local_json():
    return request.is_json and request.remote_addr in ("127.0.0.1", "::1")


@app.post("/api/claude-key")
def claude_key_show():
    """nút 👁 Hiện key Claude đã lưu (chỉ giao diện 127.0.0.1)"""
    if not _local_json():
        return jsonify(error="Không cho phép"), 403
    return jsonify(key=(settings().get("claudeApi") or {}).get("key") or "")


@app.post("/api/claude-test")
def claude_test():
    d = request.json or {}
    try:
        return jsonify(claude_api.test_key(d.get("key") or "", d.get("model") or ""))
    except claude_api.ApiError as e:
        return jsonify(error=str(e)), 400


@app.post("/api/video/<name>/claude-send")
def claude_send(name):
    """gửi 1 tin cho Claude (API) — Claude tự làm trong luồng riêng; giao diện hỏi /claude-log để xem"""
    f = vdir(name)
    if not _local_json():
        return jsonify(error="Không cho phép"), 403
    d = request.json or {}
    text = (d.get("text") or "").strip()
    if not text:
        return jsonify(error="Chưa có nội dung"), 400
    try:
        claude_api.session(f).start(text[:20000], d.get("model") or "")
    except RuntimeError as e:
        return jsonify(error=str(e)), 400
    return jsonify(ok=True)


@app.get("/api/video/<name>/claude-log")
def claude_log(name):
    f = vdir(name)
    try:
        since = int(request.args.get("since", 0))
    except ValueError:
        since = 0
    return jsonify(claude_api.session(f).state(since))


@app.post("/api/video/<name>/claude-api-stop")
def claude_api_stop(name):
    f = vdir(name)
    claude_api.session(f).stop()
    return claude_stop(name)  # cùng cờ dừng + bỏ việc máy của dự án như nút Dừng thường


@app.post("/api/video/<name>/claude-clear")
def claude_clear(name):
    try:
        claude_api.session(vdir(name)).clear()
    except RuntimeError as e:
        return jsonify(error=str(e)), 400
    return jsonify(ok=True)


@app.get("/api/video/<name>/claude-model")
def claude_model_get(name):
    f = vdir(name)
    return jsonify(model=claude_api.project_model(f) or claude_api.cfg()["model"], own=bool(claude_api.project_model(f)))


@app.post("/api/video/<name>/claude-model")
def claude_model_set(name):
    try:
        claude_api.set_project_model(vdir(name), (request.json or {}).get("model", ""))
    except ValueError as e:
        return jsonify(error=str(e)), 400
    return jsonify(ok=True)


@app.get("/api/claude-running")
def claude_running():
    """các dự án đang có Claude (API) chạy — để giao diện hiện chấm xanh"""
    return jsonify(running=[Path(k).name for k, v in claude_api.SESS.items() if v.running])


@app.get("/api/tts-voices")
def tts_voices():
    import tts_api
    on = features()["voiceClone"]
    api_v = [{"id": "api:" + v["id"], "name": (v.get("name") or v["id"]) + " (API)"} for v in tts_api.voices()] if on and tts_api.cfg().get("key") else []
    d = tts_api.cfg().get("default")
    if d and api_v:
        api_v.sort(key=lambda v: v["id"] != "api:" + d)
    import tts
    vn_v = [{"id": "mau:", "name": "🎤 Giọng của tôi (file giong-mau.* trong dự án / thư mục tool)"}] + \
        [{"id": "vn:" + k, "name": f"{k} — {m} (VieNeu, máy tự đọc)"} for k, m in tts.VN_VOICES.items()]
    return jsonify(voices=api_v + vn_v + [{"id": "nu1", "name": "Nữ rõ — offline, miễn phí"}, {"id": "nu2", "name": "Nữ nhẹ — offline, miễn phí"}],
                   api=bool(api_v), noClone=not on, mode=tts_api.cfg().get("mode") or "fast")


@app.post("/api/tts-test")
def tts_test():
    import tts_api
    d = request.json or {}
    out = ROOT / "_cache" / "tts-thu.wav"
    out.parent.mkdir(exist_ok=True)
    try:
        r = tts_api.say(ROOT / "_cache", d.get("text") or "Xin chào, đây là giọng đọc thử của tool dựng video.", d.get("voice") or None,
                        float(d.get("speed") or 1), d.get("mode"), out=out)
    except Exception as e:  # noqa
        return jsonify(error=str(e)), 500
    return jsonify(url=f"/api/tts-test.wav?t={time.time()}", dur=r["dur"])


@app.get("/api/tts-test.wav")
def tts_test_file():
    r = send_file(ROOT / "_cache" / "tts-thu.wav", mimetype="audio/wav")
    r.headers["Cache-Control"] = "no-store"
    return r


VOICE_JOBS = {}  # tên dự án -> {"k", "n", "done", "error", "dur"}


@app.post("/api/video/<name>/voice-script")
def voice_script(name):
    """kịch bản -> voice.wav (giọng AI) -> tự Chuẩn bị (chế độ VOICE). Chạy nền, xem tiến độ bằng GET."""
    import tts_api
    f = vdir(name)
    d = request.json or {}
    text = (d.get("text") or "").strip()
    if not text:
        return jsonify(error="Chưa có kịch bản"), 400
    j = VOICE_JOBS.get(name)
    if j and not j.get("done"):
        return jsonify(error="Đang tạo voice cho dự án này, đợi xong đã"), 409
    voice = (d.get("voice") or "").removeprefix("api:")
    job = {"k": 0, "n": len(tts_api.chunks(text)), "done": False}
    VOICE_JOBS[name] = job

    def work():
        try:
            if voice in ("nu1", "nu2") or voice.startswith(("vn:", "mau")):  # giọng trên máy (Piper / VieNeu / giọng mẫu)
                import tts
                if voice.startswith(("vn:", "mau")):  # VieNeu: đọc từng đoạn rồi ghép (câu dài đọc 1 lần dễ lệch / hụt hơi)
                    parts, wavs = tts_api.chunks(text), []
                    job.update(n=len(parts))
                    for k, part in enumerate(parts):
                        rr = tts.say(f, part, voice, float(d.get("speed") or 1))
                        wavs.append(f / rr["path"])
                        job.update(k=k + 1)
                    lst = f / "_work" / "_voice-ghep.txt"
                    lst.parent.mkdir(exist_ok=True)
                    lst.write_text("".join(f"file '{w.resolve().as_posix()}'\n" for w in wavs), encoding="utf-8")
                    outw = f / "_work" / "_voice-ghep.wav"
                    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-ar", "48000", "-ac", "1", str(outw)], check=True)
                    for w in wavs:
                        w.unlink(missing_ok=True)
                    lst.unlink(missing_ok=True)
                    import wave
                    with wave.open(str(outw)) as ww:
                        r = {"path": outw.relative_to(f).as_posix(), "dur": round(ww.getnframes() / ww.getframerate(), 2)}
                else:
                    r = tts.say(f, text, voice, float(d.get("speed") or 1))
                from prepare import AUDIO_EXT as AE
                for old in f.iterdir():
                    if old.is_file() and old.suffix.lower() in AE and old.stem.lower() in VOICE_NAMES:
                        old.unlink()
                (f / r["path"]).replace(f / "voice.wav")
                (f / "kich-ban-voice.txt").write_text(text + "\n", encoding="utf-8")
                for k in ("plan.json", "canh.json"):
                    if (f / k).exists():
                        (f / k).replace(f / ("_cu-" + k))
            else:
                r = tts_api.make_voice(f, text, voice or None, float(d.get("speed") or 1), d.get("mode"),
                                       progress=lambda k, n: job.update(k=k, n=n))
            job.update(done=True, dur=r["dur"])
            if d.get("prepare", True):  # có footage -> chế độ VOICE; chỉ có voice -> chế độ CHỈ TIẾNG (nền + chữ + ảnh/stock)
                enqueue(name, "prepare", [])
        except Exception as e:  # noqa
            job.update(done=True, error=str(e))

    threading.Thread(target=work, daemon=True).start()
    return jsonify(ok=True, n=job["n"])


@app.get("/api/video/<name>/voice-script")
def voice_script_status(name):
    return jsonify(VOICE_JOBS.get(name) or {})


@app.post("/api/video/<name>/beats")
def beats_api(name):
    """dò nhịp nhạc nền: {"src", "from", "total"} -> {"tempo", "beats": [giây trên video xuất]}"""
    f = vdir(name)
    d = request.json or {}
    if d.get("plan") is not None:  # nhạc là khối âm thanh / nhạc nền kiểu cũ / nhac.* — tự tìm
        import dung_nhip  # noqa
        bs, _st, tempo = dung_nhip.beats_for(f, d["plan"], float(d.get("total") or 600))
        if not bs:
            return jsonify(error="Chưa có nhạc nền (khối nhạc trên hàng Âm thanh) để dò nhịp"), 400
        return jsonify(tempo=tempo, beats=bs)
    src = safe(f, d.get("src", ""))
    if not src.is_file():
        return jsonify(error="Không thấy file nhạc"), 404
    import nhip
    tempo, bs = nhip.beats_on_video(str(src), float(d.get("from") or 0), float(d.get("total") or 600))
    return jsonify(tempo=tempo, beats=bs)


@app.post("/api/video/<name>/process")
def process_media(name):
    """xử lý sẵn 1 file trám bằng ffmpeg: op = reverse (phát ngược) | key (xoá phông màu: color "#00FF00", sim 0.05–0.5)
    | still (lấy 1 khung video chính ở giây t làm ảnh — đóng băng hình). Trả {"path": đường dẫn trong dự án}."""
    import hashlib
    f = vdir(name)
    d = request.json or {}
    op = d.get("op")
    outdir = f / "assets" / "_xu-ly"
    outdir.mkdir(parents=True, exist_ok=True)
    if op == "still":
        v, dur = _main_video(f)
        if not v:
            abort(404)
        t = max(0.0, min(dur - 0.05, float(d.get("t", 0))))
        out = outdir / f"dong-bang_{int(t * 100)}.jpg"
        if not out.exists():
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(v), "-frames:v", "1", "-q:v", "2", str(out)], capture_output=True)
        if not out.exists():
            return jsonify(error="Không lấy được khung hình"), 500
        return jsonify(path=out.relative_to(f).as_posix())
    src = safe(f, d.get("src", ""))
    if not src.is_file():
        return jsonify(error="Không thấy file"), 404
    img = src.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")
    tag = hashlib.md5(json.dumps([src.name, src.stat().st_size, op, d.get("color"), d.get("sim")]).encode()).hexdigest()[:8]
    if op == "parallax":  # ảnh tĩnh -> video 2.5D theo độ sâu (scripts/parallax.py)
        if not img:
            return jsonify(error="Chỉ dùng cho ảnh tĩnh"), 400
        mv = str(d.get("move") or "dolly")
        if mv not in ("dolly", "pan", "orbit", "rise", "zoomout"):
            mv = "dolly"
        out = outdir / f"{src.stem}_parallax_{mv}.mp4"
        cmd = [PY, "scripts/parallax.py", str(f), src.relative_to(f).as_posix(), "--move", mv, "--dur", str(float(d.get("dur") or 4))]
        if out.exists():
            out.unlink()
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode or not out.exists():
            return jsonify(error="Không tạo được video 2.5D: " + (r.stdout + r.stderr)[-300:]), 500
        return jsonify(path=out.relative_to(f).as_posix())
    if op == "reverse":
        if img:
            return jsonify(error="Ảnh tĩnh không phát ngược được"), 400
        out = outdir / f"{src.stem}_nguoc_{tag}.mp4"
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-t", "60", "-i", str(src), "-vf", "reverse", "-af", "areverse",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", str(out)]
    elif op == "key":
        col = str(d.get("color") or "#00FF00").lstrip("#")
        sim = max(0.01, min(0.6, float(d.get("sim") or 0.18)))
        vf = f"chromakey=0x{col}:{sim:.3f}:0.08,format={'rgba' if img else 'yuva420p'}"
        if img:
            out = outdir / f"{src.stem}_xoa-phong_{tag}.png"
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-vf", vf, str(out)]
        else:
            out = outdir / f"{src.stem}_xoa-phong_{tag}.webm"
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-vf", vf, "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p",
                   "-b:v", "0", "-crf", "32", "-deadline", "realtime", "-cpu-used", "8", "-row-mt", "1", "-c:a", "libopus", str(out)]
    else:
        abort(400)
    if not out.exists():
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode or not out.exists():
            return jsonify(error="ffmpeg lỗi: " + r.stderr[-300:]), 500
    return jsonify(path=out.relative_to(f).as_posix())


@app.post("/api/video/<name>/track")
def track_el(name):
    """bám vật thể cho khối số i (scripts/track.py): {plan, i, x?, y?, r?} -> {pts} (trình edit tự gán trackPts)."""
    f = vdir(name)
    d = request.json or {}
    sys.path.insert(0, str(ROOT / "scripts"))
    import track as _track
    try:
        if d.get("plan"):
            pts = _track.compute(f, d["plan"], int(d.get("i", -1)), d.get("x"), d.get("y"), int(d.get("r") or 60))
        else:
            pts = _track.run(f, int(d.get("i", -1)), d.get("x"), d.get("y"), int(d.get("r") or 60), bool(d.get("clear")))
    except SystemExit as ex:
        return jsonify(error=str(ex)), 400
    return jsonify(pts=pts)


@app.post("/api/video/<name>/tay")
def tay_el(name):
    """dò bàn tay cho khối màn hình 3D số i (scripts/tay.py): {plan, i} -> {pts, swipes} (trình edit gán handPts / swipes)."""
    f = vdir(name)
    d = request.json or {}
    sys.path.insert(0, str(ROOT / "scripts"))
    import tay as _tay
    try:
        pts, sw = _tay.compute(f, d["plan"], int(d.get("i", -1)))
    except SystemExit as ex:
        return jsonify(error=str(ex)), 400
    except Exception as ex:  # noqa
        return jsonify(error="Không dò được tay: " + str(ex)), 400
    return jsonify(pts=pts, swipes=sw)


# ---------- KIỂU CHỮ DÙNG THÊM của dự án (chọn từ thư viện mẫu chữ; Claude cân đối dùng khi dựng) ----------
def _kieu_chu(f: Path) -> list:
    try:
        return json.loads((f / "kieu-chu.json").read_text(encoding="utf-8")).get("ids", [])
    except Exception:
        return []


@app.get("/api/text-presets")
def text_presets():
    try:
        d = json.loads((ROOT / "gui" / "editor" / "presets.json").read_text(encoding="utf-8"))
    except Exception:
        d = {}
    return jsonify(cats=d.get("textCats", []), items=d.get("text", []))


# ---------- LOGO + SĐT chèn tự động (⚙ Cài đặt → Logo & SĐT; scripts/thuong_hieu.py) ----------
def _logo_url(d):
    if not d.get("logo"):
        return None
    p = thuong_hieu.DIR / d["logo"]
    return f"/thuong-hieu/{d['logo']}?v={int(p.stat().st_mtime)}" if p.exists() else None


def _brand_state(f):
    d = thuong_hieu.load()
    return {"has": bool(d["logo"] or d["phone"]), "applyAll": d["applyAll"], "proj": thuong_hieu.project_on(f),
            "on": thuong_hieu.active(f), "logoUrl": _logo_url(d), "phone": d["phone"]}


def _credits(f):
    """ảnh Openverse đã tải: {đường dẫn: dòng ghi nguồn}"""
    try:
        import stock as _stock
        return _stock.credits(f)
    except Exception:
        return {}


def _black_tail(f, info):
    """giây bắt đầu đoạn đen ở cuối video chính (để phần kéo dài đứng hình ở khung còn sáng)"""
    try:
        from khung_cuoi import black_tail
        return black_tail(f, info["video"], float(info["durationSec"]))
    except Exception:
        return None


def _brand_editor(f):
    """brandMark cho khung xem trước của trình chỉnh sửa (logo = địa chỉ web), None nếu dự án không chèn"""
    try:
        m = thuong_hieu.mark(f)
    except Exception:
        return None
    if m and m.get("logo"):
        m["logo"] = _logo_url(thuong_hieu.load())
    return m


@app.get("/api/brand-mark")
def brand_mark_get():
    d = thuong_hieu.load()
    return jsonify({**d, "logoUrl": _logo_url(d)})


@app.post("/api/brand-mark")
def brand_mark_post():
    d = thuong_hieu.save(request.json or {})
    return jsonify({**d, "logoUrl": _logo_url(d)})


@app.post("/api/brand-mark/logo")
def brand_mark_logo():
    up = request.files.get("file")
    if not up:
        return jsonify(error="Chưa có file logo"), 400
    try:
        thuong_hieu.set_logo(up.filename or "logo.png", up.read())
    except ValueError as e:
        return jsonify(error=str(e)), 400
    d = thuong_hieu.load()
    return jsonify({**d, "logoUrl": _logo_url(d)})


@app.delete("/api/brand-mark/logo")
def brand_mark_logo_del():
    thuong_hieu.remove_logo()
    d = thuong_hieu.load()
    return jsonify({**d, "logoUrl": None})


@app.get("/thuong-hieu/<path:p>")
def brand_mark_file(p):
    r = send_from_directory(thuong_hieu.DIR, p)
    r.headers["Cache-Control"] = "no-store"
    return r


@app.post("/api/video/<name>/brand-mark")
def brand_mark_project(name):
    f = vdir(name)
    v = (request.json or {}).get("on")
    thuong_hieu.set_project(f, None if v is None else bool(v))
    return jsonify(_brand_state(f))


@app.post("/api/video/<name>/kieu-chu")
def set_kieu_chu(name):
    f = vdir(name)
    ids = [str(x) for x in (request.json or {}).get("ids", [])][:12]
    if ids:
        (f / "kieu-chu.json").write_text(json.dumps({"ids": ids}, ensure_ascii=False, indent=1), encoding="utf-8")
    else:
        (f / "kieu-chu.json").unlink(missing_ok=True)
    return jsonify(ok=True, ids=ids)


# ---------- MẪU CỦA TÔI (khối / cụm khối người dùng lưu lại, dùng ở mọi dự án) ----------
MINE_F = ROOT / "mau-cua-toi.json"


def _mine() -> list:
    try:
        return json.loads(MINE_F.read_text(encoding="utf-8"))
    except Exception:
        return []


@app.get("/api/presets")
def presets_list():
    return jsonify(items=_mine())


@app.post("/api/presets")
def presets_add():
    d = request.json or {}
    if not d.get("name") or not isinstance(d.get("els"), list) or not d["els"]:
        return jsonify(error="Thiếu tên hoặc khối"), 400
    L = _mine()
    it = {"id": "u" + str(int(time.time() * 1000)), "name": str(d["name"])[:60], "els": d["els"], "dur": float(d.get("dur") or 3)}
    L.insert(0, it)
    MINE_F.write_text(json.dumps(L, ensure_ascii=False, indent=1), encoding="utf-8")
    return jsonify(ok=True, item=it)


@app.post("/api/presets/delete")
def presets_del():
    i = (request.json or {}).get("id")
    L = [x for x in _mine() if x.get("id") != i]
    MINE_F.write_text(json.dumps(L, ensure_ascii=False, indent=1), encoding="utf-8")
    return jsonify(ok=True)


@app.post("/api/video/<name>/ae")
def ae_auto(name):
    """tự đặt lớp hiệu ứng (op tu-gan) / bắt nhịp nhạc (op bat-nhip) trên plan đang sửa: {plan, op} -> {plan, msg}"""
    f = vdir(name)
    d = request.json or {}
    sys.path.insert(0, str(ROOT / "scripts"))
    import ae as _ae
    pl = d.get("plan") or {}
    total = _ae._dur(pl, f)
    if d.get("op") == "bat-nhip":
        beats = pl.get("beats") or []
        m = pl.get("music") or {}
        if not beats and m.get("src") and (f / m["src"]).is_file():
            import nhip
            _, beats = nhip.beats_on_video(str(f / m["src"]), float(m.get("from") or 0), total + 1)
            pl["beats"] = beats
        if not beats:
            return jsonify(error="Chưa có nhạc nền — thêm nhạc (tab Âm thanh) rồi bắt nhịp"), 400
        n = _ae.snap_plan(pl, beats, float(d.get("tol") or 0.15))
        return jsonify(plan=pl, msg=f"Bắt nhịp: dời {n} khối về nhịp nhạc")
    pl, msg = _ae.tu_gan_plan(pl, _ae.style_of(f, pl), total, d.get("dens") or "vua", bool(d.get("overwrite")))
    return jsonify(plan=pl, msg=msg)


@app.post("/api/video/<name>/order")
def set_order(name):
    f = vdir(name)
    order = [o for o in request.json.get("order", []) if (f / o).is_file()]
    (f / "thu-tu.txt").write_text("\n".join(order), encoding="utf-8")
    st = enqueue(name, "prepare", []) if request.json.get("prepare", True) else None
    return jsonify(ok=True, state=st)


# ---------- xoá dự án (xoá hẳn thư mục trên máy) ----------
def _busy(name: str) -> bool:
    with lock:
        return (job["running"] and job["folder"] == name) or any(q[0] == name for q in job["queue"])


@app.post("/api/video/<name>/delete")
def delete_project(name):
    import shutil
    f = vdir(name)
    if _busy(name):
        return jsonify(error="Dự án đang chạy (chuẩn bị/render) — chờ xong rồi xoá."), 409
    gone = []
    if (request.json or {}).get("exports"):  # xoá luôn các bản đã xuất ra ngoài (chỉ file tool đã ghi trong da-xuat.json)
        for x in exports_of(f):
            try:
                Path(x["path"]).unlink()
                gone.append(x["path"])
            except OSError:
                pass
    shutil.rmtree(f, ignore_errors=True)
    if f.exists():
        return jsonify(error="Không xoá hết được (có file đang mở bởi chương trình khác?)"), 500
    return jsonify(ok=True, exports=gone)


@app.post("/api/delete-done")
def delete_done():
    import shutil
    done, skipped = [], []
    for f in sorted(p for p in ws().iterdir() if p.is_dir() and not p.name.startswith((".", "_"))):
        if status(f)[0] in ("xong", "thieu-anh"):
            if _busy(f.name):
                skipped.append(f.name)
                continue
            shutil.rmtree(f, ignore_errors=True)
            (skipped if f.exists() else done).append(f.name)
    return jsonify(ok=True, deleted=done, skipped=skipped)


# ---------- lấy tiếng 1 clip làm voice ----------
@app.post("/api/video/<name>/voice-from")
def voice_from(name):
    f = vdir(name)
    d = request.json
    clip = safe(f, d["file"])
    if not clip.is_file():
        return jsonify(error="Không thấy file " + d["file"]), 404
    if len(list_clips(f)) < 2:
        return jsonify(error="Cần ít nhất 2 clip: 1 clip lấy tiếng, các clip còn lại lấy hình."), 400
    rng = []
    if d.get("start") is not None:
        rng += ["-ss", f"{max(0.0, float(d['start'])):.3f}"]
    if d.get("end") is not None and d.get("start") is not None:
        rng += ["-t", f"{max(0.2, float(d['end']) - float(d['start'])):.3f}"]
    for old in f.iterdir():  # chỉ giữ 1 file voice
        if old.is_file() and old.suffix.lower() in AUDIO_EXT and old.stem.lower() in VOICE_NAMES:
            old.unlink()
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *rng, "-i", str(clip), "-vn", "-ac", "2", "-ar", "48000",
                        "-c:a", "aac", "-b:a", "192k", str(f / "voice.m4a")], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode or not (f / "voice.m4a").exists():
        return jsonify(error="Không tách được tiếng:\n" + r.stderr[-400:]), 500
    # bỏ clip này khỏi phần hình: chuyển vào _nguon-voice/ (tool không lấy làm footage)
    keep = f / "_nguon-voice"
    keep.mkdir(exist_ok=True)
    clip.replace(keep / clip.name)
    for k in ("plan.json", "canh.json"):  # kịch bản cũ không còn khớp với chế độ voice
        if (f / k).exists():
            (f / k).replace(f / ("_cu-" + k))
    enqueue(name, "prepare", [])
    return jsonify(ok=True)


# ---------- trình chỉnh sửa timeline ----------
AUD_EXT = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac", ".opus"}


# ---------- phong cách (lấy từ video mẫu, dùng lại) ----------
@app.get("/api/styles")
def styles_list():
    return jsonify(styles=phongcach.list_styles(), groups=[[g[0], g[1]] for g in phongcach.GROUPS])


@app.post("/api/style/<name>/fav")
def style_fav(name):
    """đánh dấu / bỏ đánh dấu phong cách yêu thích (phong-cach/_yeu-thich.json — cập nhật tool không làm mất)"""
    if not phongcach.load(name):
        return jsonify(error="Không có phong cách này"), 404
    return jsonify(favs=phongcach.set_fav(phongcach.slug(name), bool((request.json or {}).get("on", True))))


@app.get("/api/style/<name>/export")
def style_export(name):
    """tải gói .phongcach của 1 bộ để gửi cho người khác (Zalo, Drive, email…)"""
    import io
    try:
        fn, b = phongcach.pack(name)
    except FileNotFoundError:
        return jsonify(error="Không có phong cách này"), 404
    return send_file(io.BytesIO(b), as_attachment=True, download_name=fn, mimetype="application/zip")


@app.post("/api/style-import")
def style_import():
    """nhận 1 hay nhiều gói .phongcach (người khác gửi) -> thêm vào thư viện, không đè bộ đang có"""
    fs = request.files.getlist("file")
    if not fs:
        return jsonify(error="Chưa chọn file"), 400
    out, err = [], []
    for f in fs:
        try:
            out.append(phongcach.unpack(f.read()))
        except Exception as e:  # noqa
            err.append(f"{f.filename}: {e}")
    return jsonify(ok=bool(out), added=out, errors=err), (200 if out else 400)


@app.get("/api/style/<name>")
def style_get(name):
    j = phongcach.load(name)
    return jsonify(j) if j else (jsonify(error="Không có phong cách này"), 404)


@app.get("/style-default.jpg")
def style_default():
    p = phongcach.DIR / "_mac-dinh.jpg"
    if not p.exists():
        abort(404)
    return send_file(p)


@app.get("/style-thumb/<name>")
def style_thumb(name):
    d = phongcach.DIR / phongcach.slug(name)
    k = request.args.get("k", "demo")
    p = next((d / f"{x}.jpg" for x in ([k, "mau", "demo"]) if (d / f"{x}.jpg").exists()), None)
    if not p or k not in ("demo", "mau"):
        abort(404)
    return send_file(p, max_age=0)


@app.post("/api/style/<name>/preview")
def style_preview(name):
    if not phongcach.load(name):
        return jsonify(error="Không có phong cách này"), 404
    folder = (request.json or {}).get("folder") or next((p.name for p in ws().iterdir() if p.is_dir() and not p.name.startswith((".", "_"))), "")
    return jsonify(state=enqueue(folder, "stylepreview", [phongcach.slug(name)]))


@app.post("/api/style/<name>/rename")
def style_rename(name):
    j = phongcach.load(name)
    new = ((request.json or {}).get("ten") or "").strip()
    mo = (request.json or {}).get("mo_ta")
    if not j or not new:
        return jsonify(error="Thiếu tên"), 400
    j["ten"] = new
    if mo is not None:
        j["mo_ta"] = mo
    nh = (request.json or {}).get("nhom")
    if nh is not None:
        if nh in phongcach.GROUP_NAMES:
            j["nhom"] = nh
        else:
            j.pop("nhom", None)
    (phongcach.DIR / phongcach.slug(name) / "phong-cach.json").write_text(json.dumps(j, ensure_ascii=False, indent=1), encoding="utf-8")
    return jsonify(ok=True)


@app.post("/api/style/<name>/delete")
def style_delete(name):
    import shutil
    d = phongcach.DIR / phongcach.slug(name)
    if not d.is_dir() or d.parent.resolve() != phongcach.DIR.resolve():
        return jsonify(error="Không có phong cách này"), 404
    shutil.rmtree(d, ignore_errors=True)
    dr = ws() / ("_hoc-" + d.name)  # bản nháp học phong cách của bộ này (nếu còn)
    if dr.is_dir() and not _busy(dr.name):
        shutil.rmtree(dr, ignore_errors=True)
    return jsonify(ok=True)


@app.post("/api/video/<name>/style")
def style_choose(name):
    f = vdir(name)
    n = (request.json or {}).get("name", "").strip()
    if n and n != "_mau" and not phongcach.load(n):
        return jsonify(error="Không có phong cách này"), 404
    src = phongcach.source(f, n) if n else None
    phongcach.set_mix(f, {c: n for c in phongcach.COMP_IDS if src and phongcach.has_comp(src, c)} if n else {})
    return jsonify(ok=True)


@app.post("/api/video/<name>/tron")
def style_mix(name):
    """chọn nguồn cho từng thành phần: {"mix": {"chu": "Bộ A", "phude": "_mau", ...}}"""
    f = vdir(name)
    phongcach.set_mix(f, (request.json or {}).get("mix") or {})
    return jsonify(ok=True, mix=phongcach.mix_of(f))


# ---------- HỌC PHONG CÁCH TỪ VIDEO (không cần dự án): tải video tham chiếu -> máy phân tích -> lưu thành bộ ----------
@app.post("/api/learn-style")
def learn_style():
    ten = ((request.json or {}).get("name") or "").strip()
    if not ten:
        return jsonify(error="Đặt tên cho phong cách"), 400
    fold = "_hoc-" + phongcach.slug(ten)
    f = ws() / fold
    (f / "_mau").mkdir(parents=True, exist_ok=True)
    (f / "_ten-phong-cach.txt").write_text(ten, encoding="utf-8")
    (f / "_ket-qua.json").unlink(missing_ok=True)
    return jsonify(folder=fold)


def _drafts():
    out = []
    for f in sorted(p for p in ws().iterdir() if p.is_dir() and p.name.startswith("_hoc-")):
        mb = sum(x.stat().st_size for x in f.rglob("*") if x.is_file()) / 1e6
        out.append({"folder": f.name, "ten": read(f / "_ten-phong-cach.txt").strip() or f.name[5:], "mb": round(mb, 1), "busy": _busy(f.name)})
    return out


@app.get("/api/learn-drafts")
def learn_drafts():
    """bản nháp học phong cách (_hoc-*: video tham chiếu + phân tích + video demo) — ẩn khỏi danh sách dự án"""
    return jsonify(drafts=_drafts())


@app.post("/api/learn-style/<name>/clean")
def learn_clean(name):
    """dọn bản nháp học phong cách (bộ phong cách đã lưu trong thư viện vẫn giữ)"""
    import shutil
    names = [d["folder"] for d in _drafts()] if name == "_all" else [name]
    done, skipped = [], []
    for n in names:
        f = ws() / n
        if not n.startswith("_hoc-") or "/" in n or "\\" in n or ".." in n or not f.is_dir():
            continue
        if _busy(n):
            skipped.append(n)
            continue
        shutil.rmtree(f, ignore_errors=True)
        (skipped if f.exists() else done).append(n)
    return jsonify(ok=True, deleted=done, skipped=skipped)


@app.post("/api/learn-style/<name>/start")
def learn_style_start(name):
    f = vdir(name)
    ten = read(f / "_ten-phong-cach.txt").strip() or name[5:]

    def done(ok, log, f=f, ten=ten):
        res = {"ok": False, "ten": ten}
        if ok:
            try:
                d = phongcach.save_from_project(f, ten)  # bản máy tự đoán (từ phân tích) — Claude rút kỹ sau nếu muốn
                res.update(ok=True, name=d.name)
                enqueue(f.name, "stylepreview", [d.name])
            except Exception as e:  # noqa
                res["error"] = str(e)
        else:
            res["error"] = "Phân tích video lỗi — xem nhật ký"
        (f / "_ket-qua.json").write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")

    return jsonify(state=enqueue(name, "style", [], done), path=str(f))


@app.get("/api/learn-style/<name>")
def learn_style_res(name):
    f = vdir(name)
    return jsonify(result=_json(f / "_ket-qua.json"), path=str(f), ten=read(f / "_ten-phong-cach.txt").strip(),
                   demo=_json(f / "_demo.json"), final=(f / "final.mp4").exists())


@app.post("/api/learn-style/<name>/demo")
def learn_style_demo(name):
    """dựng nhanh 1 video DEMO áp phong cách vừa học lên chính video tham chiếu (không cần Claude) -> xem, chỉnh, lưu đè"""
    import shutil
    f = vdir(name)
    res = _json(f / "_ket-qua.json") or {}
    if not res.get("ok"):
        return jsonify(error="Chưa có phong cách (phân tích chưa xong)"), 400
    mau = next((p for p in sorted((f / "_mau").glob("mau.*")) if p.suffix.lower() in VIDEO_EXT), None)
    if not mau:
        return jsonify(error="Không thấy video tham chiếu"), 400
    clip = f / ("video" + mau.suffix.lower())
    if not clip.exists():
        shutil.copyfile(mau, clip)
    phongcach.set_mix(f, {c: res["name"] for c in phongcach.COMP_IDS})
    st = f / "_demo.json"
    st.write_text(json.dumps({"state": "dang", "buoc": "Chuẩn bị (nhận giọng)"}, ensure_ascii=False), encoding="utf-8")

    def after_render(ok, log, st=st):
        st.write_text(json.dumps({"state": "xong" if ok else "loi", "buoc": "Xong" if ok else "Lỗi xuất video"}, ensure_ascii=False), encoding="utf-8")

    def after_prepare(ok, log, f=f, st=st):
        if not ok:
            st.write_text(json.dumps({"state": "loi", "buoc": "Lỗi chuẩn bị"}, ensure_ascii=False), encoding="utf-8")
            return
        try:
            import demo_style  # noqa
            demo_style.build(f)
        except Exception as e:  # noqa
            st.write_text(json.dumps({"state": "loi", "buoc": f"Lỗi dựng demo: {e}"}, ensure_ascii=False), encoding="utf-8")
            return
        st.write_text(json.dumps({"state": "dang", "buoc": "Xuất video demo"}, ensure_ascii=False), encoding="utf-8")
        enqueue(f.name, "render", [], after_render)

    if (f / "_work" / "words.json").exists():
        after_prepare(True, "")
        return jsonify(state="started")
    return jsonify(state=enqueue(name, "prepare", [], after_prepare))


@app.post("/api/video/<name>/style-save")
def style_save(name):
    n = (request.json or {}).get("name", "").strip()
    if not n:
        return jsonify(error="Cần đặt tên"), 400
    try:
        d = phongcach.save_from_project(vdir(name), n)
    except FileNotFoundError as e:
        return jsonify(error=str(e)), 400
    mix = phongcach.mix_of(vdir(name))
    phongcach.set_mix(vdir(name), {c: (d.name if v in ("_mau", "_sangtao") else v) for c, v in mix.items()} or {c: d.name for c in phongcach.COMP_IDS})
    enqueue(name, "stylepreview", [d.name])  # vẽ ảnh minh họa (chạy nền)
    return jsonify(ok=True, name=d.name)


# ---------- hiệu ứng âm thanh ----------
@app.post("/api/video/<name>/sfx-auto")
def sfx_auto(name):
    """tự gán âm thanh cho plan đang sửa (trình chỉnh sửa gửi lên) -> trả plan mới"""
    f = vdir(name)
    d = request.json or {}
    plan = d.get("plan") or json.loads(read(f / "plan.json", "{}") or "{}")
    st = phongcach.apply(f, json.loads(json.dumps(plan))).get("style") or {}
    plan = sfxmod.auto(plan, d.get("density", "vua"), bool(d.get("overwrite")), bool(d.get("joins", True)), st)
    return jsonify(plan=plan)


@app.post("/api/video/<name>/claude-stop")
def claude_stop(name):
    """nút "Dừng Claude": đặt cờ _work/_dung.json (các lệnh của Claude thấy là dừng), bỏ việc máy của dự án này"""
    f = vdir(name)
    (f / "_work").mkdir(exist_ok=True)
    (f / "_work" / "_dung.json").write_text(json.dumps({"t": time.time()}), encoding="utf-8")
    tp = f / "_work" / "tien-do.json"
    d = _json(tp) or {}
    if d.get("dang_lam"):
        d.update(dang_lam=False, da_dung=True, cap_nhat=time.time())
        tp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    with lock:
        drop = [q for q in job["queue"] if q[0] == name]
        keep = [q for q in job["queue"] if q[0] != name]
        job["queue"].clear()
        job["queue"].extend(keep)
        mine = job["running"] and job["folder"] == name
    for q in drop:
        if len(q) > 3 and q[3]:
            try:
                q[3](False, "Người dùng đã bấm DỪNG")
            except Exception:  # noqa
                pass
    for rq in RELAY.glob("*.json"):  # yêu cầu của Claude chưa nhận
        if rq.name.endswith((".xong.json", ".nhan.json")):
            continue
        try:
            if Path(str(json.loads(rq.read_text(encoding="utf-8")).get("folder", ""))).name == name:
                rq.unlink(missing_ok=True)
        except Exception:  # noqa
            pass
    if mine:
        stop_job()
    return jsonify(ok=True)


@app.post("/api/video/<name>/claude-go")
def claude_go(name):
    """gỡ cờ dừng (khi người dùng copy lệnh mới cho dự án)"""
    (vdir(name) / "_work" / "_dung.json").unlink(missing_ok=True)
    return jsonify(ok=True)


@app.post("/api/video/<name>/save-style")
def save_style_api(name):
    """lưu phong cách từ video đã dựng (plan.json hiện tại) thành bộ dùng lại; vẽ ảnh minh họa ở hàng đợi"""
    f = vdir(name)
    ten = ((request.json or {}).get("name") or "").strip()
    if not ten:
        return jsonify(error="Nhập tên phong cách"), 400
    if (request.json or {}).get("plan"):
        (f / "plan.json").write_text(json.dumps(request.json["plan"], ensure_ascii=False, indent=1), encoding="utf-8")
    try:
        d = phongcach.save_from_result(f, ten)
    except Exception as e:  # noqa
        return jsonify(error=str(e)), 400
    enqueue(name, "stylepreview", [d.name])
    return jsonify(ok=True, name=d.name)


@app.post("/api/video/<name>/shots")
def shots_api(name):
    """cỡ cảnh tự động toàn/trung/cận cho plan đang sửa -> plan mới (density: thua|vua|day; off: tắt)"""
    f = vdir(name)
    d = request.json or {}
    plan = d.get("plan") or json.loads(read(f / "plan.json", "{}") or "{}")
    if d.get("off"):
        plan["shots"] = []
        return jsonify(plan=plan, n=0)
    import canh_co  # noqa
    try:
        plan = canh_co.run(f, d.get("density", "vua"), plan)
    except Exception as e:  # noqa
        return jsonify(error=str(e)), 500
    return jsonify(plan=plan, n=len(plan["shots"]))


@app.post("/api/video/<name>/sfx-thin")
def sfx_thin(name):
    """bỏ bớt tiếng hiệu ứng cho đúng ngân sách (giãn cách, giữ tiếng quan trọng) -> plan mới + số tiếng"""
    f = vdir(name)
    d = request.json or {}
    plan = d.get("plan") or json.loads(read(f / "plan.json", "{}") or "{}")
    st = phongcach.apply(f, json.loads(json.dumps(plan))).get("style") or {}
    n0 = len(sfxmod.events(plan, st))
    plan, n = sfxmod.thin(plan, d.get("density", "vua"), st)
    return jsonify(plan=plan, before=n0, after=n0 - n)


@app.post("/api/sfx-upload")
def sfx_upload():
    n = re.sub(r'[\\/:*?"<>|#]+', "_", request.args.get("name", "")).strip()
    if not n or Path(n).suffix.lower() not in sfxmod.AUDIO_EXT:
        return jsonify(error="Cần file âm thanh (mp3, wav, m4a…)"), 400
    d = ROOT / "public" / "sfx" / "cua-ban"
    d.mkdir(parents=True, exist_ok=True)
    (d / n).write_bytes(request.get_data())
    return jsonify(ok=True, name=f"cua-ban/{n}")


# ---------- làm đẹp người: ảnh xem thử trước/sau ----------
@app.get("/api/video/<name>/beauty-preview")
def beauty_preview(name):
    f = vdir(name)
    try:
        import beauty
        cfg = json.loads(request.args.get("cfg") or "{}")
        info = json.loads(read(f / "_work" / "info.json", "{}") or "{}")
        out = f / "_work" / "beauty_xem.jpg"
        beauty.preview(f / info["video"], float(request.args.get("t", 0)), cfg, out)
        return send_file(out, max_age=0)
    except Exception as e:  # noqa
        return jsonify(error=str(e)), 500


@app.get("/brand/<path:p>")
def brand_file(p):
    return send_from_directory(ROOT / "gui" / "brand", p, max_age=86400)


@app.get("/editor/<name>")
def editor_page(name):
    vdir(name)
    r = send_from_directory(ROOT / "gui", "editor.html")
    r.headers["Cache-Control"] = "no-store"  # quay lại trang không lấy bản cũ trong bộ nhớ trình duyệt
    return r


@app.get("/claude-chat.js")
def claude_chat_js():
    """khung chat Claude (API) dùng chung cho trang dự án và trình chỉnh sửa"""
    r = send_from_directory(ROOT / "gui", "claude-chat.js")
    r.headers["Cache-Control"] = "no-store"
    return r


@app.get("/gui-fonts/<path:p>")
def gui_fonts(p):
    return send_from_directory(ROOT / "gui" / "fonts", p, max_age=86400)


@app.get("/editor-assets/<path:p>")
def editor_assets(p):
    r = send_from_directory(ROOT / "gui" / "editor", p)
    r.headers["Cache-Control"] = "no-store"
    return r


@app.get("/sfx/<path:p>")
def sfx_file(p):
    return send_from_directory(ROOT / "public" / "sfx", p)


def _kind(p: Path):
    e = p.suffix.lower()
    return "video" if e in VIDEO_EXT else "image" if e in IMG_EXT else "audio" if e in AUD_EXT else None


def editor_stamp(f: Path) -> dict:
    """mốc sửa của các file trình chỉnh sửa dùng — để tự nhận ra khi Claude sửa / dựng lại lần 2, 3..."""
    work = f / "_work"
    mt = lambda p: round(p.stat().st_mtime, 3) if p.exists() else 0  # noqa: E731
    info = json.loads(read(work / "info.json", "{}") or "{}")
    vid = f / info["video"] if info.get("video") else None
    src = [work / "info.json", work / "words.json", work / "cuts.json", work / "clips.json", work / "mat.json"] + ([vid] if vid else [])
    return {"plan": mt(f / "plan.json"), "final": mt(f / "final.mp4"), "src": max([mt(p) for p in src] or [0]),
            "assets": len(list((f / "assets").rglob("*"))) if (f / "assets").exists() else 0}


@app.get("/api/video/<name>/stamp")
def editor_stamp_api(name):
    return jsonify(editor_stamp(vdir(name)))


def _hq_editor() -> dict:
    try:
        import hw
        return {"on": hw.hq_on(), "sharp": hw.hq_sharp({})}
    except Exception:
        return {"on": False, "sharp": 0}


@app.get("/api/video/<name>/editor")
def editor_data(name):
    f = vdir(name)
    work = f / "_work"
    info = json.loads(read(work / "info.json", "{}") or "{}")
    if not info.get("durationSec"):
        return jsonify(error="Dự án chưa chuẩn bị — bấm ① Chuẩn bị trước."), 400
    plan = json.loads(read(f / "plan.json", "null") or "null")
    has_plan = plan is not None
    if not plan:
        plan = {"template": "review", "captions": not info.get("tho"), "captionsFrom": 0, "captionTop": 1390, "fixes": [], "elements": []}
        if info.get("tho"):  # dựng thô: mỗi clip là 1 khối riêng trên track Video (tự cắt, kéo đổi thứ tự từng clip)
            cl = json.loads(read(work / "clips.json", "[]") or "[]")
            if len(cl) > 1:
                plan["segments"] = [[c["start"], c["end"]] for c in cl]
    assets = []
    for base in [f / "assets", f]:
        if not base.exists():
            continue
        it = base.rglob("*") if base.name == "assets" else base.iterdir()
        for p in sorted(it):
            if not p.is_file() or p.name.startswith(("_pick_", ".")) or p.stem == "final":
                continue
            k = _kind(p)
            if base == f and k != "audio":
                continue  # ở thư mục gốc chỉ lấy file âm thanh (voice / nhạc)
            if k:
                assets.append({"path": p.relative_to(f).as_posix(), "kind": k, "size": p.stat().st_size})
    picks = []
    stock = f / "assets" / "stock"
    if stock.exists():
        for pj in sorted(stock.glob("_pick_*.json")):
            n = pj.stem[len("_pick_"):]
            picks.append({"name": n, "sheet": f"assets/stock/_pick_{n}.jpg", "count": len(json.loads(pj.read_text(encoding="utf-8")))})
    brand = json.loads(read(ROOT / "brand.json", "{}") or "{}")
    # các lần quay / clip nằm ở đâu trong video chính (để chọn đoạn ưng từ nhiều lần quay)
    vid = info.get("video", "")
    if vid.endswith("ghep.mp4") and (work / "clips.json").exists():
        clips = json.loads(read(work / "clips.json", "[]") or "[]")
    else:
        lab = {"_work/edit.mp4": "Video đã ghép/cắt"}.get(vid, Path(vid).name)
        clips = [{"file": lab, "start": 0, "end": info["durationSec"]}]
    _ps = phongcach.project_style(f)
    # cảnh AI: danh sách thư mục cảnh trong dự án (có index.html) + bảo đảm có lib/ để trình chỉnh sửa xem trước được
    canh_list = {p.parent.relative_to(f).as_posix() for p in ((f / "canh").rglob("index.html") if (f / "canh").is_dir() else [])
                 if "lib" not in p.relative_to(f).parts}
    canh_list |= {str(e["canh"]).strip("/") for e in (plan.get("elements") or [])
                  if e and e.get("type") == "canhAI" and e.get("canh") and (f / str(e["canh"]).strip("/") / "index.html").exists()}
    canh_list = sorted(canh_list)
    if any(e and e.get("type") == "canhAI" for e in (plan.get("elements") or [])):
        try:
            import canh_ai
            for c in canh_list:
                canh_ai.sync_lib(f / c)
        except Exception as _x:  # noqa
            print("[!] Cảnh AI: không chép được thư viện lib/:", _x)
    return jsonify({
        "canhList": canh_list,
        "clips": clips, "clipNotes": clip_notes(f), "path": str(f), "exportDir": settings().get("exportDir") or str(ROOT / "da-xuat"),
        "name": name, "plan": plan, "hasPlan": has_plan, "info": info,
        "voiceMix": ({"music": (find_music(f).name if find_music(f) else None),
                      "canh": json.loads(read(f / "canh.json", "null") or "null")} if info.get("mode") == "voice" else None),
        # dựng thô (chưa nhận giọng): dùng các khúc có tiếng (noi.json) thay cho mốc chữ -> vẫn tự cắt lặng được
        "words": json.loads(read(work / "words.json", "[]") or "[]") or (json.loads(read(work / "noi.json", "[]") or "[]") if info.get("tho") else []),
        "cuts": json.loads(read(work / "cuts.json", "[]") or "[]"),
        "projectStyle": _ps, "styles": phongcach.list_styles(), "mineNotes": mine_notes(f), "kieuChu": _kieu_chu(f), "brandMark": _brand_editor(f), "blackTail": _black_tail(f, info), "format": khungmod.get(f), "credits": _credits(f), "mix": phongcach.mix_of(f), "components": [[c[0], c[1]] for c in phongcach.COMPONENTS], "mauStyle": _mau_brief(f), "sfxLib": sfxmod.library(), "personFiles": sorted(p.name for p in (f / "_work" / "nguoi").glob("*.webm")) if (f / "_work" / "nguoi").is_dir() else [], "fxMeta": {("fx/" + d.name): json.loads(read(d / "fx.json", "{}") or "{}") for d in sorted((f / "fx").iterdir()) if (d / "fx.json").exists()} if (f / "fx").is_dir() else {}, "theme": brand.get("theme", {}), "faces": json.loads(read(f / "_work" / "mat.json", "null") or "null"), "assets": assets, "picks": picks,
        "sfx": [x["name"] for x in sfxmod.library()],
        "hq": _hq_editor(),  # xuất chất lượng cao: trình chỉnh sửa xem trước đúng độ nét như lúc xuất
        "final": (f / "final.mp4").exists(),
        "finalTime": (f / "final.mp4").stat().st_mtime if (f / "final.mp4").exists() else None,
        "stamp": editor_stamp(f),
    })


@app.post("/api/video/<name>/audio-clean")
def audio_clean(name):
    f = vdir(name)
    import render  # noqa
    info = json.loads(read(f / "_work" / "info.json", "{}") or "{}")
    try:
        src = render.clean_audio(f, info["video"], request.json or {})
    except Exception as e:  # noqa
        return jsonify(error=str(e)), 500
    return jsonify(src=src)


@app.get("/api/beat-styles")
def beat_styles():
    """các kiểu dựng nhịp: có sẵn + học từ video mẫu (bộ phong cách có "beatStyle")"""
    import dung_nhip  # noqa
    return jsonify([{"id": k, "ten": v["ten"], "moTa": v.get("moTa", "")} for k, v in dung_nhip.ds_kieu().items()])


@app.post("/api/video/<name>/beat-cut")
def beat_cut_api(name):
    """DỰNG THEO NHỊP cho plan đang sửa: {plan, opts{tu, den, mat_do, nguon, hieu_ung, che_do}} -> {plan, report}"""
    f = vdir(name)
    import dung_nhip  # noqa
    d = request.json or {}
    try:
        p, rep = dung_nhip.build(f, d.get("plan"), d.get("opts") or {})
    except RuntimeError as e:
        return jsonify(error=str(e)), 400
    except Exception as e:  # noqa
        return jsonify(error=f"Lỗi dựng theo nhịp: {e}"), 500
    return jsonify(plan=p, report=rep)


@app.post("/api/video/<name>/snap")
def snap_api(name):
    """Làm mượt điểm cắt cho plan đang sửa (chưa lưu) — trả plan mới, trình chỉnh sửa tự áp (hoàn tác được)."""
    f = vdir(name)
    import snap  # noqa
    try:
        p, changes = snap.snap_plan(request.json["plan"], f)
    except Exception as e:  # noqa
        return jsonify(error=str(e)), 500
    return jsonify(plan=p, changes=changes)


@app.post("/api/video/<name>/stock-search")
def stock_search(name):
    f = vdir(name)
    d = request.json
    nm = re.sub(r"[^a-z0-9-]", "", d.get("name", "").lower().replace(" ", "-"))[:30] or "canh"
    args = [PY, "scripts/stock.py", "search", str(f), nm, d["q"], "--n", str(d.get("n", 6))] + (["--video"] if d.get("video") else [])
    r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    pj = f / "assets" / "stock" / f"_pick_{nm}.json"
    if r.returncode or not pj.exists() or "KHÔNG TÌM THẤY" in r.stdout:
        return jsonify(error=(r.stdout + r.stderr).strip()[-400:] or "Không tìm thấy"), 400
    return jsonify(name=nm, sheet=f"assets/stock/_pick_{nm}.jpg", cands=json.loads(pj.read_text(encoding="utf-8")))


@app.post("/api/video/<name>/stock-browse")
def stock_browse(name):
    """tìm stock theo trang (trình chỉnh sửa: lưới + Xem thêm): {q, video, page} -> {total, hits}"""
    vdir(name)
    d = request.json or {}
    sys.path.insert(0, str(ROOT / "scripts"))
    import stock as _stock
    try:
        if d.get("src") == "openverse":  # ảnh giấy phép mở (phải ghi nguồn — tool tự chèn)
            return jsonify(_stock.ov_browse(d.get("q", ""), int(d.get("page") or 1), int(d.get("per") or 24)))
        return jsonify(_stock.browse(d.get("q", ""), bool(d.get("video")), int(d.get("page") or 1), int(d.get("per") or 24)))
    except RuntimeError as ex:
        return jsonify(error=str(ex)), 429
    except SystemExit as ex:
        return jsonify(error=str(ex)), 400
    except Exception as ex:  # noqa
        if d.get("src") == "openverse":
            return jsonify(error=f"Không kết nối được Openverse ({type(ex).__name__}) — cần mạng"), 400
        return jsonify(error=f"Không kết nối được Pixabay ({type(ex).__name__}) — cho phép pixabay.com / cdn.pixabay.com"), 400


@app.post("/api/video/<name>/stock-take")
def stock_take(name):
    """tải 1 kết quả stock về assets/stock/ -> {path}"""
    f = vdir(name)
    d = request.json or {}
    sys.path.insert(0, str(ROOT / "scripts"))
    import stock as _stock
    base = re.sub(r"[^a-z0-9-]", "", (d.get("q") or "stock").lower().replace(" ", "-"))[:24].strip("-") or "stock"
    try:
        if d.get("src") == "openverse":
            p = _stock.ov_download(f, str(d.get("id") or ""), f"{base}-{str(d.get('id'))[:8]}")
        else:
            p = _stock.download(f, d["url"], d.get("ext") or ".mp4", f"{base}-{int(d.get('id') or 0)}")
    except Exception as ex:  # noqa
        return jsonify(error=f"Tải không được: {ex}"), 400
    return jsonify(path=p.relative_to(f).as_posix())


@app.post("/api/video/<name>/stock-get")
def stock_get(name):
    f = vdir(name)
    d = request.json
    r = subprocess.run([PY, "scripts/stock.py", "get", str(f), d["name"], str(d["k"])], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        return jsonify(error=(r.stdout + r.stderr).strip()[-400:]), 400
    got = sorted((f / "assets" / "stock").glob(d["name"] + ".*"))
    got = [g for g in got if not g.name.startswith("_pick_")]
    return jsonify(path=got[0].relative_to(f).as_posix() if got else None)


if __name__ == "__main__":
    import socket

    def free(pt: int) -> bool:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as so:
            if os.name != "nt":  # cổng vừa đóng (TIME_WAIT) vẫn dùng lại được, giống cách Flask mở cổng
                so.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                so.bind(("127.0.0.1", pt))
                return True
            except OSError:
                return False

    # cổng: settings.json "port" (mặc định 8765); đang bị app khác dùng thì tự lấy cổng trống kế tiếp
    want = int(settings().get("port", 8765))
    port = next((pt for pt in range(want, want + 50) if free(pt)), want)
    if port != want:
        print(f"Cổng {want} đang bận — dùng cổng {port}.")
    url = f"http://localhost:{port}"
    print(f"Giao diện: {url}   (đóng cửa sổ này để tắt)")
    if "--no-browser" not in sys.argv:
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    threading.Thread(target=_relay_loop, daemon=True).start()
    app.run(host="127.0.0.1", port=port, threaded=True)
