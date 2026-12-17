#!/usr/bin/env python3
"""VIDEO DÀI NGANG 16:9 (YouTube 20–60 phút): video MC quay + giọng đọc (voice) + KỊCH BẢN -> Claude tự phân tích & dựng.
Chép luồng của TrueCrime Studio (ghép MC + voice off theo kịch bản, cảnh minh hoạ theo cảm xúc, chữ trích, soát hình)
sang Nhamoi: kết quả vẫn là plan.json bình thường (khung 16:9) -> sửa trong ✂ Chỉnh sửa, xuất bằng render.py (dựng nhanh).

Dự án (thư mục trong cho-edit/): video MC (.mp4/.mov…, 1 hay nhiều file, quay liền hay rời đều được), giọng đọc (.mp3/.wav/.m4a…,
1 hay nhiều file — được phép đọc TRÙNG phần MC đã nói trên hình), kịch bản (kich-ban.txt / .docx / .md). Không cắt chỗ vấp.

  python scripts/nho_may.py dai "<folder>" ghep            nhận giọng MC + voice, khớp từng câu kịch bản (câu nào MC nói trên hình
                                                            -> lấy MC, còn lại lấy voice), ghép mạch chính 1920x1080 -> _work/ghep.mp4
  python scripts/video_dai.py de   "<folder>"              soạn đề dựng -> _work/dai/DE-BAI.md (lời đọc theo câu + khoảng voice
                                                            cần phủ + phân tích phong cách bắt buộc + định dạng bảng dựng)
  python scripts/nho_may.py dai "<folder>" nhap <bảng.txt> bảng dựng (dòng t|dur|loại|{json}) -> tìm & tải cảnh Pixabay / Openverse
                                                            song song -> plan.json (16:9, phủ kín đoạn voice) -> bảng soát hình
  python scripts/nho_may.py dai "<folder>" thay <thay.txt> đổi cảnh lệch (g012|{"tu_khoa":…} · g012|thu · g012|bo) -> bảng soát mới
  python scripts/video_dai.py kiem "<folder>"              kiểm: phủ kín đoạn voice, cảnh đè MC, file thiếu, chữ…
  python scripts/video_dai.py khonhac "<folder>" ["<thư mục>"]  KHO NHẠC (YouTube Audio Library, thư mục theo cảm xúc) — tạo / xem
  python scripts/video_dai.py tulieu "<folder>" ["<thư mục>"|bo]  TƯ LIỆU RIÊNG của dự án (assets/cua-ban/ + thư mục ngoài nếu đặt)
                                                            -> bảng xem _work/dai/tu-lieu/xem-NN.jpg; dòng bảng dựng t|dur|tulieu|{"file":…}
Hướng dẫn cho Claude: huong-dan/video-dai.md
"""
import concurrent.futures as cf
import difflib
import hashlib
import json
import math
import os
import random
import re
import subprocess
import sys
import time
import unicodedata
import urllib.parse
import wave
import zipfile
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
W, H, FPS, SR = 1920, 1080, 30, 48000
VID = (".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi")
AUD = (".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".opus")
KB_TEN = ("kich-ban", "kichban", "kich_ban", "script")
GIU_NGUNG = 8.0  # khoảng ngừng tự nhiên trong cùng 1 file (< 8s) giữ nguyên — không cắt thành cú nhảy hình


def log(*a):
    print(*a, flush=True)


def run(cmd, **kw):
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)


def probe(f: Path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate:stream_disposition=attached_pic:format=duration",
             "-of", "json", f])
    j = json.loads(r.stdout or "{}")
    v = next((s for s in j.get("streams", []) if s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic")
              and s.get("codec_name") not in ("mjpeg", "png")), None)
    a = any(s.get("codec_type") == "audio" for s in j.get("streams", []))
    return {"dur": float((j.get("format") or {}).get("duration") or 0), "wh": (int(v["width"]), int(v["height"])) if v else None, "audio": a}


def jload(p: Path, d=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return d


def jsave(p: Path, o):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(o, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)


_TIEN = {}


def tien(folder, pct, msg):
    """báo tiến độ cho giao diện (thanh % — scripts/tiendo.py)"""
    try:
        k = str(folder)
        if k not in _TIEN:
            import tiendo
            _TIEN[k] = tiendo.Tien(Path(folder), "dai", 600)
        _TIEN[k].update(pct, msg)
    except Exception:
        pass
    log(f"  [{pct * 100:4.0f}%] {msg}")


def tien_xong(folder, ok=True):
    t = _TIEN.pop(str(folder), None)
    if t:
        try:
            t.done(ok)
        except Exception:
            pass


# ================================================================ NGUỒN: kịch bản, MC, voice
def _doc_docx(p: Path) -> str:
    with zipfile.ZipFile(p) as z:
        x = z.read("word/document.xml").decode("utf-8", "replace")
    out = []
    for para in re.findall(r"<w:p[ >].*?</w:p>", x, flags=re.S):
        t = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", para))
        out.append(t)
    import html
    return html.unescape("\n".join(out))


def tim_nguon(folder: Path):
    """-> (file kịch bản, [video MC], [giọng đọc])"""
    cands = [p for d in (folder, folder / "raw", folder / "nguon") if d.is_dir() for p in sorted(d.iterdir())
             if p.is_file() and not p.name.startswith((".", "_"))]
    kb = None
    for p in cands:
        if p.suffix.lower() in (".txt", ".docx", ".md") and any(p.stem.lower().startswith(k) for k in KB_TEN):
            kb = p
            break
    if not kb:
        kb = next((p for p in cands if p.suffix.lower() in (".docx",)), None) or next(
            (p for p in cands if p.suffix.lower() in (".txt", ".md") and p.stem.lower() not in ("brief", "can-tim", "outline", "bao-cao", "thu-tu", "ghi-chu")), None)
    vids = [p for p in cands if p.suffix.lower() in VID and p.stem.lower() not in ("final", "nhap") and not p.stem.lower().startswith("final")]
    auds = [p for p in cands if p.suffix.lower() in AUD and not p.stem.lower().startswith(("nhac", "music", "bgm"))]
    # video không có hình (chỉ tiếng) -> coi là giọng đọc
    mc = []
    for v in vids:
        if probe(v)["wh"]:
            mc.append(v)
        else:
            auds.append(v)
    return kb, mc, auds


def doc_kich_ban(p: Path) -> str:
    return _doc_docx(p) if p.suffix.lower() == ".docx" else p.read_text(encoding="utf-8", errors="replace")


def _nfc(s):
    return unicodedata.normalize("NFC", s)


def chuan(w: str) -> str:
    return re.sub(r"[^\w]", "", _nfc(w).lower())


def tach_cau(kb: str):
    """kịch bản -> câu [{i, text, toks: [chữ hiển thị], hint: mc|vo|''}] — bỏ tiêu đề ===…===, ghi chú [..] {..}"""
    cau, hint = [], ""
    for raw in _nfc(kb).replace("\r", "").split("\n"):
        line = raw.strip()
        if not line:
            continue
        m = re.match(r"^=+\s*(.*?)\s*=+$", line)
        if m:
            h = m.group(1).lower()
            hint = "mc" if re.match(r"^mc\b", h) else "vo" if re.match(r"^(vo|voice)\b", h) else hint
            continue
        if re.match(r"^#{1,6}\s", line):  # tiêu đề markdown
            continue
        line = re.sub(r"\[[^\]]*\]|\{[^}]*\}", " ", line)
        line = re.sub(r"^(MC|VO|Voice|Lời dẫn)\s*[:：]\s*", "", line, flags=re.I)
        line = re.sub(r"[*_`>]+", "", line).strip()
        if not line:
            continue
        for s in re.split(r"(?<=[.!?…])\s+(?=[\"“'(\w])", line):
            s = s.strip()
            toks = [t for t in s.split() if chuan(t)]
            if toks:
                cau.append({"i": len(cau), "text": s, "toks": toks, "hint": hint})
    return cau


# ================================================================ nhận giọng (cache theo file)
def _khoa(p: Path) -> str:
    st = p.stat()
    return hashlib.md5(f"{p.name}|{st.st_size}|{int(st.st_mtime)}".encode()).hexdigest()[:12]


def tim_srt(p: Path):
    """phụ đề đi kèm file: <tên>.srt (hoặc <tên>.<đuôi>.srt) cùng thư mục"""
    for c in p.parent.iterdir():
        if c.suffix.lower() == ".srt" and c.stem.lower() in (p.stem.lower(), p.name.lower()):
            return c
    return None


def _giay_srt(s):
    h, m, x = s.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(x)


def doc_srt(p: Path):
    """.srt -> chữ có mốc (rải đều theo độ dài chữ trong từng câu phụ đề) — khỏi nhận giọng, chữ đúng như phụ đề"""
    txt = p.read_text(encoding="utf-8-sig", errors="replace").replace("\r", "")
    words = []
    for blk in re.split(r"\n\s*\n", txt):
        m = re.search(r"(\d+:\d+:\d+[,.]\d+)\s*-->\s*(\d+:\d+:\d+[,.]\d+)", blk)
        if not m:
            continue
        a, b = _giay_srt(m.group(1)), _giay_srt(m.group(2))
        lines = blk[m.end():].strip()
        toks = [t for t in re.sub(r"<[^>]+>|\{[^}]+\}", " ", lines).split() if chuan(t)]
        if not toks or b <= a:
            continue
        tot = sum(len(t) + 2 for t in toks)
        cur = a
        for t in toks:
            d = (b - a) * (len(t) + 2) / tot
            words.append({"w": t, "start": round(cur, 3), "end": round(cur + d * 0.9, 3)})
            cur += d
    return words


def chep(folder: Path, p: Path):
    srt = tim_srt(p)
    if srt:
        w = doc_srt(srt)
        if w:
            log(f"  {p.name}: dùng phụ đề {srt.name} ({len(w)} chữ) — bỏ qua nhận giọng")
            return w
        log(f"  [!] {srt.name} không đọc được → nhận giọng")
    cp = folder / "_work" / "dai" / "chep" / f"{_khoa(p)}.json"
    w = jload(cp)
    if w:
        return w
    import prepare
    wav = cp.with_suffix(".wav")
    cp.parent.mkdir(parents=True, exist_ok=True)
    r = run(["ffmpeg", "-y", "-loglevel", "error", "-i", p, "-vn", "-af", "aresample=async=1:first_pts=0", "-ac", "1", "-ar", "16000", wav])
    if r.returncode:
        sys.exit(f"Không đọc được tiếng của {p.name}: {r.stderr[-400:]}")
    log(f"  nhận giọng {p.name} ({probe(p)['dur'] / 60:.1f} phút)…")
    words = prepare.transcribe(wav)
    wav.unlink(missing_ok=True)
    jsave(cp, words)
    return words


# ================================================================ khớp câu kịch bản <-> lời đã nhận
def khop(script_norm: list, src_norm: list) -> dict:
    """{chỉ số chữ kịch bản: chỉ số chữ nguồn} theo chuỗi con chung (difflib, không bỏ chữ hay gặp)"""
    ids = {}
    a = [ids.setdefault(x, len(ids)) for x in script_norm]
    b = [ids.setdefault(x, len(ids)) for x in src_norm]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    m = {}
    for blk in sm.get_matching_blocks():
        if blk.size:
            for k in range(blk.size):
                m[blk.a + k] = blk.b + k
    return m


def ghep(folder: Path):
    folder = Path(folder).resolve()
    work = folder / "_work"
    dd = work / "dai"
    dd.mkdir(parents=True, exist_ok=True)
    kbf, mcs, auds = tim_nguon(folder)
    if not kbf:
        sys.exit("Thiếu kịch bản (kich-ban.txt / .docx) — cần để biết câu nào MC nói trên hình, câu nào lấy giọng đọc.")
    if not mcs and not auds:
        sys.exit("Không thấy video MC hay file giọng đọc trong dự án.")
    log(f"Kịch bản: {kbf.name} · Video MC: {', '.join(p.name for p in mcs) or '(không)'} · Giọng đọc: {', '.join(p.name for p in auds) or '(không)'}")
    cau = tach_cau(doc_kich_ban(kbf))
    if not cau:
        sys.exit("Kịch bản trống.")
    flat, own = [], []
    for c in cau:
        c["a"] = len(flat)
        for t in c["toks"]:
            flat.append(chuan(t))
            own.append(c["i"])
        c["b"] = len(flat)
    log(f"Kịch bản {len(cau)} câu, {len(flat)} chữ. Nhận giọng {len(mcs) + len(auds)} file…")
    nguon = []
    for k, p in enumerate(mcs + auds):
        tien(folder, 0.05 + 0.5 * k / max(1, len(mcs) + len(auds)), f"Nhận giọng {p.name}")
        words = chep(folder, p)
        nguon.append({"file": p, "rel": p.relative_to(folder).as_posix(), "loai": "mc" if p in mcs else "voice", "words": words, "dur": probe(p)["dur"]})
    tien(folder, 0.6, "Khớp từng câu với kịch bản")
    for n in nguon:
        n["map"] = khop(flat, [chuan(w["w"]) for w in n["words"]])
    # chọn nguồn từng câu: MC nói được >= 50% câu -> MC; không thì voice
    for c in cau:
        best = None
        for k, n in enumerate(nguon):
            hit = [n["map"][i] for i in range(c["a"], c["b"]) if i in n["map"]]
            nt = c["b"] - c["a"]
            if not hit:
                continue
            cov = len(hit) / nt
            t0, t1 = n["words"][min(hit)]["start"], n["words"][max(hit)]["end"]
            if t1 - t0 > nt * 0.9 + 4:  # khớp rời rạc (chữ hay gặp) -> không tin
                continue
            need = 0.5 if n["loai"] == "mc" else 0.25
            if cov < need:
                continue
            score = (1 if n["loai"] == "mc" else 0, cov)
            if not best or score > best[0]:
                best = (score, k, t0, t1, cov, min(hit), max(hit))
        if best:
            c.update(src=best[1], t0=best[2], t1=best[3], cov=round(best[4], 2), w0=best[5], w1=best[6])
        else:
            c.update(src=None, cov=0)
    # gom câu liền nhau cùng nguồn + liền mạch trong file nguồn -> đoạn
    segs = []
    for c in cau:
        if c["src"] is None:
            continue
        cur = segs[-1] if segs else None
        if cur and cur["src"] == c["src"] and c["t0"] >= cur["t1"] - 0.3 and c["t0"] - cur["t1"] < GIU_NGUNG:
            cur["t1"] = max(cur["t1"], c["t1"])
            cur["w1"] = max(cur["w1"], c["w1"])
            cur["cau"].append(c["i"])
        else:
            segs.append({"src": c["src"], "t0": c["t0"], "t1": c["t1"], "w0": c["w0"], "w1": c["w1"], "cau": [c["i"]]})
    if not segs:
        sys.exit("Không khớp được câu nào của kịch bản với lời đã nhận — kiểm tra lại kịch bản / file giọng.")
    # mép đoạn: đệm trước 0,12s, sau 0,35s nhưng không lấn sang chữ của câu khác
    for s in segs:
        n = nguon[s["src"]]
        ws = n["words"]
        a = s["t0"] - 0.12
        if s["w0"] > 0:
            a = max(a, ws[s["w0"] - 1]["start"] + 0.25)
        b = s["t1"] + 0.35
        if s["w1"] + 1 < len(ws):
            b = min(b, ws[s["w1"] + 1]["start"] - 0.05)
        s["a"], s["b"] = round(max(0.0, a), 3), round(min(n["dur"], max(b, s["t1"] + 0.05)), 3)
        s["n"] = max(1, round((s["b"] - s["a"]) * FPS))
        s["d"] = s["n"] / FPS
    thieu = [c for c in cau if c["src"] is None]
    log(f"Khớp {len(cau) - len(thieu)}/{len(cau)} câu → {len(segs)} đoạn "
        f"({sum(1 for s in segs if nguon[s['src']]['loai'] == 'mc')} MC, {sum(1 for s in segs if nguon[s['src']]['loai'] == 'voice')} voice).")
    # âm lượng: đo độ to từng file nguồn 1 lần, đưa về -16 LUFS
    tien(folder, 0.62, "Đo độ to từng nguồn")
    for n in nguon:
        r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", n["file"], "-vn", "-af", "ebur128=framelog=quiet", "-f", "null", "-"])
        m = re.findall(r"I:\s*(-?[\d.]+)\s*LUFS", r.stderr)
        n["gain"] = max(-12.0, min(12.0, -16.0 - float(m[-1]))) if m else 0.0
    # dựng từng đoạn: hình (MC thật / nền đen) đúng n khung, tiếng đúng n/30 giây -> ghép không lệch
    od = dd / "doan"
    od.mkdir(exist_ok=True)
    for old in od.glob("*"):
        try:
            old.unlink()
        except Exception:
            pass
    import hw

    def mot(k_s):
        k, s = k_s
        n = nguon[s["src"]]
        vo, ao = od / f"{k:04d}.mp4", od / f"{k:04d}.raw"
        if n["loai"] == "mc":
            w, h = probe(n["file"])["wh"]
            if abs(w / h - W / H) < 0.06:
                vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={FPS},format=yuv420p"
            else:
                vf = (f"split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:5[bg];"
                      f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,fps={FPS},format=yuv420p")
            pre = ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{s['a']:.3f}", "-i", str(n["file"]), "-an", "-vf", vf, "-frames:v", str(s["n"])]
        else:
            pre = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=black:s={W}x{H}:r={FPS}", "-an", "-vf", "format=yuv420p",
                   "-frames:v", str(s["n"])]
        r = hw.run_enc(pre, ["-r", str(FPS)], str(vo))
        if r.returncode:
            return k, "hình: " + (r.stderr or "")[-300:]
        ns = round(s["n"] / FPS * SR)
        fo = max(0.0, s["d"] - 0.04)
        af = (f"volume={n['gain']:.2f}dB,aresample={SR},aformat=sample_fmts=s16:sample_rates={SR}:channel_layouts=stereo,"
              f"afade=t=in:d=0.02,afade=t=out:st={fo:.3f}:d=0.04,apad,atrim=end_sample={ns}")
        r = run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{s['a']:.3f}", "-t", f"{s['d'] + 0.2:.3f}", "-i", n["file"], "-vn", "-af", af,
                 "-f", "s16le", "-ac", "2", "-ar", str(SR), ao])
        if r.returncode:
            return k, "tiếng: " + (r.stderr or "")[-300:]
        return k, None

    tien(folder, 0.65, f"Dựng {len(segs)} đoạn")
    loi = []
    with cf.ThreadPoolExecutor(3) as ex:
        for i, (k, e) in enumerate(ex.map(mot, list(enumerate(segs)))):
            if e:
                loi.append(f"đoạn {k + 1}: {e}")
            if i % 10 == 0:
                tien(folder, 0.65 + 0.25 * i / len(segs), f"Dựng đoạn {i + 1}/{len(segs)}")
    if loi:
        sys.exit("Lỗi dựng đoạn:\n" + "\n".join(loi[:5]))
    # tiếng liền 1 file (đúng từng mẫu) + hình nối không mã hoá lại
    wavp = dd / "tieng.wav"
    with wave.open(str(wavp), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        for k, s in enumerate(segs):
            ns = round(s["n"] / FPS * SR)
            b = (od / f"{k:04d}.raw").read_bytes()[: ns * 4]
            wf.writeframes(b + b"\0" * (ns * 4 - len(b)))
    lst = dd / "doan.txt"
    lst.write_text("".join(f"file '{(od / f'{k:04d}.mp4').as_posix()}'\n" for k in range(len(segs))), encoding="utf-8")
    out = work / "ghep.mp4"
    tien(folder, 0.92, "Ghép mạch chính")
    r = run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wavp, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
             "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out) + ".tmp.mp4"])
    if r.returncode:
        sys.exit("Ghép mạch chính lỗi: " + r.stderr[-600:])
    os.replace(str(out) + ".tmp.mp4", out)
    for f in list(od.glob("*.raw")) + [wavp]:
        try:
            f.unlink()
        except Exception:
            pass
    # mốc: đoạn trên mạch chính, chữ kịch bản theo thời gian (phụ đề đúng chính tả)
    acc, doan, words = 0.0, [], []
    for s in segs:
        n = nguon[s["src"]]
        s["s"], s["e"] = round(acc, 3), round(acc + s["d"], 3)
        doan.append({"loai": n["loai"], "file": n["rel"], "tu": s["a"], "den": round(s["a"] + s["d"], 3), "s": s["s"], "e": s["e"], "cau": s["cau"]})
        for ci in s["cau"]:
            c = cau[ci]
            c["src_loai"] = n["loai"]
            ts = []
            for i in range(c["a"], c["b"]):
                j = n["map"].get(i)
                if j is not None and s["a"] - 0.5 <= n["words"][j]["start"] <= s["a"] + s["d"] + 0.5:
                    ts.append((n["words"][j]["start"] - s["a"] + acc, n["words"][j]["end"] - s["a"] + acc))
                else:
                    ts.append(None)
            # chữ không khớp: chia đều giữa 2 chữ có mốc
            known = [k for k, t in enumerate(ts) if t]
            if not known:
                continue
            k0, k1 = known[0], known[-1]
            for k in range(len(ts)):
                if ts[k] is None:
                    lo = max([q for q in known if q < k], default=None)
                    hi = min([q for q in known if q > k], default=None)
                    if lo is not None and hi is not None:
                        f = (k - lo) / (hi - lo)
                        st = ts[lo][1] + (ts[hi][0] - ts[lo][1]) * f
                    elif lo is not None:  # đuôi câu: rải trong chỗ còn lại của đoạn
                        room = max(0.1, s["e"] - 0.05 - ts[k1][1])
                        st = ts[k1][1] + min(0.3, room / (len(ts) - k1)) * (k - k1)
                    else:
                        room = max(0.1, ts[k0][0] - s["s"])
                        st = ts[k0][0] - min(0.3, room / (k0 + 1)) * (k0 - k + 1)
                    ts[k] = (st, st + 0.22)
            c["s"], c["e"] = round(max(s["s"], ts[0][0]), 2), round(min(s["e"], ts[-1][1]), 2)
            for t, (a, b) in zip(c["toks"], ts):
                words.append({"w": t, "start": round(max(s["s"], a), 2), "end": round(min(s["e"], max(a + 0.05, b)), 2), "cau": ci})
        acc += s["d"]
    words.sort(key=lambda w: w["start"])
    for k in range(len(words) - 1):  # mốc tăng dần, không chồng
        if words[k]["end"] > words[k + 1]["start"]:
            words[k]["end"] = max(words[k]["start"] + 0.02, words[k + 1]["start"])
    import prepare
    info = {"video": "_work/ghep.mp4", "durationSec": round(acc, 3), "width": W, "height": H, "fps": FPS, "mode": "dai",
            "clips": [n["rel"] for n in nguon]}
    (work / "words.json").write_text(json.dumps([{k: w[k] for k in ("w", "start", "end")} for w in words], ensure_ascii=False), encoding="utf-8")
    (work / "transcript.txt").write_text(prepare.readable(words), encoding="utf-8")
    joins = [d["s"] for d in doan[1:]]
    (work / "cuts.json").write_text(json.dumps(joins), encoding="utf-8")
    (work / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    for nm in ("words", "transcript", "info"):
        src = work / (nm + (".txt" if nm == "transcript" else ".json"))
        (work / (nm + "_full" + src.suffix)).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
    (work / "cuts_full.json").write_text(json.dumps(joins), encoding="utf-8")
    (work / "clips.json").unlink(missing_ok=True)
    (work / "edit.mp4").unlink(missing_ok=True)
    jsave(folder / "khung.json", {"format": "16:9"})
    jsave(dd / "doan.json", doan)
    jsave(dd / "cau.json", [{k: c.get(k) for k in ("i", "text", "s", "e", "src_loai", "cov", "hint")} for c in cau])
    # cảnh báo
    cb = []
    for c in thieu:
        cb.append(f"Câu {c['i'] + 1} không thấy trong file nào (đọc khác kịch bản?): «{c['text'][:80]}»")
    mc_tho = [c for c in cau if c.get("hint") == "mc" and c.get("src_loai") == "voice"]
    if mc_tho:
        cb.append(f"{len(mc_tho)} câu kịch bản ghi MC nhưng không thấy trong video MC → dùng giọng đọc (vd câu {mc_tho[0]['i'] + 1}).")
    jsave(dd / "canh-bao.json", cb)
    tien(folder, 0.97, "Ảnh xem nhanh")
    _sheet(folder, doan)
    mc_t = sum(d["e"] - d["s"] for d in doan if d["loai"] == "mc")
    log(f"XONG → _work/ghep.mp4 {acc / 60:.1f} phút ({mc_t / 60:.1f} phút MC lên hình, {(acc - mc_t) / 60:.1f} phút giọng đọc cần minh hoạ), khung 16:9.")
    for w in cb[:12]:
        log("⚠ " + w)
    if len(cb) > 12:
        log(f"⚠ … còn {len(cb) - 12} cảnh báo trong _work/dai/canh-bao.json")
    log('Tiếp: python scripts/video_dai.py de "<folder>"')


def _sheet(folder: Path, doan):
    """ảnh 16 khung phần MC (xem bối cảnh quay, trang phục, ánh sáng để chọn phong cách)"""
    try:
        from PIL import Image
        mc = [d for d in doan if d["loai"] == "mc"]
        if not mc:
            return
        ts = []
        tot = sum(d["e"] - d["s"] for d in mc)
        for k in range(16):
            x = tot * (k + 0.5) / 16
            for d in mc:
                if x <= d["e"] - d["s"]:
                    ts.append(d["s"] + x)
                    break
                x -= d["e"] - d["s"]
        tiles = []
        for t in ts:
            r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(folder / "_work" / "ghep.mp4"), "-frames:v", "1",
                                "-vf", "scale=480:270", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
            if r.stdout:
                import io
                tiles.append((t, Image.open(io.BytesIO(r.stdout)).convert("RGB")))
        sh = Image.new("RGB", (4 * 480, 4 * 270), "black")
        from PIL import ImageDraw
        d = ImageDraw.Draw(sh)
        for k, (t, im) in enumerate(tiles):
            sh.paste(im, ((k % 4) * 480, (k // 4) * 270))
            d.text(((k % 4) * 480 + 6, (k // 4) * 270 + 4), f"{int(t // 60)}:{t % 60:04.1f}", fill="yellow")
        sh.save(folder / "_work" / "sheet.jpg", quality=82)
    except Exception as e:  # noqa
        log("[!] không làm được ảnh xem nhanh:", e)


# ================================================================ ĐỀ DỰNG cho Claude
def _mmss(t):
    return f"{int(t // 60):02d}:{t % 60:04.1f}"


TL_QUY_TAC = r"""
## T. TƯ LIỆU RIÊNG CỦA NGƯỜI DÙNG — ƯU TIÊN SỐ 1 (trên cả canhai / Pixabay)
Người dùng tự tải tư liệu cho RIÊNG video này. XEM HẾT `_work/dai/tu-lieu/xem-NN.jpg` (ô #số; video có 3 khung nhỏ đầu–giữa–cuối);
ảnh nào chưa rõ thì mở riêng file đó. Ghi mô tả ngắn từng file vào "mo_ta" trong `_work/dai/tu-lieu.json` (lần sau khỏi xem lại).
- Dòng: `t|dur|tulieu|{"file":"<tên trong danh sách dưới, hoặc #số>"}` + tuỳ chọn `"lia":"vao|ra|trai|phai"` (ảnh), `"tu":<giây bắt đầu
  trong clip>` + `"toc":0.5–1` (video), `"chu":{…}` như dòng anh.
- ĐẶT ĐÚNG CHỖ NỘI DUNG NHẮC ĐẾN: tìm trong mục D câu nhắc tới người / nơi / đồ vật / sự việc có trong tư liệu → t = mốc câu đó − 0,3;
  dur = tới hết câu (ảnh 3–8s; cần lâu hơn thì nối tư liệu khác cùng ý; video ≤ độ dài clip). Nhiều tư liệu cùng ý → xếp liền theo lời kể.
- ✍ GHI CHÚ của người dùng = YÊU CẦU, làm đúng (chỗ hiện, bao lâu…).
- Không câu nào nhắc thẳng → đặt ở đoạn đang nói về chủ đề gần nhất; hoàn toàn không hợp → bỏ, ghi lý do trong PHAN_TICH. Mỗi file dùng
  1 lần, trừ khi truyện nhắc lại đúng thứ đó.
- Giữ màu thật, KHÔNG che mặt, KHÔNG tranh hoá; KHÔNG chồng canhai lên tư liệu (cần nhìn rõ). Video tư liệu tự tắt tiếng. Ảnh dọc /
  vuông tool tự đặt giữa khung, hai bên là chính ảnh đó làm mờ.
- ẢNH TRÁM (đánh dấu TRÁM): không gắn câu nào — `nhap` tự lấp khe trống trong đoạn giọng đọc trước khi phải đặt thẻ chữ; nên chủ động
  dùng ở đoạn nói chung chung (cảm xúc, thời gian trôi) thay cho Pixabay.
- Chỗ không có tư liệu → nguồn khác như mục B. Sau nhap: `kiem` báo tư liệu chưa dùng; đổi 1 chỗ sang tư liệu: thay.txt `g012|tl:<tên>`.
Danh sách:
"""

QUY_TAC = r"""
## 0. MỨC CHỦ ĐỘNG — chạy `python scripts/muc.py xem "<dự án>"` (huong-dan/muc-chu-dong.md mục 3)
Hiểu nội dung (bản đồ chương, cao trào, chỗ người xem dễ bỏ đi) + intro 30–60 s, mở đầu mỗi chương, 2–3 cao trào, kết: làm ĐỦ mức đã chọn
(mức 4–5: viết `_work/dai/y-do.md` trước bảng dựng, tự chế cảnh / hiệu ứng riêng cho các đoạn đỉnh, thử phương án, xem dày). Phần thân: mức − 1.
Mức 1–2: theo quy tắc dưới, dùng mẫu / kho có sẵn. Ghi mức đã làm vào đầu bao-cao.

## A. PHÂN TÍCH TRƯỚC KHI DỰNG (BẮT BUỘC — viết thành khối PHAN_TICH đầu bảng dựng)
Đọc HẾT lời đọc + xem `_work/sheet.jpg` (khung hình phần MC) rồi trả lời từng ý, ngắn gọn:
1. Thể loại & mục đích: kể chuyện / vụ án / tâm lý – đời sống / lịch sử / kiến thức – tài chính / du lịch – BĐS / tin tức – bình luận…
2. Bối cảnh câu chuyện: quốc gia, vùng (thành thị / nông thôn / miền biển…), THỜI KỲ (năm, thập niên), mùa – thời tiết, nơi chốn chính.
   Nhân vật: giới, tuổi, nghề, hoàn cảnh. → quyết định TỪ KHOÁ cảnh (thêm "vietnam"/"asian" khi cần; tránh tuyết, nhà Âu, xe hiện đại cho
   truyện thời trước; tránh laptop/điện thoại thông minh cho truyện trước 2005).
3. Mạch cảm xúc theo CHƯƠNG (chia 4–10 chương theo nội dung): mỗi chương 1 dòng: mốc · tên chương · cảm xúc chủ đạo · nhịp (chậm/vừa/dồn).
4. PHONG CÁCH chọn cho video này, có LÝ DO gắn với 1–3: tông màu (màu chính / màu nhấn), font tiêu đề + font chữ trích (chọn trong
   remotion/fonts.json, có dấu tiếng Việt), kiểu chữ trên cảnh, chuyển cảnh, tốc độ cảnh quay (chậm cho truyện buồn / hồi tưởng),
   nhạc nền (tâm trạng, hay không nhạc), phụ đề (LUÔN BẬT — chỉ chọn cỡ / font / màu), loại minh hoạ chủ đạo. Hai video khác nội dung PHẢI ra 2 phong cách khác nhau.
   Gợi ý (không bắt buộc):
   - Vụ án / bí ẩn: tối, lạnh (xanh đen, đỏ sẫm nhấn), chữ đánh máy / condensed (Oswald, Barlow Condensed, Chakra Petch), cảnh đêm, mưa,
     đèn đường, hồ sơ; chuyển cảnh cắt hoặc mờ nhanh; nhịp có đoạn dồn.
   - Tâm lý – gia đình – kể chuyện đời: ấm, chậm (kem / nâu / cam nhạt), chữ trích serif nghiêng (Cormorant Garamond, Playfair Display,
     Lora-kiểu: Literata, Spectral), cảnh đời thường không lộ mặt, toc 0,7–0,85, mờ chồng chậm.
   - Lịch sử / hoài niệm: ngà – sepia, serif cổ (EB Garamond, Prata, Noto Serif Display), ảnh tư liệu Openverse, lia chậm trên ảnh.
   - Kiến thức / tài chính / tin tức: sạch, tương phản (trắng + 1 màu nhấn), sans đậm (Be Vietnam Pro, Montserrat, Inter Tight),
     nhịp vừa – nhanh, chữ số liệu / mốc nhiều hơn, cảnh thành phố, văn phòng, tiền.
   - Du lịch / BĐS: sáng, tươi, ảnh địa danh thật (Openverse), flycam, chữ tên địa danh.
5. BỘ MINH HOẠ (mục B2) hợp nội dung — ghi vào PHONG_CACH "bo"; liệt kê các ĐỒ HOẠ DỰNG THEO NỘI DUNG sẽ làm (tin nhắn nào, cuộc gọi nào,
   dòng thời gian mốc nào, sơ đồ nơi nào…) — mỗi chi tiết cụ thể có trong truyện là 1 cơ hội đồ hoạ, ĐẮT hơn mọi cảnh stock.
6. Ước lượng: số dòng bảng dựng, tỉ lệ cảnh quay / ảnh / đồ hoạ / thẻ chữ.

## B. QUY TẮC DỰNG
- Phần MC lên hình: KHÔNG phủ cảnh minh hoạ (người xem cần thấy người kể; tool tự cắt phần lấn) — nhưng làm SINH ĐỘNG như quay NHIỀU GÓC
  MÁY (chốt 15/12) bằng dòng `mc`:
  · `"goc"`: toan | trung (1,18) | can (1,42) | lech (1,3 — đẩy MC sang 1 bên, mở NỬA TƯỜNG TRỐNG cho chữ); `"chuyen"`: lia (mặc định — máy trôi
    êm vào / ra) | cat (đổi góc tức thì, cho câu chốt). Cần PHONG_CACH `"mc_mat": {"x": …, "y": …}` = tâm mặt MC (tỉ lệ khung 0–1, ước từ
    sheet.jpg — đo trên khung TOÀN, không phải khung đã zoom). GIỮ GÓC LÂU cho người xem đỡ chóng mặt (người dùng chốt 15/12): mỗi góc ≥ 20–40s,
    đoạn chào / hook đầu video chỉ 2–3 lần đổi góc (vd: lệch suốt hook có từ khoá → cận 1 câu chốt → lệch khi xướng tên truyện); ưu tiên
    `lia` (máy trôi êm), `cat` chỉ 1–2 lần cả video cho câu chốt lớn; toàn ≥ 40% thời gian MC; đổi góc ở đầu câu (mốc mục D).
  · Chữ trên MC: `"chu"` kiểu `tu_khoa` (1–3 từ IN HOA ở nửa tường trống + dòng phụ) ~1 lần / 30–60s cho con số, câu chốt, tên chương
    mới; `moc` / `ten` như cũ. Từ khoá PHẢI nằm trong 1 dòng `mc` goc lech dài (viết lệch 20–40s rồi đặt các từ khoá bên trong) — thiếu
    thì tool tự mở góc lệch ≥ 10s cho riêng từ khoá đó (dễ thành đổi góc dày). Không chữ nào đè mặt.
  · CHUYỂN VÀO TRUYỆN (bắt buộc): ngay sau câu giới thiệu tên tác phẩm / mời nghe, trước câu đầu tiên của nội dung chính, đặt
    `canhai` `canh/vao-truyen` `"tren_mc": true, "z": 40, "sfx": "reverse", "sfx2": [{"ten": "boom", "luc": 0.9, "vol": 0.55}]` vào khoảng
    lặng giữa 2 câu (2,5–4,5s; ngắn hơn thì dời mốc câu sau không được — chọn chỗ lặng dài nhất ở đó), data {chu: "Câu chuyện bắt đầu"}
    (hoặc tên chương 1). Màn tối phủ, vệt sáng quét, chữ nhỏ, rồi tan vào cảnh đầu — người xem biết đã vào truyện.
  · THẺ TÊN TRUYỆN (bắt buộc): lúc MC xướng tên truyện (thường ngay sau lời chào / hook) → dòng `canhai` `canh/ten-truyen` `"tren_mc": true`
    6–10s, data {ten, duoi: "Tác giả: …" nếu kịch bản có, luc: giây tên bắt đầu trong khối} + dòng `mc` goc lech cùng mốc.
  · TÓM TẮT BÀI HỌC (bắt buộc nếu kịch bản có đoạn rút ra bài học / lời khuyên trước lời chào kết): `canhai` `canh/bai-hoc` `"tren_mc": true`
    data {tieu, dong: [{chu ≤ 60 ký tự, luc}] 2–4 dòng đúng lúc MC nói} + `mc` goc lech cùng mốc. Lời kêu gọi đăng ký: `mc` chu tu_khoa
    nhỏ ("ĐĂNG KÝ KÊNH", phụ: lời mời ngắn), không nhấp nháy. Màu / font hai thẻ tự theo PHONG_CACH (không cần ghi trong data).
- Khoảng giọng đọc (VO): PHẢI PHỦ KÍN bằng cảnh — tool tự kéo dài cảnh để lấp khe nhỏ, nhưng hãy viết đủ.
- Minh hoạ theo CẢM XÚC & BỐI CẢNH của đoạn, không theo nghĩa đen từng chữ. PHÉP SO SÁNH / ẨN DỤ ("lạnh như nước giếng", "im như tờ",
  "nặng như đá") KHÔNG minh hoạ vật được so sánh — minh hoạ NƠI CHỐN / HÀNH ĐỘNG thật đang xảy ra (bà nắm tay cháu trong phòng làm việc),
  câu văn đắt thì để thành chữ trích. Trước khi ghi từ khoá, tự hỏi: "người xem đang ở ĐÂU, nhìn THẤY gì trong cảnh thật này?". Ưu tiên hình ĐÚNG NỘI DUNG không lộ mặt (tay, bóng lưng, đồ vật,
  nơi chốn, thời tiết, ánh sáng) — ẢNH đúng tốt hơn video lạc (xem mục ẢNH TRƯỚC dưới). Chi tiết cụ thể (tin nhắn, lời nói đắt giá, tên, ngày giờ) → chữ trên cảnh.
- Nhịp SÓNG: chậm 8–15s · vừa 5–8s · dồn 3–5s theo cảm xúc từng chương; trung bình ~7s/cảnh. Không 2 cảnh cùng từ khoá liền nhau.
- Từ khoá: 2–3 DANH TỪ TIẾNG ANH kiểu thẻ Pixabay tả đúng cái người xem THẤY ("rain window", "old letters", "hospital corridor",
  "rice field vietnam"). Từ khoá 5–6 chữ thường không ra kết quả. `tk2` = 1–2 cách tả khác cho cùng cảnh.
- Chữ trên cảnh: ~1 lần / 45–90s cho câu đắt giá, mốc thời gian, tên nơi chốn; không chép cả đoạn dài; ≤ 2 dòng, ≤ 90 ký tự.
- Mở đầu (30s đầu) phải có HOOK hình mạnh; sau hook có thể đặt `chu` kiểu `tieu_de` (tên video / tên chương 1).
- Không máu me, thi thể, vũ khí cận cảnh, trẻ em lộ mặt. Ảnh người thật / báo chí: KHÔNG tự lấy.
- THỨ TỰ ƯU TIÊN NGUỒN HÌNH: (0) TƯ LIỆU RIÊNG CỦA NGƯỜI DÙNG (mục T — nếu dự án có) · (1) ĐỒ HOẠ AI VIẾT RIÊNG CHO TRUYỆN (`canhai` — HTML/GSAP, nền trong suốt, CHỒNG LÊN 1 dòng `canh`
  cùng mốc) cho mọi chi tiết cụ thể (tin nhắn, ngày giờ, sơ đồ nhà, đường đi, quan hệ, giấy tờ). Bộ đồ hoạ cũ (`dohoa`) ĐÃ TẮT;
  (2) KHO CẢNH RIÊNG của kênh (`canh` có `cam_xuc` — cảnh tự quay, đúng bối cảnh Việt Nam); (3) ẢNH (`anh`, nguồn "ov" trước) cho mọi
  nơi chốn / đồ vật / sự việc cụ thể; (4) video Pixabay (`canh`) CHỈ khi cảnh cần CHUYỂN ĐỘNG và dễ tìm đúng (mưa, quạt quay, xe chạy đêm,
  tay gõ điện thoại, khói, đèn xe) — chỉ để lấp không khí. Ảnh trông lạc / rời rạc → TRANH HOÁ (`ve`) nếu người dùng không cấm lọc màu.
- ẢNH TRƯỚC, VIDEO KHI KHỚP (người dùng chốt 15/12 — mặc định mọi video dài): video Pixabay ít cảnh Việt Nam, hay lạc bối cảnh (motel Mỹ,
  xe cảnh sát Mỹ, chợ Trung Đông…); ảnh (nhất là Openverse) dễ khớp đúng chi tiết truyện. Tỉ lệ đoạn giọng đọc gợi ý: ẢNH ~45–55% ·
  video ~20–30% · đồ hoạ canhai 15–25% · thẻ chữ ~5%. Cách cho ảnh SINH ĐỘNG: mỗi ảnh 4–6s (không > 6s; lời dài → 2–3 ảnh), `lia` đổi
  liên tục vao / ra / trai / phai (2 ảnh liền nhau không cùng chiều), chữ mốc / trích hiện đúng lúc nói. Từ khoá ảnh: nguồn "ov" dùng
  tiếng Anh mô tả kiểu tiêu đề ảnh Flickr / Wikimedia ("Vietnam market stall", "guesthouse Vietnam", "flip flops"); thêm "Vietnam" khi
  cần đúng bối cảnh. Ảnh Openverse tự ghi nguồn nhỏ ở góc + ghi danh sách nguồn vào bao-cao.md (dán vào mô tả YouTube). Không ảnh người lộ mặt.

## B2. BỘ MINH HOẠ THEO NỘI DUNG (PHONG_CACH "bo" — tool kiểm tỉ lệ thời lượng trong đoạn giọng đọc)
| bo | Nội dung | Tỉ lệ gợi ý | Đồ hoạ hợp |
|---|---|---|---|
| tam_ly | truyện tâm lý, gia đình, kể chuyện đời | ảnh 40–55% · cảnh 20–35% · đồ hoạ 5–20% · thẻ chữ 5–15% | canhai: tin nhắn, cuộc gọi, chuyển ngày, câu trích viết tay; ảnh ve mau_nuoc/chi |
| vu_an | vụ án, điều tra, bí ẩn | ảnh 35–55% · đồ hoạ 15–35% · cảnh 15–30% | canhai: sơ đồ nhà / đường đi, dòng thời gian, quan hệ nhân vật, giấy tờ; ảnh khung ho_so / mat_ban / tuong |
| lich_su | lịch sử, hoài niệm, nhân vật xưa | ảnh 40–70% · đồ hoạ 10–30% · cảnh 10–35% | canhai: bản đồ, dòng thời gian, trang báo cũ; ảnh ve son_dau / bao_in, khung polaroid |
| kien_thuc | kiến thức, tài chính, tin tức, bình luận | đồ hoạ 30–60% · cảnh 20–45% · thẻ chữ 5–20% | canhai: số liệu, biểu đồ, so sánh, quy trình |
| du_lich | du lịch, BĐS, địa danh | ảnh 30–60% · cảnh 30–60% · đồ hoạ 5–15% | canhai: bản đồ đường đi; ảnh thật Openverse lia chậm |
Không có bộ hợp → "tu_do" và tự đặt tỉ lệ trong PHAN_TICH.

## C. ĐỊNH DẠNG BẢNG DỰNG (1 file .txt, mỗi dòng 1 lệnh; t, dur tính bằng GIÂY trên mạch chính ở trên)
```
PHAN_TICH: <khối phân tích mục A, nhiều dòng được — kết thúc bằng dòng HET_PHAN_TICH>
HET_PHAN_TICH
PHONG_CACH|{"ten":"<tên phong cách>","mau":"#F2E8D5","nhan":"#C8553D","font_tieu_de":"Playfair Display","font_chu":"Be Vietnam Pro",
            "font_trich":"Cormorant Garamond","chuyen":"fade","chuyen_dur":0.6,"toc":0.85,
            "phu_de":{"bat":true,"co":46,"font":"Be Vietnam Pro","mau":"#FFFFFF"},"nhac":"sad piano","nhac_vol":0.04,
            "bo":"tam_ly","ve":"mau_nuoc","nen":{"muc":"ro","am":0.5},"mc_mat":{"x":0.37,"y":0.34}}
t|dur|canh|{"canh":"<người xem thấy gì, tiếng Việt>","tu_khoa":"rain window night","tk2":["window raindrops","rainy street night"],
            "toc":0.8,"chu":{"kieu":"trich","chu":"Câu nói đắt giá…","phu":"— Lan"}}
t|dur|anh|{"canh":"…","tu_khoa":"Hoan Kiem Lake","nguon":"ov","lia":"vao","chu":{"kieu":"moc","chu":"HÀ NỘI · 1998"}}
t|dur|chu|{"kieu":"tieu_de","chu":"CHƯƠNG 2","phu":"Người đàn bà trong mưa","nen":"toi"}
t|dur|mc|{"chu":{"kieu":"ten","chu":"Nguyễn Văn A","phu":"Người kể chuyện"}}
t|dur|mc|{"goc":"lech","chuyen":"lia","chu":{"kieu":"tu_khoa","chu":"BA THÁNG","phu":"gần trăm buổi tối nhắn tin"}}
t|dur|mc|{"goc":"can","chuyen":"cat"}
t|dur|canhai|{"canh":"canh/ten-truyen","tren_mc":true,"data":{"ten":"Cái Tên Trong Cuốn Sổ","duoi":"Tác giả: …","luc":1.4}}
t|dur|canhai|{"canh":"canh/vao-truyen","tren_mc":true,"z":40,"sfx":"reverse","sfx2":[{"ten":"boom","luc":0.9,"vol":0.55}],"data":{"chu":"Câu chuyện bắt đầu"}}
t|dur|canhai|{"canh":"canh/bai-hoc","tren_mc":true,"data":{"tieu":"Điều đọng lại","dong":[{"chu":"…","luc":0.7}]}}
t|dur|canh|{"canh":"mưa trên mái hiên","cam_xuc":"buon","tu_khoa":"rain roof","tk2":["rain eaves"]}      ← lấy KHO RIÊNG trước (nếu có)
t|dur|anh|{"canh":"phố cổ","tu_khoa":"Hanoi old quarter","nguon":"ov","ve":"son_dau"}
t|dur|canh|{"canh":"bàn tay cầm điện thoại trong bóng tối","tu_khoa":"phone dark","tk2":["phone night"]}     ← nền cho cảnh AI cùng mốc
t|dur|canhai|{"canh":"canh/tin-nhan-dem","data":{"gio":"03:52","tin":[{"ai":"toi","chu":"Dì kêu anh về liền"}]}}
t|dur|canhai|{"canh":"<thư mục cảnh AI trong <dự án>/canh/ hoặc canh-ai/san/…>","data":{…},"w":1920,"h":1080}
t|0|chuong|{"ten":"Đêm định mệnh","cam_xuc":"cang_thang"}      ← đầu MỖI chương (kể cả chương 1 ở 0): nhạc + tiếng chuyển chương
```
- `chuong` (BẮT BUỘC, theo đúng các chương ở mục A.3): `cam_xuc` nhạc = {NHAC_CX_DS}. Chương liền nhau cùng cảm xúc
  → 1 bài chạy liền; đổi cảm xúc → mờ chồng 3s sang bài mới. Tool tự đặt 1 tiếng chuyển NHẸ ("whoosh-nhe", 35%) ngay đầu mỗi chương (trừ
  chương mở đầu) — KHÔNG thêm sfx ở chỗ khác (người dùng chốt: video dài ít sound effect). Tuỳ chọn: `"sfx": false` (bỏ tiếng chương đó) ·
  `"sfx": "<tên khác>"` · `"nhac": "tat"` (chương im nhạc — khoảnh khắc nặng nề, lời trăn trối…) · `"nhac": "<tên bài trong kho>"` ·
  `"khong_khi": "mua|mua-mai-nha|gio|dem-con-trung"` = LỚP KHÔNG KHÍ rất nhỏ dưới nhạc suốt chương đó (cảnh mưa, đêm quê, gió lạnh) —
  chỉ khi truyện thật sự ở trong không khí đó; `"khong_khi_vol"` 0,15–1 (mặc định 0,5 so với nhạc).
- `t|0|am|{"ten":"go-cua","vol":0.4}` = TIẾNG ĐỜI THƯỜNG đúng câu nhắc (t = lúc lời đọc nói tới): go-cua · dong-cua · buoc-chan-trong-nha ·
  buoc-chan-ngoai-duong · dong-ho · chuong-dien-thoai · cho-sua · tho-dai · khoc-nu · khoc-nam · coi-cuu-thuong · sam · xe-may.
  ÍT MÀ ĐÚNG CHỖ: chỉ 4–8 khoảnh khắc quan trọng / video (tiếng gõ cửa lúc tin dữ đến, chuông điện thoại nửa đêm…), không câu nào nhắc
  cũng chèn; `vol` 0,25–0,5 (khóc / thở dài ≤ 0,3).
  NHẠC VỪA PHẢI, không gây khó chịu: PHONG_CACH `"nhac_vol"` 0,03–0,06 (mặc định 0,04 — người dùng chốt 16/12 sau khi tự chỉnh "ke khieng quan tai"; ≈ thấp hơn giọng ~28 dB, chỉ để có không khí); `"nhac": "khong"` = không nhạc.
  Nhạc lấy KHO NHẠC RIÊNG (bài YouTube Audio Library người dùng tải, theo thư mục cảm xúc) trước, thiếu mới tìm Openverse (tự ghi nguồn).
- `canh`: VIDEO Pixabay (giấy phép miễn phí, không cần ghi nguồn). `toc` 0,5–1 (chậm hơn cho truyện buồn; mặc định theo PHONG_CACH).
  `anh`: ẢNH tĩnh có lia / phóng chậm (`lia`: vao | ra | trai | phai). `nguon`: "pixabay" (mặc định) | "ov" (Openverse — ảnh địa danh, sự vật
  cụ thể, ảnh lịch sử; tool tự ghi nguồn ở góc ảnh). `chu` (không bắt buộc) = chữ chồng lên cảnh:
  kieu `trich` (câu nói / câu văn đắt giá, giữa khung, có lớp tối) · `moc` (mốc thời gian / nơi chốn, góc trên trái) ·
  `ten` (tên + vai trò, dưới trái) · `tieu_de` (chữ to giữa khung).
- `chu` đứng riêng: thẻ chữ (mặc định trên nền tối của phong cách — `"nen":"toi"`; `"nen":"canh"` = chữ chồng lên cảnh đang chạy).
- `mc`: góc máy (`goc`, `chuyen`) + chữ (`chu`: tu_khoa / moc / ten) trên phần MC — xem mục B. Thẻ tên truyện / bài học = `canhai` có `"tren_mc": true`.
- `canhai`: ĐỒ HOẠ CHÍNH — cảnh AI tự viết cho đúng truyện (canh-ai/HUONG-DAN.md; mẫu khung ngang đã duyệt: canh-ai/mau-ngang/ — tin
  nhắn, chuyển ngày, sơ đồ nhà vẽ tay). Tạo: `canh_ai.py moi "<dự án>" <tên>` rồi viết lại khung 1920×1080 (data-width 1920, data-height 1080,
  VideoScene width/height), nền TRONG SUỐT, màu / font theo PHONG_CACH, chuyển động mềm (nhoè khi chạy, outBack / inOutCubic, máy đẩy
  chậm), xem `canh_ai.py thu`. Đặt CÙNG MỐC với 1 dòng `canh` làm nền. Dựng bằng Chrome (~16 khung/giây): 8–15 cảnh × 5–10s / video là hợp.
  · MẪU EXPLAINER (129 mẫu kiểu Vox / Kurzgesagt / Fern / LEMMiNO — số liệu, bản đồ, hiện trường 3D, mặt cắt, hồ sơ; canh-ai/ev/HUONG-DAN.md,
    danh sách canh-ai/ev/DANH-SACH.md): `canh_ai.py ev moi "<dự án>" <tên> <id>` rồi VIẾT LẠI chữ / số / thời lượng theo kịch bản
    (chữ gốc tiếng Anh). Cảnh PHỦ KÍN khung → không cần dòng `canh` nền; đặt trong đoạn giọng đọc. Một video dùng nhiều mẫu khác nhau
    cho từng khoảnh khắc; mẫu [3D] dựng chậm → 2–5 cảnh 3D / video.
- `cam_xuc` (dòng `canh`): mã thư mục trong KHO CẢNH RIÊNG — {CAM_XUC_DS}.
  Có clip hợp trong kho → dùng kho (đúng bối cảnh, không lặp trong 30 ngày); hết → Pixabay theo tu_khoa. Luôn ghi cả cam_xuc lẫn tu_khoa.
- `anh` thêm `ve` (tranh hoá, mặc định theo PHONG_CACH "ve"): son_dau (sơn dầu vẽ bay) · mau_nuoc · chi (phác chì) · muc (nét mực) ·
  bao_in (in báo chấm tram) · xam — chỉ lọc ảnh, vẫn lia / phóng chậm như ảnh thường.
- CẢNH QUAY = NỀN KHÔNG KHÍ: tool tự cắt đúng đoạn, làm chậm, CHỈNH MÀU theo phong cách (ấm / lạnh theo màu nhấn), hạt phim, tối viền;
  cảnh nằm dưới 1 cảnh AI tự LÀM MỜ HẲN (chi tiết lạc không còn đọc ra). Ghi đè từng dòng: `"nen": "goc|ro|mo|rat_mo"`; cả video:
  PHONG_CACH `"nen": {"muc": "ro", "bao_hoa": 0.78, "sang": -0.04, "am": 0.5, "hat": true, "vien": true}`. Vì vậy cảnh quay chỉ cần đúng
  KHÔNG KHÍ (ánh sáng, nơi chốn, thời tiết, nhịp) — nội dung cụ thể để cảnh AI gánh.
- Màu chữ / font không ghi → theo PHONG_CACH. Dòng trống / dòng bắt đầu bằng # được bỏ qua.
"""


def de(folder: Path):
    folder = Path(folder).resolve()
    dd = folder / "_work" / "dai"
    cau = jload(dd / "cau.json")
    doan = jload(dd / "doan.json")
    if not cau or not doan:
        sys.exit('Chưa ghép mạch chính: python scripts/nho_may.py dai "<folder>" ghep')
    info = jload(folder / "_work" / "info.json", {})
    T = info.get("durationSec") or doan[-1]["e"]
    vo = [d for d in doan if d["loai"] == "voice"]
    mc_t = sum(d["e"] - d["s"] for d in doan if d["loai"] == "mc")
    # gộp các đoạn voice liền nhau
    khoi = []
    for d in doan:
        if khoi and khoi[-1]["loai"] == d["loai"] and abs(khoi[-1]["e"] - d["s"]) < 0.05:
            khoi[-1]["e"] = d["e"]
            khoi[-1]["cau"] += d["cau"]
        else:
            khoi.append({"loai": d["loai"], "s": d["s"], "e": d["e"], "cau": list(d["cau"])})
    L = [f"# ĐỀ DỰNG VIDEO DÀI NGANG 16:9 — {folder.name}",
         f"Mạch chính `_work/ghep.mp4`: {T / 60:.1f} phút · MC lên hình {mc_t / 60:.1f} phút · giọng đọc cần minh hoạ {(T - mc_t) / 60:.1f} phút "
         f"({len(vo)} đoạn). Khung 1920×1080. Ảnh phần MC: `_work/sheet.jpg` (XEM trước khi phân tích).",
         "Ghi bảng dựng vào `_work/dai/bang.txt` rồi: `python scripts/nho_may.py dai \"<folder>\" nhap _work/dai/bang.txt`.", ""]
    brief = folder / "brief.txt"
    if brief.exists():
        L += ["## Ý TƯỞNG / BRIEF CỦA NGƯỜI DÙNG (ưu tiên cao nhất)", brief.read_text(encoding="utf-8", errors="replace").strip(), ""]
    tl = tl_ds(folder)
    if tl:
        tulieu(folder)
        tlj = jload(dd / "tu-lieu.json", []) or []
        L += [TL_QUY_TAC.strip()]
        for x in tlj:
            L.append(f"- #{x['so']} `{x['ten']}` · " + (f"video {x.get('dur', 0):.0f}s" + (" (có tiếng — tool tắt)" if x.get("tieng") else "") if x["kind"] == "video" else "ảnh")
                     + f" {x.get('huong', '')}" + (" · TRÁM" if x.get("tram") else "") + (f" · ✍ GHI CHÚ (làm đúng): {x['note']}" if x.get("note") else "")
                     + (f" · mô tả: {x['mo_ta']}" if x.get("mo_ta") else ""))
        L.append("")
    cb = jload(dd / "canh-bao.json", [])
    if cb:
        L += ["## Cảnh báo khi ghép", *[f"- {x}" for x in cb[:20]], ""]
    g = kho_goc()
    kho_ds = " · ".join(f"{k} ({v}{', ' + str(len(_kho_ds(g, k))) + ' clip' if g else ''})" for k, v in CAM_XUC.items())
    gn = kho_nhac_goc()
    nhac_ds = " · ".join(f"{k} ({v[0]}{', ' + str(len(_nhac_ds(gn, k))) + ' bài' if gn else ''})" for k, v in NHAC_CX.items())
    L += [QUY_TAC.strip().replace("{CAM_XUC_DS}", kho_ds + ("" if g else " — CHƯA CÓ KHO (settings.json khoCanh): vẫn ghi cam_xuc để dùng sau"))
          .replace("{NHAC_CX_DS}", nhac_ds + ("" if gn else " — CHƯA CÓ KHO NHẠC: tool tìm Openverse")),
          "", "## D. LỜI ĐỌC THEO CÂU (mốc giây trên mạch chính)"]
    by = {c["i"]: c for c in cau}
    for k in khoi:
        tag = "🎥 MC LÊN HÌNH — để nguyên" if k["loai"] == "mc" else "🎙 GIỌNG ĐỌC — PHẢI PHỦ KÍN"
        L.append(f"\n### [{k['s']:.1f}–{k['e']:.1f}] ({_mmss(k['s'])}–{_mmss(k['e'])}, {k['e'] - k['s']:.0f}s) {tag}")
        for ci in k["cau"]:
            c = by.get(ci) or {}
            if c.get("s") is not None:
                L.append(f"[{c['s']:.1f}] {c['text']}")
    out = dd / "DE-BAI.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    log(f"Đề dựng → {out} ({len(cau)} câu, {len(khoi)} khối MC / voice). Xem thêm _work/sheet.jpg.")


# ================================================================ PIXABAY / OPENVERSE: tìm & chọn cảnh
TU_NGUOI = {"portrait", "face", "model", "selfie", "smile", "smiling", "beauty", "fashion", "pose", "posing", "girl", "boy", "woman", "man", "couple",
            "people", "person", "guy", "lady", "men", "women", "gentleman", "teenager", "student", "businessman", "businesswoman", "kiss", "bride",
            "groom", "child", "baby", "kid", "children", "family portrait"}
# thẻ Pixabay dễ ra cảnh LẠC BỐI CẢNH cho truyện Việt Nam (trừ khi từ khoá xin đúng thứ đó)
TU_LAC = {"snow", "snowy", "winter", "christmas", "xmas", "taxi", "new york", "manhattan", "nyc", "london", "paris", "times square", "halloween",
          "thanksgiving", "easter", "drone", "tesla", "japan", "japanese", "tokyo", "kyoto", "berlin", "germany", "german", "usa", "america", "american",
          "cross", "church", "christian", "jesus", "cathedral", "ukraine", "russia", "kremlin", "eiffel", "harley", "biker", "bikers", "cowboy", "mosque",
          "seoul", "korea", "korean", "venice", "italy", "italian", "portugal", "hungary", "hungarian", "parliament", "europe", "european", "india",
          "indian", "fantasy", "autobahn", "medieval", "castle", "spain", "france", "french", "british", "england", "mexico", "dubai", "arab"}
# cảnh dựng / hoạt hình / phông xanh / ảnh AI — không phải cảnh quay thật
TU_GIA = {"animation", "animated", "cartoon", "illustration", "3d", "3d render", "render", "rendering", "ai generated", "generated", "motion graphics",
          "green screen", "greenscreen", "chroma key", "chroma", "template", "intro", "logo", "virtual reality", "vr", "emoji", "icon", "infographic",
          "particles", "fractal", "hologram", "cgi", "digital art", "hovercraft", "futuristic", "sci-fi", "science fiction", "cyberpunk",
          "spaceship", "alien", "robot", "game", "anime"}
# 15/12 — các nhãn từng lọt vào video dài dù sai hẳn ngữ cảnh (từ khoá chung như "flashlight" ra thợ lặn, "keys" ra đàn piano,
# "bag" ra mèo con, "helmet" ra lính Star Wars, "money" ra tiền đô…): loại trừ khi từ khoá xin đúng thứ đó
TU_LAC2 = {
    # biển / dưới nước
    "underwater", "scuba", "diver", "diving", "snorkel", "snorkeling", "ocean", "sea", "seawater", "beach", "coral", "reef", "fish", "whale",
    "dolphin", "seal", "shark", "aquarium", "surf", "surfing", "tide pool", "jellyfish", "turtle", "sea lion",
    # thú vật / thú cưng
    "dog", "puppy", "cat", "kitten", "tabby", "pet", "animal", "wildlife", "bird", "sparrow", "woodpecker", "boar", "wild boar", "horse",
    "squirrel", "insect", "butterfly", "deer", "fox", "lion", "tiger", "monkey", "duck",
    # tiền ngoại / đồ chơi / thương hiệu, phim
    "dollar", "us dollar", "dollars", "euro", "stormtrooper", "star wars", "lego", "toy", "toys", "doll", "spider",
    # hoạt động / nơi chốn lạc truyện
    "skateboard", "longboard", "bmx", "cyclist", "cycling", "hiker", "hiking", "stunt", "superbike", "convertible", "cockpit", "tarmac",
    "bathtub", "penthouse", "barbershop", "piano", "recording studio", "playground", "sunflower", "sunflowers", "fireplace", "cabin",
    "cottage", "log cabin", "iceland", "switzerland", "morocco", "essaouira", "amsterdam", "greece", "milky way", "galaxy", "space",
    "hacker", "mask", "coronavirus", "quarantine", "barbecue", "sausage", "invitation", "valley", "lava lamp", "rainbow",
}


def _lac2(ts: set, ws: set, q: str) -> bool:
    """nhãn lạc ngữ cảnh (TU_LAC2) mà từ khoá không hề xin"""
    qw = set(re.findall(r"[a-z]+", q.lower()))
    tu = {w.rstrip("s") for t in TU_LAC2 for w in t.split()}
    if {w.rstrip("s") for w in qw} & tu:  # từ khoá chủ động xin cảnh biển / thú / … -> không lọc nhóm này
        return False
    for t in TU_LAC2:
        if (t in ts) or (" " not in t and t.rstrip("s") in ws):
            if not (set(t.split()) & qw) and not (t.rstrip("s") in {w.rstrip("s") for w in qw}):
                return True
    return False


TU_VUI = {"party", "celebration", "fun", "happy", "joy", "holiday", "vacation", "dance", "dancing", "wedding", "love", "valentine"}


def _the(tags: str):
    """thẻ Pixabay -> (tập thẻ, tập từ đã bỏ 's' số nhiều)"""
    ts = {t.strip().lower() for t in str(tags or "").split(",") if t.strip()}
    ws = {w.rstrip("s") for t in ts for w in re.findall(r"[a-z0-9]+", t)}
    return ts, ws


def _co(tu: set, ts: set, ws: set):
    return any((t in ts) or (" " not in t and t.rstrip("s") in ws) for t in tu)


API_CACHE = ROOT / "_cache" / "dai-api"

# ================================================================ KHO CẢNH RIÊNG của kênh (tự quay / mua) — ưu tiên trước Pixabay
CAM_XUC = {
    "co_don": "cô đơn, trống trải", "buon": "buồn, mất mát", "cang_thang": "căng thẳng, cãi vã", "so_hai": "sợ hãi, bất an",
    "nghi_ngo": "nghi ngờ, ghen tuông", "tien_bac": "tiền bạc, nợ nần", "gia_dinh": "gia đình, bữa cơm, ấm áp", "ran_nut": "rạn nứt, chia ly",
    "hoi_tuong": "hồi tưởng, nhớ lại", "hoi_han": "hối hận, day dứt", "thoi_gian": "thời gian trôi", "dem": "đêm khuya, tĩnh lặng",
    "benh_vien": "bệnh viện, ốm đau", "que": "làng quê, ruộng đồng", "pho": "phố thị, đông đúc", "binh_yen": "hy vọng, bình yên",
    "dieu_tra": "điều tra, pháp luật", "bi_an": "bí ẩn, chưa lời giải", "tam_linh": "tâm linh, nhang khói, đám tang", "cong_viec": "công việc, văn phòng",
}
KHO_DUNG = ROOT / "_cache" / "kho-da-dung.json"   # {đường dẫn clip: lần dùng gần nhất} — clip dùng trong 30 ngày bị đẩy xuống cuối
KHO_DUR = ROOT / "_cache" / "kho-dai.json"


def kho_goc():
    try:
        g = json.loads((ROOT / "settings.json").read_text(encoding="utf-8")).get("khoCanh") or ""
    except Exception:
        g = ""
    return Path(g) if g and Path(g).is_dir() else None


def kho_tao(goc: str):
    """tạo thư mục con theo cảm xúc trong kho + ghi settings.json "khoCanh" """
    g = Path(goc).expanduser().resolve()
    g.mkdir(parents=True, exist_ok=True)
    co = {x.name.split(" ")[0] for x in g.iterdir() if x.is_dir()}
    n = 0
    for k, ten in CAM_XUC.items():
        if k not in co:
            (g / f"{k} - {ten.split(',')[0]}").mkdir(exist_ok=True)
            n += 1
    (g / "khac - chưa phân loại").mkdir(exist_ok=True)
    st = jload(ROOT / "settings.json", {}) or {}
    st["khoCanh"] = str(g)
    jsave(ROOT / "settings.json", st)
    log(f"Kho cảnh: {g} ({n} thư mục mới). Bỏ clip tự quay vào đúng thư mục cảm xúc — tool lấy kho trước Pixabay.")
    for k, ten in CAM_XUC.items():
        log(f"  {k:12s} {ten}  ({len(_kho_ds(g, k))} clip)")


def _kho_ds(g: Path, ma: str):
    out = []
    for d in g.iterdir():
        if d.is_dir() and d.name.split(" ")[0] == ma:
            out += [p for p in sorted(d.rglob("*")) if p.suffix.lower() in VID and not p.name.startswith(".")]
    return out


def kho_ung_vien(it: dict):
    g = kho_goc()
    ma = it.get("cam_xuc") or it.get("kho")
    if not g or not ma or it["loai"] != "canh":
        return []
    dd = jload(KHO_DUR, {}) or {}
    dung = jload(KHO_DUNG, {}) or {}
    out = []
    for p in _kho_ds(g, ma):
        k = f"{p}|{int(p.stat().st_mtime)}"
        if k not in dd:
            pr = probe(p)
            dd[k] = [pr["dur"], bool(pr["wh"] and pr["wh"][0] >= pr["wh"][1])]
        dur, ngang = dd[k]
        if not ngang:
            continue
        gan = time.time() - float(dung.get(str(p), 0)) < 30 * 86400
        out.append({"id": "kho" + hashlib.md5(str(p).encode()).hexdigest()[:10], "kho": str(p), "dur": dur, "q": "kho:" + ma, "khop": 9,
                    "tags": f"kho · {p.parent.name} · {p.name}", "ext": p.suffix.lower(), "gan": gan, "thumb": "", "page": ""})
    try:
        jsave(KHO_DUR, dd)
    except Exception:
        pass
    random.Random(f"{it['id']}|{ma}").shuffle(out)
    return out


def _get_json(url, cache_key):
    API_CACHE.mkdir(parents=True, exist_ok=True)
    cp = API_CACHE / (hashlib.md5(cache_key.encode()).hexdigest()[:16] + ".json")
    if cp.exists() and time.time() - cp.stat().st_mtime < 7 * 86400:
        try:
            return json.loads(cp.read_text(encoding="utf-8"))
        except Exception:
            pass
    import stock
    for k in range(3):
        try:
            j = json.loads(stock.fetch(url))
            cp.write_text(json.dumps(j), encoding="utf-8")
            return j
        except Exception as e:  # noqa
            if "429" in str(e):
                time.sleep(2 + 3 * k)
                continue
            if k == 2:
                log(f"  [!] tìm lỗi: {str(e)[:120]}")
            time.sleep(1)
    return {}


def _qw(q):
    return [w for w in re.findall(r"[a-z]+", q.lower()) if len(w) > 2 and w not in ("the", "and", "with", "close", "view", "shot")]


def pv_search(q: str, buon: bool):
    """video Pixabay hợp từ khoá: [{id, dur, url, w, h, tags, thumb, page, khop}]"""
    import stock
    u = "https://pixabay.com/api/videos/?" + urllib.parse.urlencode({"key": stock.key(), "q": q, "per_page": 50, "safesearch": "true"})
    j = _get_json(u, "pv|" + q.lower())
    out, qw = [], _qw(q)
    qs = set(qw) | {q.lower()}
    for x in j.get("hits", []):
        ts, ws = _the(x.get("tags", ""))
        if _co(TU_GIA, ts, ws):
            continue
        if _co(TU_NGUOI, ts, ws) and not (qs & TU_NGUOI):
            continue
        if _co(TU_LAC, ts, ws) and not any(w in q.lower() for w in TU_LAC):
            continue
        if _lac2(ts, ws, q):
            continue
        if buon and _co(TU_VUI, ts, ws) and not (qs & TU_VUI):
            continue
        khop = sum(1 for w in qw if w.rstrip("s") in ws)
        if qw and khop < (len(qw) if len(qw) <= 2 else len(qw) - 1):
            continue
        vs = x.get("videos") or {}
        ung = [vs[s] for s in ("medium", "large", "small") if (vs.get(s) or {}).get("url") and 1280 <= (vs[s].get("width") or 0) <= 1920]
        v = max(ung, key=lambda z: z.get("width") or 0) if ung else None
        if not v or (v.get("height") or 1) > (v.get("width") or 0):  # cần video NGANG, đủ nét
            continue
        thumb = next(((vs.get(s) or {}).get("thumbnail") for s in ("small", "medium", "tiny", "large") if (vs.get(s) or {}).get("thumbnail")), "")
        out.append({"id": f"pv{x['id']}", "dur": float(x.get("duration") or 0), "url": v["url"], "w": v.get("width"), "h": v.get("height"),
                    "tags": x.get("tags", ""), "thumb": thumb, "page": x.get("pageURL", ""), "khop": khop, "ext": ".mp4"})
    return out


def pi_search(q: str):
    """ảnh Pixabay ngang"""
    import stock
    u = "https://pixabay.com/api/?" + urllib.parse.urlencode({"key": stock.key(), "q": q, "per_page": 50, "safesearch": "true", "image_type": "photo",
                                                             "orientation": "horizontal", "min_width": 1600})
    j = _get_json(u, "pi|" + q.lower())
    out, qw = [], _qw(q)
    qs = set(qw) | {q.lower()}
    for x in j.get("hits", []):
        ts, ws = _the(x.get("tags", ""))
        if _co(TU_GIA, ts, ws) or (_co(TU_NGUOI, ts, ws) and not (qs & TU_NGUOI)) or (_co(TU_LAC, ts, ws) and not any(w in q.lower() for w in TU_LAC)) or _lac2(ts, ws, q):
            continue
        khop = sum(1 for w in qw if w.rstrip("s") in ws)
        if qw and khop < (len(qw) if len(qw) <= 2 else len(qw) - 1):
            continue
        out.append({"id": f"pi{x['id']}", "url": x.get("largeImageURL"), "w": x.get("imageWidth"), "h": x.get("imageHeight"), "tags": x.get("tags", ""),
                    "thumb": x.get("webformatURL"), "page": x.get("pageURL"), "khop": khop, "ext": ".jpg"})
    return out


def ov_search(q: str):
    import stock
    try:
        hits = stock.ov_browse(q, 1, 20)["hits"]  # ẩn danh tối đa 20 (xin hơn -> 401)
    except Exception as e:  # noqa
        log(f"  [!] Openverse lỗi: {str(e)[:100]}")
        return []
    return [{"id": f"ov{h['id']}", "ov": h["id"], "url": h["url"], "w": h["w"], "h": h["h"], "tags": h.get("tags", ""), "thumb": h["thumb"],
             "credit": h.get("credit", ""), "page": h.get("page"), "khop": 1, "ext": ".jpg"} for h in hits if (h["w"] or 0) >= 1600 and (h["w"] or 0) > (h["h"] or 0)]  # phủ kín 1920 không mềm


def _rut_gon(q):
    """bớt chữ khi không ra kết quả: giữ DANH TỪ cuối ("dark stairs" -> "stairs"), không giữ tính từ đứng đầu"""
    w = q.split()
    return " ".join(w[-2:]) if len(w) > 2 else (w[-1] if len(w) == 2 else "")


def ung_vien(it: dict, buon: bool):
    """danh sách ứng viên: kho cảnh riêng (theo cam_xuc) -> tu_khoa -> tk2 -> rút gọn"""
    qs = [it.get("tu_khoa") or ""] + list(it.get("tk2") or [])
    qs += [_rut_gon(q) for q in qs if _rut_gon(q)]
    seen, out = set(), kho_ung_vien(it)
    for q in qs:
        q = str(q).strip()
        if not q or q.lower() in seen:
            continue
        seen.add(q.lower())
        if it["loai"] == "canh":
            hs = pv_search(q, buon)
        elif it.get("nguon") == "ov":
            hs = ov_search(q) or pi_search(q)
        else:
            hs = pi_search(q) or ov_search(q)
        have = {c["id"] for c in out}
        hs = [h for h in hs if h["id"] not in have]  # cùng clip ra ở nhiều từ khoá -> chỉ giữ 1
        for h in hs:
            h["q"] = q
        out += hs
        if len(out) >= 12:
            break
    return out


def chon(it: dict, cands: list, dung: set, bo: set):
    """chọn ứng viên: chưa dùng trong video, đủ dài, khớp từ khoá; ngẫu nhiên nhẹ trong top 3 để đỡ giống các video trước"""
    need = it["dur"] * it.get("toc", 1) + 0.6
    ok = [c for c in cands if c["id"] not in dung and c["id"] not in bo and (it["loai"] != "canh" or c["dur"] >= need)]
    if not ok and it["loai"] == "canh":  # không đủ dài -> chấp nhận chậm thêm (tối thiểu 0,6)
        ok = [c for c in cands if c["id"] not in dung and c["id"] not in bo and c["dur"] >= it["dur"] * 0.6 + 0.4]
    if not ok:
        return None
    qs = [it.get("tu_khoa")] + list(it.get("tk2") or [])
    ok.sort(key=lambda c: (0 if c.get("kho") and not c.get("gan") else 2 if c.get("kho") else 1, qs.index(c["q"]) if c["q"] in qs else 9, -c["khop"]))
    if ok[0].get("kho") and not ok[0].get("gan"):  # kho riêng: lấy đúng thứ tự đã xáo (mỗi video khác nhau)
        return ok[0]
    top = ok[:3]
    return random.Random(f"{it['id']}|{it.get('tu_khoa')}").choice(top)


_OV_KHOA = __import__("threading").Lock()


def tai(folder: Path, c: dict) -> Path:
    import stock
    d = folder / "assets" / "stock"
    d.mkdir(parents=True, exist_ok=True)
    dst = d / f"{c['id']}{c['ext']}"
    if dst.exists() and dst.stat().st_size > 8000:
        return dst
    if c.get("kho"):  # kho riêng: liên kết cứng (không tốn chỗ) hoặc chép vào dự án
        try:
            os.link(c["kho"], dst)
        except Exception:
            import shutil
            shutil.copyfile(c["kho"], dst)
        return dst
    if c["id"].startswith("ov"):  # Wikimedia / Flickr chặn tải dồn dập (429) -> tải Openverse lần lượt, nghỉ rồi thử lại (15/12)
        with _OV_KHOA:
            for k in range(5):
                try:
                    p = stock.ov_download(folder, c["ov"], c["id"])
                    time.sleep(0.4)
                    return p
                except Exception as e:  # noqa
                    if "429" not in str(e) or k == 4:
                        raise
                    time.sleep(6 * (k + 1))
    tmp = dst.with_suffix(dst.suffix + ".tmp")
    for k in range(3):
        try:
            tmp.write_bytes(stock.fetch(c["url"]))
            if tmp.stat().st_size > 8000:
                tmp.replace(dst)
                return dst
        except Exception as e:  # noqa
            if k == 2:
                raise
            time.sleep(1 + k)
    raise RuntimeError("tải hỏng")


# ================================================================ NHẬP BẢNG DỰNG -> plan.json

# ================================================================ TƯ LIỆU RIÊNG của người dùng (ảnh / video tải về cho TỪNG dự án)
# Nguồn: <dự án>/assets/cua-ban/ (thẻ "🖼 Tư liệu minh họa của bạn" trên trang dự án, ghi chú từng file trong _ghi-chu.json)
#        + thư mục ngoài riêng của dự án (đặt bằng `video_dai.py tulieu "<dự án>" "<thư mục>"`, lưu _work/dai/tu-lieu-goc.json).
# Dùng thẳng file gốc (không chép), không che mặt, giữ màu thật. ẢNH TRÁM (lấp chỗ trống): thư mục con "tram" / tên file bắt đầu
# "tram" / ghi chú có chữ "trám" -> nhap tự dùng để lấp khe trong đoạn giọng đọc trước khi phải đặt thẻ chữ.
IMG_TL = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".heic", ".heif", ".avif", ".tif", ".tiff")


def _bo_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", _nfc(str(s)).replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


def tl_nguon(folder: Path) -> list:
    ds = [folder / "assets" / "cua-ban"]
    g = (jload(folder / "_work" / "dai" / "tu-lieu-goc.json", {}) or {}).get("goc")
    if g:
        ds.append(Path(g).expanduser())
    out = []
    for d in ds:
        if d.is_dir() and d.resolve() not in [x.resolve() for x in out]:
            out.append(d)
    return out


def tl_ds(folder: Path) -> list:
    """-> [{so, ten, path, kind (anh|video), note, tram}] — ten = đường dẫn trong thư mục tư liệu (dùng trong bảng dựng: "file")"""
    out, seen = [], set()
    for d in tl_nguon(folder):
        try:
            nt = {_nfc(k): v for k, v in json.loads((d / "_ghi-chu.json").read_text(encoding="utf-8")).items()}
        except Exception:
            nt = {}
        for p in sorted(d.rglob("*"), key=lambda x: _nfc(x.relative_to(d).as_posix()).lower()):
            if not p.is_file():
                continue
            parts = p.relative_to(d).parts
            if any(x.startswith((".", "_")) for x in parts):
                continue
            ext = p.suffix.lower()
            if ext not in IMG_TL + VID:
                continue
            rel = _nfc(p.relative_to(d).as_posix())
            note = str(nt.get(rel) or nt.get(_nfc(p.name)) or "").strip()
            thu = [_bo_dau(x) for x in parts[:-1]]
            st = _bo_dau(p.stem)
            tram = (any(x in ("tram", "anh tram", "anh-tram", "anh_tram") for x in thu) or st == "tram" or re.match(r"tram[\s_\-0-9]", st) is not None
                    or "trám" in _nfc(note).lower())
            ten = rel if rel not in seen else f"{len(out) + 1}-{rel}"
            seen.add(ten)
            out.append({"so": len(out) + 1, "ten": ten, "path": str(p), "kind": "video" if ext in VID else "anh", "note": note, "tram": tram})
    return out


def _mo_anh(p: Path):
    """mở ảnh (cả HEIC: pillow_heif nếu có, không thì sips của macOS) -> PIL RGB đã xoay theo EXIF"""
    from PIL import Image, ImageOps
    try:
        im = Image.open(p)
    except Exception:
        if p.suffix.lower() not in (".heic", ".heif", ".avif"):
            raise
        try:
            import pillow_heif
            pillow_heif.register_heif_opener()
            im = Image.open(p)
        except Exception:
            tmp = ROOT / "_cache" / "heic" / (hashlib.md5(str(p).encode()).hexdigest()[:12] + ".jpg")
            tmp.parent.mkdir(parents=True, exist_ok=True)
            if not tmp.exists():
                run(["sips", "-s", "format", "jpeg", p, "--out", tmp])
            im = Image.open(tmp)
    im = ImageOps.exif_transpose(im)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (0, 0, 0))
        bg.paste(im, mask=im.split()[-1])
        return bg
    return im.convert("RGB")


def _tl_meta(x: dict) -> dict:
    p = Path(x["path"])
    try:
        if x["kind"] == "video":
            pr = probe(p)
            w, h = pr["wh"] or (0, 0)
            x.update(w=w, h=h, dur=round(pr["dur"], 2), tieng=pr["audio"])
        else:
            from PIL import Image
            try:
                with Image.open(p) as im0:
                    w, h = im0.size
                    o = (im0.getexif() or {}).get(274)
                    if o in (5, 6, 7, 8):
                        w, h = h, w
            except Exception:
                im = _mo_anh(p)
                w, h = im.size
            x.update(w=w, h=h)
        r = (x.get("w") or 1) / max(1, x.get("h") or 1)
        x["huong"] = "ngang" if r > 1.15 else ("doc" if r < 0.87 else "vuong")
    except Exception as e:  # noqa
        x["loi"] = str(e)[:120]
    return x


def tl_tim(tl: list, f) -> dict:
    """"file" trong bảng dựng -> mục tư liệu: tên (đường dẫn) · "#3" / 3 (số thứ tự) · tên file không đuôi"""
    s = _nfc(str(f or "")).strip()
    m = re.fullmatch(r"#?\s*(\d+)", s)
    if m:
        return next((x for x in tl if x["so"] == int(m.group(1))), None)
    k = s.lower()
    for key in (lambda x: x["ten"].lower(), lambda x: Path(x["ten"]).name.lower(), lambda x: Path(x["ten"]).stem.lower()):
        r = [x for x in tl if key(x) == k]
        if r:
            return r[0]
    gon = lambda v: re.sub(r"[^a-z0-9]", "", _bo_dau(v))  # noqa: E731  "xe may dem" = "xe-may-dem.mp4" = "Xe_Máy_Đêm"
    r = [x for x in tl if gon(Path(x["ten"]).stem) == gon(Path(s).stem) or gon(x["ten"]) == gon(s)]
    return r[0] if r else None


def tulieu(folder: Path, goc: str = None):
    """bảng xem tư liệu cho Claude -> _work/dai/tu-lieu/xem-NN.jpg + _work/dai/tu-lieu.json (giữ "mo_ta" Claude đã ghi)"""
    from PIL import Image, ImageDraw
    folder = Path(folder).resolve()
    dd = folder / "_work" / "dai"
    dd.mkdir(parents=True, exist_ok=True)
    if goc:
        if goc in ("bo", "xoa", "-"):
            jsave(dd / "tu-lieu-goc.json", {})
            log("Đã bỏ thư mục tư liệu ngoài — chỉ dùng assets/cua-ban/.")
        else:
            g = Path(goc).expanduser().resolve()
            if not g.is_dir():
                sys.exit(f"Không thấy thư mục tư liệu: {g}")
            jsave(dd / "tu-lieu-goc.json", {"goc": str(g)})
            log(f"Thư mục tư liệu của dự án: {g}")
    tl = tl_ds(folder)
    cu = {x.get("ten"): x for x in (jload(dd / "tu-lieu.json", []) or [])}
    od = dd / "tu-lieu"
    od.mkdir(exist_ok=True)
    for f in od.glob("xem-*.jpg"):
        try:
            f.unlink()
        except OSError:
            pass
    if not tl:
        jsave(dd / "tu-lieu.json", [])
        log("Dự án chưa có tư liệu riêng (assets/cua-ban/ trống, chưa đặt thư mục ngoài).")
        return []
    with cf.ThreadPoolExecutor(4) as ex:
        tl = list(ex.map(_tl_meta, tl))
    for x in tl:
        if (cu.get(x["ten"]) or {}).get("mo_ta"):
            x["mo_ta"] = cu[x["ten"]]["mo_ta"]
    CW, CH, LB, COLS, PER = 400, 225, 58, 5, 20
    f1, f2 = _font(22), _font(17)

    def o(x):
        try:
            if x["kind"] == "video":
                d_ = x.get("dur") or 1
                big = _khung(folder, Path(x["path"]), d_ * 0.5, CW, CH)
                nho = [_khung(folder, Path(x["path"]), d_ * k, CW // 3, CH // 3) for k in (0.12, 0.5, 0.88)]
                if big:
                    for k, im in enumerate(nho):
                        if im:
                            big.paste(im, (k * (CW // 3), CH - CH // 3))
                return big
            im = _mo_anh(Path(x["path"]))
            im.thumbnail((CW, CH))
            c = Image.new("RGB", (CW, CH), "#000")
            c.paste(im, ((CW - im.width) // 2, (CH - im.height) // 2))
            return c
        except Exception:
            return None
    with cf.ThreadPoolExecutor(4) as ex:
        tiles = list(ex.map(o, tl))
    out = []
    for pg in range(0, len(tl), PER):
        part = list(zip(tl, tiles))[pg:pg + PER]
        nr = (len(part) + COLS - 1) // COLS
        sh = Image.new("RGB", (COLS * (CW + 8) + 8, nr * (CH + LB + 8) + 8), "#0b0e15")
        d = ImageDraw.Draw(sh)
        for k, (x, im) in enumerate(part):
            X, Y = 8 + (k % COLS) * (CW + 8), 8 + (k // COLS) * (CH + LB + 8)
            if im:
                sh.paste(im, (X, Y))
            d.rectangle([X, Y, X + 64, Y + 30], fill="#000")
            d.text((X + 6, Y + 2), f"#{x['so']}", fill="#FFD84D", font=f1)
            loai = (f"VIDEO {x.get('dur', 0):.0f}s" + (" có tiếng" if x.get("tieng") else "")) if x["kind"] == "video" else "ẢNH"
            d.text((X + 4, Y + CH + 4), f"{loai} · {x.get('huong', '?')} {x.get('w', 0)}×{x.get('h', 0)}" + (" · TRÁM" if x["tram"] else ""),
                   fill="#7fd1ff" if x["tram"] else "#eee", font=f2)
            d.text((X + 4, Y + CH + 28), (x["ten"] + (f"  ✍ {x['note']}" if x["note"] else ""))[:44], fill="#aaa", font=f2)
        p = od / f"xem-{pg // PER + 1:02d}.jpg"
        sh.save(p, quality=82)
        out.append(p.relative_to(folder).as_posix())
    jsave(dd / "tu-lieu.json", [{k: v for k, v in x.items()} for x in tl])
    n_tr = sum(1 for x in tl if x["tram"])
    log(f"Tư liệu riêng: {len(tl)} file ({len(tl) - n_tr} tư liệu theo nội dung, {n_tr} ảnh trám) từ "
        + ", ".join(str(d) for d in tl_nguon(folder)) + f". XEM HẾT: {', '.join(out)}")
    for x in tl:
        log(f"  #{x['so']} {x['ten']} · {'video ' + str(round(x.get('dur', 0))) + 's' if x['kind'] == 'video' else 'ảnh'} {x.get('huong', '')}"
            + (" · TRÁM" if x["tram"] else "") + (f" · GHI CHÚ (yêu cầu): {x['note']}" if x["note"] else "")
            + (f" · mô tả: {x['mo_ta']}" if x.get("mo_ta") else "") + (f" · ⚠ {x['loi']}" if x.get("loi") else ""))
    return out


def _tl_anh(job):
    src, dst = job
    try:
        if Path(dst).exists():
            return dst, None
        from PIL import Image, ImageFilter, ImageEnhance
        im = _mo_anh(Path(src))
        r = im.width / im.height
        if 1.55 <= r <= 1.95:  # gần 16:9 -> phủ kín khung
            k = max(W / im.width, H / im.height)
            im = im.resize((max(W, round(im.width * k)), max(H, round(im.height * k))), Image.LANCZOS)
            l_, t_ = (im.width - W) // 2, (im.height - H) // 2
            out = im.crop((l_, t_, l_ + W, t_ + H))
        else:  # ảnh dọc / vuông / quá ngang -> nguyên ảnh giữa khung, hai bên là chính ảnh đó làm mờ + tối (không viền đen)
            k = max(W / im.width, H / im.height)
            bg = im.resize((max(W, round(im.width * k)), max(H, round(im.height * k))))
            l_, t_ = (bg.width - W) // 2, (bg.height - H) // 2
            bg = bg.crop((l_, t_, l_ + W, t_ + H)).resize((W // 8, H // 8)).filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR)
            bg = ImageEnhance.Brightness(bg).enhance(0.55)
            k2 = min(W * 0.94 / im.width, H * 0.94 / im.height)
            fg = im.resize((round(im.width * k2), round(im.height * k2)), Image.LANCZOS)
            bg.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2))
            out = bg
        out.save(dst, quality=92)
        return dst, None
    except Exception as e:  # noqa
        return dst, str(e)[:160]


def _tl_video(job):
    import hw
    src, dst, tu, dur, toc, wh = job
    if Path(dst).exists() and Path(dst).stat().st_size > 5000:
        return dst, None
    w, h = wh or (16, 9)
    r = w / max(1, h)
    n = max(1, round(dur * FPS))
    co = f"setpts=PTS/{toc:.4f},fps={FPS},tpad=stop_mode=clone:stop_duration=600"
    if 1.55 <= r <= 1.95:
        vf = f"{co},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},format=yuv420p"
    else:
        vf = (f"{co},split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},scale=240:136,gblur=sigma=6,"
              f"scale={W}:{H},eq=brightness=-0.16[bg];[b]scale={int(W * 0.94)}:{int(H * 0.94)}:force_original_aspect_ratio=decrease[fg];"
              f"[bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p")
    pre = ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{tu:.3f}", "-i", src, "-an", "-vf", vf, "-frames:v", str(n)]
    r_ = hw.run_enc(pre, ["-r", str(FPS), "-movflags", "+faststart"], dst)
    return dst, ((r_.stderr or "")[-200:] if r_.returncode else None)


def xu_ly_tl(folder: Path, jobs: dict) -> dict:
    """{gid: (mục tư liệu, từ giây, dài, tốc độ)} -> {gid: đường dẫn tương đối}. Ảnh -> JPG 1920×1080; video -> đúng đoạn dùng, tắt tiếng,
    khung lệch 16:9 thì nền là chính video làm mờ. Giữ màu thật (không lọc màu, không tranh hoá)."""
    od = folder / "assets" / "dai" / "tl"
    od.mkdir(parents=True, exist_ok=True)
    a_jobs, v_jobs = {}, {}
    for g, (x, tu, dur, toc) in jobs.items():
        p = Path(x["path"])
        try:
            mt = p.stat().st_mtime
        except OSError:
            log(f"⚠ {g}: không thấy file tư liệu {p}")
            continue
        if x["kind"] == "anh":
            key = hashlib.md5(f"{p}|{mt}".encode()).hexdigest()[:10]
            a_jobs[g] = (str(p), str(od / f"anh-{key}.jpg"))
        else:
            key = hashlib.md5(f"{p}|{mt}|{tu:.2f}|{dur:.2f}|{toc}".encode()).hexdigest()[:10]
            v_jobs[g] = (str(p), str(od / f"{g}-{key}.mp4"), tu, dur, toc, (x.get("w"), x.get("h")) if x.get("w") else None)
    out = {}
    with cf.ThreadPoolExecutor(3) as ex:
        for (g, _), (d, e) in list(zip(a_jobs.items(), ex.map(_tl_anh, list(a_jobs.values())))) + \
                list(zip(v_jobs.items(), ex.map(_tl_video, list(v_jobs.values())))):
            if e:
                log(f"⚠ {g}: xử lý tư liệu lỗi {e}")
            else:
                out[g] = Path(d).relative_to(folder).as_posix()
    return out



# ================================================================ NHẠC NỀN THEO CHƯƠNG + TIẾNG CHUYỂN CHƯƠNG (16/12)
# Người dùng chốt: nhạc VỪA PHẢI (không gây khó chịu), sound effect CHỈ ở chỗ chuyển chương.
# Nguồn nhạc: (1) KHO NHẠC RIÊNG = bài tải từ YouTube Studio → Audio Library (an toàn Content ID), chia thư mục theo cảm xúc;
# bài CC BY: kèm file .txt CÙNG TÊN chứa dòng ghi nguồn copy từ Studio (hoặc _nguon.json {tên file: dòng ghi nguồn}).
# (2) dự phòng: Openverse CC0 / CC BY (tự ghi nguồn). Dòng bảng dựng: t|0|chuong|{"ten":…,"cam_xuc":…}
NHAC_CX = {
    "nhe_nhang": ("nhẹ nhàng, kể chuyện", "calm ambient piano"), "buon": ("buồn, mất mát", "sad piano"),
    "cang_thang": ("căng thẳng, dồn dập", "suspense tension"), "bi_an": ("bí ẩn, điều tra", "mystery ambient"),
    "u_toi": ("u tối, rùng rợn", "dark ambient drone"), "hoi_tuong": ("hồi tưởng, hoài niệm", "nostalgic piano"),
    "am_ap": ("ấm áp, gia đình", "warm acoustic guitar"), "hy_vong": ("hy vọng, nhẹ lòng", "hopeful inspiring piano"),
    "trang_trong": ("trang trọng, lịch sử", "cinematic soft orchestral"), "tuoi_sang": ("tươi sáng, vui nhẹ", "light acoustic happy"),
}
NHAC_DUNG = ROOT / "_cache" / "nhac-da-dung.json"   # {đường dẫn bài: lần dùng gần nhất} — bài dùng trong 30 ngày xếp sau
SFX_CHUONG = "whoosh-nhe"
XF_NHAC = 3.0  # giây mờ chồng khi đổi bài giữa 2 chương


def kho_nhac_goc():
    try:
        g = json.loads((ROOT / "settings.json").read_text(encoding="utf-8")).get("khoNhac") or ""
    except Exception:
        g = ""
    g = Path(g) if g else ROOT / "kho-nhac"
    return g if g.is_dir() else None


def kho_nhac_tao(goc: str = None):
    g = Path(goc).expanduser().resolve() if goc else ROOT / "kho-nhac"
    g.mkdir(parents=True, exist_ok=True)
    co = {x.name.split(" ")[0] for x in g.iterdir() if x.is_dir()}
    for k, (ten, _) in NHAC_CX.items():
        if k not in co:
            (g / f"{k} - {ten.split(',')[0]}").mkdir(exist_ok=True)
    doc = g / "DOC-TRUOC.txt"
    if not doc.exists():
        doc.write_text(
            "KHO NHẠC NỀN CHO VIDEO DÀI\n\n"
            "1. Tải nhạc từ YouTube Studio → Thư viện âm thanh (Audio Library) — chọn bộ lọc \"Không yêu cầu ghi công\" cho gọn.\n"
            "   KHÔNG lấy nhạc từ kênh đăng lại trên YouTube hay trang khác.\n"
            "2. Bỏ mỗi bài vào đúng thư mục cảm xúc (buồn, căng thẳng, bí ẩn…). Nên có 3–6 bài / thư mục, mỗi bài ≥ 2 phút, KHÔNG có lời hát.\n"
            "3. Bài có giấy phép Creative Commons (CC BY): tạo file .txt CÙNG TÊN với bài (vd \"Bai A.mp3\" + \"Bai A.txt\"),\n"
            "   dán dòng ghi công copy từ Studio vào — tool tự đưa vào mô tả YouTube.\n"
            "Tool tự chỉnh âm lượng đều nhau, giảm dải tần trùng giọng nói, nhạc nhỏ lại khi có lời; bài dùng trong 30 ngày được xếp sau.\n",
            encoding="utf-8")
    if goc:
        st = jload(ROOT / "settings.json", {}) or {}
        st["khoNhac"] = str(g)
        jsave(ROOT / "settings.json", st)
    log(f"Kho nhạc: {g}")
    for k, (ten, _) in NHAC_CX.items():
        log(f"  {k:12s} {ten}  ({len(_nhac_ds(g, k))} bài)")


def _nhac_ds(g: Path, ma: str):
    out = []
    for d in g.iterdir():
        if d.is_dir() and d.name.split(" ")[0] == ma:
            out += [p for p in sorted(d.rglob("*")) if p.suffix.lower() in AUD and not p.name.startswith((".", "_"))]
    return out


def _nhac_ghi_cong(p: Path):
    """dòng ghi công (bài CC BY) của 1 bài trong kho: <tên>.txt cùng tên, hoặc _nguon.json trong thư mục"""
    t = p.with_suffix(".txt")
    if t.exists():
        s = t.read_text(encoding="utf-8", errors="replace").strip()
        if s:
            return s
    try:
        j = json.loads((p.parent / "_nguon.json").read_text(encoding="utf-8"))
        return (j.get(p.name) or j.get(_nfc(p.name)) or "").strip() or None
    except Exception:
        return None


def _nhac_ov(folder: Path, ma: str, can: float):
    """dự phòng: tìm 1 bài Openverse (CC0 trước, rồi CC BY) cho cảm xúc, nhớ lựa chọn trong _work/dai/nhac-ov.json"""
    import nhac as nh
    import urllib.request
    dd = folder / "_work" / "dai"
    nho = jload(dd / "nhac-ov.json", {}) or {}
    if nho.get(ma) and (folder / nho[ma]["file"]).exists():
        return folder / nho[ma]["file"], nho[ma].get("credit"), nho[ma].get("ten")
    res = nh.search(NHAC_CX.get(ma, NHAC_CX["nhe_nhang"])[1] + " instrumental")
    bad = ("vocal", "lyrics", "rap", "song", "singing", "voice", "christmas", "remix", "edm", "dubstep")
    res = [r for r in res if r["sec"] >= 60 and not any(b in (r["title"] + " " + " ".join(r["tags"])).lower() for b in bad)]
    if not res:
        return None
    res.sort(key=lambda r: (r["credit"] is not None, -min(r["sec"], can)))
    od = folder / "assets" / "dai" / "nhac" / "ov"
    od.mkdir(parents=True, exist_ok=True)
    for r in res[:3]:
        ext = (Path(r["url"].split("?")[0]).suffix.lower() or ".mp3")[:5]
        dst = od / f"{ma}-{hashlib.md5(r['url'].encode()).hexdigest()[:8]}{ext if ext in AUD else '.mp3'}"
        try:
            if not dst.exists():
                with urllib.request.urlopen(urllib.request.Request(r["url"], headers=nh.UA), timeout=120) as f_, open(dst, "wb") as o:
                    o.write(f_.read())
            if probe(dst)["dur"] < 30:
                continue
            cr = r["credit"] or f"Nhạc: \"{r['title']}\" — {r['creator'] or 'không rõ'} ({r['license']})"
            nho[ma] = {"file": dst.relative_to(folder).as_posix(), "credit": cr, "ten": r["title"]}
            jsave(dd / "nhac-ov.json", nho)
            return dst, cr, r["title"]
        except Exception as e:  # noqa
            log(f"  ⚠ tải nhạc Openverse lỗi: {str(e)[:80]}")
    return None


def _nhac_doan(job):
    """1 đoạn nhạc: nối bài (mờ chồng 2s) cho đủ dài, chuẩn âm lượng −16 LUFS, cắt dải 3 kHz (chỗ giọng nói), vuốt vào / ra"""
    src, dst, L, fi, fo, dur, *g_ = job
    gain = float(g_[0]) if g_ else 1.0  # lớp không khí (mưa, gió…): nhỏ hơn nhạc
    if Path(dst).exists() and Path(dst).stat().st_size > 1000:
        return dst, None
    n = max(1, math.ceil((L + 1) / max(5.0, dur - 2.0)))
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for _ in range(n):
        cmd += ["-i", src]
    fc, cur = [], "[0:a]"
    for k in range(1, n):
        fc.append(f"{cur}[{k}:a]acrossfade=d=2[c{k}]")
        cur = f"[c{k}]"
    fc.append(f"{cur}atrim=0:{L:.3f},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,"
              f"loudnorm=I=-16:TP=-2:LRA=11,aresample=48000,volume={gain:.3f},highpass=f=45,equalizer=f=3000:t=q:w=1.0:g=-5,"
              f"afade=t=in:d={fi:.2f},afade=t=out:st={max(0.0, L - fo):.3f}:d={fo:.2f}[o]")
    r = run(cmd + ["-filter_complex", ";".join(fc), "-map", "[o]", "-ar", "48000", "-ac", "2", dst])
    return dst, ((r.stderr or "")[-200:] if r.returncode else None)


def nhac_nen(folder: Path, chuong: list, T: float, pc: dict):
    """-> (đường dẫn tương đối file nhạc nền dài đúng T, [ghi nguồn]) hoặc (None, []).
    Mỗi chương 1 cảm xúc; chương liền nhau cùng cảm xúc = cùng 1 bài chạy liền; đổi cảm xúc thì mờ chồng 3s."""
    dd = folder / "_work" / "dai"
    if str(pc.get("nhac") or "").lower() in ("khong", "không", "tat", "tắt", "false", "0") or pc.get("nhac") is False:
        return None, []
    ds = sorted(chuong, key=lambda c: c["t"]) or [{"t": 0.0, "cam_xuc": pc.get("nhac_cam_xuc") or "nhe_nhang"}]
    ds[0] = dict(ds[0], t=0.0)
    doan = []
    for k, c in enumerate(ds):
        ma = str(c.get("cam_xuc") or (doan[-1]["ma"] if doan else "nhe_nhang"))
        tat = str(c.get("nhac") or "").lower() in ("tat", "tắt", "khong", "không") or c.get("nhac") is False
        e = ds[k + 1]["t"] if k + 1 < len(ds) else T
        if e - c["t"] < 1:
            continue
        key = ("tat",) if tat else (ma, str(c.get("nhac") or ""))
        if doan and doan[-1]["key"] == key:
            doan[-1]["e"] = e
        else:
            doan.append({"s": c["t"], "e": e, "ma": ma, "key": key, "tat": tat, "file": c.get("nhac") if not tat else None})
    g = kho_nhac_goc()
    dung_cu = jload(NHAC_DUNG, {}) or {}
    trong_video, credits, thieu = set(), [], []
    jobs = []
    od = folder / "assets" / "dai" / "nhac"
    od.mkdir(parents=True, exist_ok=True)
    rnd = random.Random(folder.name)
    for k, d in enumerate(doan):
        if d["tat"]:
            continue
        L = d["e"] - d["s"]
        pick, cr, ten, nguon = None, None, None, "kho"
        cands = _nhac_ds(g, d["ma"]) if g else []
        if d["file"]:
            ten_ = _bo_dau(Path(str(d["file"])).stem)
            cands_all = [p for x in (NHAC_CX if g else []) for p in _nhac_ds(g, x)]
            pick = next((p for p in cands_all if _bo_dau(p.stem) == ten_), None)
        if not pick and cands:
            meta = jload(ROOT / "_cache" / "nhac-dai.json", {}) or {}

            def dai(p):
                k_ = f"{p}|{p.stat().st_mtime}"
                if k_ not in meta:
                    meta[k_] = probe(p)["dur"]
                return meta[k_]
            rnd.shuffle(cands)
            cands.sort(key=lambda p: (str(p) in trong_video, time.time() - float(dung_cu.get(str(p), 0)) < 30 * 86400,
                                      float(dung_cu.get(str(p), 0)), dai(p) < min(L, 150)))
            jsave(ROOT / "_cache" / "nhac-dai.json", meta)
            pick = cands[0]
        if pick:
            cr, ten = _nhac_ghi_cong(pick), pick.stem
        else:
            try:
                r_ = _nhac_ov(folder, d["ma"], L)
            except Exception as e:  # noqa
                r_ = None
                log(f"  ⚠ không tìm được nhạc Openverse ({str(e)[:60]})")
            if r_:
                pick, cr, ten = r_
                nguon = "ov"
            else:
                thieu.append(d["ma"])
                continue
        trong_video.add(str(pick))
        d.update(pick=str(pick), ten=ten, credit=cr, nguon=nguon)
        fi = 3.0 if k == 0 else XF_NHAC
        fo = XF_NHAC if k + 1 < len(doan) else 4.0
        a = max(0.0, d["s"] - (XF_NHAC / 2 if k else 0))
        b = min(T, d["e"] + (XF_NHAC / 2 if k + 1 < len(doan) else 0))
        d["a"], d["L"] = a, b - a
        dur = probe(pick)["dur"]
        key = hashlib.md5(f"{pick}|{Path(pick).stat().st_mtime}|{d['L']:.2f}|{fi}|{fo}".encode()).hexdigest()[:10]
        d["wav"] = str(dd / "nhac" / f"doan-{k:02d}-{key}.wav")
        jobs.append((str(pick), d["wav"], d["L"], fi, fo, dur))
    if thieu:
        log(f"⚠ Không có nhạc cho cảm xúc: {', '.join(sorted(set(thieu)))} — bỏ bài vào kho nhạc ({g or ROOT / 'kho-nhac'}) rồi nhập lại; "
            "chỗ đó để im (không nhạc).")
    # LỚP KHÔNG KHÍ theo chương (chuong "khong_khi": mua | mua-mai-nha | gio | dem-con-trung …) — rất nhỏ, nằm dưới nhạc, vuốt 3s
    KK = ROOT / "public" / "sfx" / "khong-khi"
    kk = []
    for k, c in enumerate(ds):
        ten = str(c.get("khong_khi") or "").strip()
        e = ds[k + 1]["t"] if k + 1 < len(ds) else T
        if not ten or e - c["t"] < 2:
            continue
        p_ = KK / f"{ten}.m4a"
        if not p_.exists():
            log(f"⚠ Không có lớp không khí '{ten}' (có: {', '.join(x.stem for x in sorted(KK.glob('*.m4a')))})")
            continue
        v_ = max(0.15, min(1.0, float(c.get("khong_khi_vol") or 0.5)))
        if kk and kk[-1]["ten"] == ten and abs(kk[-1]["e"] - c["t"]) < 0.05:
            kk[-1]["e"] = e
        else:
            kk.append({"ten": ten, "s": c["t"], "e": e, "p": p_, "v": v_, "kk": True})
    for j_, d in enumerate(kk):
        a, b = max(0.0, d["s"] - 1.5), min(T, d["e"] + 1.5)
        d.update(a=a, L=b - a)
        dur_ = probe(d["p"])["dur"]
        key_ = hashlib.md5(f"{d['p']}|{d['L']:.2f}|{d['v']}".encode()).hexdigest()[:10]
        d["wav"] = str(dd / "nhac" / f"kk-{j_:02d}-{key_}.wav")
        jobs.append((str(d["p"]), d["wav"], d["L"], 3.0, 3.0, dur_, d["v"]))
    dung = [d for d in doan if d.get("wav")] + kk
    if not dung:
        return None, []
    (dd / "nhac").mkdir(parents=True, exist_ok=True)
    tien(folder, 0.87, f"Nhạc nền: {len(dung)} đoạn")
    with cf.ThreadPoolExecutor(3) as ex:
        for (d_, e_) in ex.map(_nhac_doan, jobs):
            if e_:
                log(f"  ⚠ nhạc lỗi: {e_}")
    dung = [d for d in dung if Path(d["wav"]).exists()]
    if not dung:
        return None, []
    key = hashlib.md5("|".join(f"{d['wav']}@{d['a']:.2f}" for d in dung).encode() + f"{T:.2f}".encode()).hexdigest()[:10]
    out = od / f"nen-{key}.m4a"
    if not out.exists():
        cmd = ["ffmpeg", "-y", "-loglevel", "error"]
        fc = []
        N = int(round(T * 48000))
        for k, d in enumerate(dung):
            cmd += ["-i", d["wav"]]
            ms = int(round(d["a"] * 1000))
            fc.append(f"[{k}:a]adelay={ms}|{ms},apad=whole_len={N},atrim=0:{T:.3f}[m{k}]")
        n = len(dung)
        fc.append("".join(f"[m{k}]" for k in range(n)) + f"amix=inputs={n}:duration=longest:dropout_transition=0,volume={n}[o]" if n > 1
                  else "[m0]anull[o]")
        r = run(cmd + ["-filter_complex", ";".join(fc), "-map", "[o]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out])
        if r.returncode:
            log(f"⚠ Ghép nhạc nền lỗi: {(r.stderr or '')[-200:]}")
            return None, []
    dung_cu.update({d["pick"]: time.time() for d in dung if d.get("nguon") == "kho"})
    jsave(NHAC_DUNG, dung_cu)
    for d in dung:
        if d.get("kk"):
            continue
        credits.append({"ten": d["ten"], "nguon": d["nguon"], "credit": d["credit"], "cam_xuc": d["ma"], "tu": round(d["s"], 1)})
    ng = jload(od / "_nguon.json", {}) or {}
    ng[out.name] = credits
    jsave(od / "_nguon.json", ng)
    log("Nhạc nền: " + " → ".join(f"{_mmss(d['s'])} {d['ma']} «{d['ten']}»" + (" (Openverse)" if d["nguon"] == "ov" else "") for d in dung if not d.get("kk"))
        + ("" if not kk else " · không khí: " + ", ".join(f"{_mmss(d['s'])}–{_mmss(d['e'])} {d['ten']}" for d in kk)))
    return out.relative_to(folder).as_posix(), credits


def doc_bang(text: str):
    pt, pc, items, loi = [], {}, [], []
    lines = text.replace("\r", "").split("\n")
    k = 0
    while k < len(lines):
        ln = lines[k].strip()
        k += 1
        if not ln or ln.startswith("#") or ln.startswith("```"):
            continue
        if ln.startswith("PHAN_TICH"):
            pt.append(ln.split(":", 1)[1].strip() if ":" in ln else "")
            while k < len(lines) and not lines[k].strip().startswith("HET_PHAN_TICH"):
                pt.append(lines[k])
                k += 1
            k += 1
            continue
        if ln.startswith("PHONG_CACH"):
            js = ln.split("|", 1)[1] if "|" in ln else "{}"
            while k < len(lines) and js.count("{") > js.count("}"):  # JSON nhiều dòng
                js += lines[k]
                k += 1
            try:
                pc = json.loads(js)
            except Exception as e:  # noqa
                loi.append(f"PHONG_CACH không đọc được: {e}")
            continue
        p = ln.split("|", 3)
        if len(p) < 3:
            loi.append(f"Bỏ dòng: {ln[:80]}")
            continue
        js = p[3] if len(p) > 3 else "{}"
        while k < len(lines) and js.count("{") > js.count("}"):
            js += lines[k]
            k += 1
        try:
            t, dur, loai = float(p[0]), float(p[1]), p[2].strip().lower()
            o = json.loads(js) if js.strip() else {}
        except Exception as e:  # noqa
            loi.append(f"Dòng lỗi ({e}): {ln[:80]}")
            continue
        if loai not in ("canh", "anh", "chu", "mc", "canhai", "dohoa", "tulieu", "chuong", "am"):
            loi.append(f"Loại lạ '{loai}': {ln[:60]}")
            continue
        items.append({"t": t, "dur": max(0.8, dur), "loai": loai, **o})
    return "\n".join(pt).strip(), pc, items, loi


def _vo_khoang(doan):
    """các khoảng giọng đọc (đã gộp liền nhau)"""
    out = []
    for d in doan:
        if d["loai"] != "voice":
            continue
        if out and abs(out[-1][1] - d["s"]) < 0.05:
            out[-1][1] = d["e"]
        else:
            out.append([d["s"], d["e"]])
    return out


# ================================================================ ĐỒ HOẠ DỰNG THEO NỘI DUNG + TRANH HOÁ ẢNH (scripts/tcs_dh, chép từ TrueCrime)
MAU_DH = ("tinnhan", "cuocgoi", "dongthoigian", "hientruong", "bando", "bang", "tailieu", "bao", "banhoso", "cctv", "dunglai", "tieude", "trichdan")
VE_TC = ("chi", "xam", "muc", "mau_nuoc", "bao_in", "am_ban")


def _rgb(h, df):
    try:
        h = str(h).lstrip("#")
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    except Exception:
        return df


def tc_style(pc: dict) -> dict:
    """PHONG_CACH -> phong cách của bộ đồ hoạ: màu nhấn + font (file .ttf thật) + tuỳ chỉnh thêm trong pc["tc"]"""
    st = {"mau_nhan": _rgb(pc.get("nhan"), (190, 28, 28)), "nhan_co": 18}
    f = {}
    for k, fam, wt in (("tieu_de", pc.get("font_tieu_de"), 700), ("chu", pc.get("font_chu"), 400), ("chu_dam", pc.get("font_chu"), 700),
                       ("serif", pc.get("font_trich"), 400)):
        p_ = _ttf(fam, wt) if fam else None
        if p_:
            f[k] = str(p_)
    if f:
        st["font"] = f
    st.update(pc.get("tc") or {})
    return st


def _tc_mot(job):
    """1 khối đồ hoạ / 1 ảnh tranh hoá -> mp4 1920x1080 (chạy trong tiến trình riêng)"""
    entry, base, out, style, son = job
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        if Path(out).exists() and Path(out).stat().st_size > 2000:
            return out, None
        if son:  # sơn dầu vẽ bay: lọc ảnh trước rồi dựng như ảnh thường
            from tcs_dh import sondao
            src = Path(base) / entry["file"]
            dst = Path(out).with_suffix(".son.jpg")
            if not dst.exists():
                sondao.lam(str(src), str(dst), seed=int(hashlib.md5(entry["file"].encode()).hexdigest()[:6], 16) % 997)
            entry = dict(entry, file=os.path.relpath(dst, base))
        from tcs_dh import scenes
        scenes.render_entry(entry, base, out, overlay_mode=True, style=style)
        return out, None
    except Exception as e:  # noqa
        return out, f"{type(e).__name__}: {str(e)[:200]}"


def dung_tc(folder: Path, jobs: dict, pc: dict):
    """jobs {gid: (entry, kieu)} -> {gid: đường dẫn mp4 tương đối}; dựng song song, có cache theo nội dung"""
    if not jobs:
        return {}, []
    st = tc_style(pc)
    od = folder / "assets" / "dai" / "dh"
    od.mkdir(parents=True, exist_ok=True)
    work = []
    for gid, (entry, son) in jobs.items():
        key = hashlib.md5(json.dumps([entry, st, son, "v1"], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:10]
        if entry.get("file"):
            fp = folder / entry["file"]
            key += f"-{int(fp.stat().st_mtime) if fp.exists() else 0}"
        work.append((gid, (entry, str(folder), str(od / f"{gid}-{entry.get('loai')}-{key}.mp4"), st, son)))
    n = max(1, min(4, (os.cpu_count() or 4) - 2))
    out, loi = {}, []
    with cf.ProcessPoolExecutor(n) as ex:
        for i, ((gid, _), (p_, e)) in enumerate(zip(work, ex.map(_tc_mot, [w for _, w in work]))):
            if e:
                loi.append(f"{gid}: {e}")
            else:
                out[gid] = Path(p_).relative_to(folder).as_posix()
            if i % 4 == 0:
                tien(folder, 0.8 + 0.05 * i / len(work), f"Dựng đồ hoạ {i + 1}/{len(work)}")
    return out, loi


def _loc_mot(job):
    src, dst, ve = job
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        if Path(dst).exists():
            return dst, None
        if ve == "son_dau":
            from tcs_dh import sondao
            sondao.lam(src, dst, seed=int(hashlib.md5(src.encode()).hexdigest()[:6], 16) % 997)
        else:
            from PIL import Image
            from tcs_dh import kieuve
            kieuve.ap(Image.open(src).convert("RGB"), ve).convert("RGB").save(dst, quality=92)
        return dst, None
    except Exception as e:  # noqa
        return dst, str(e)[:160]


def loc_anh(folder: Path, jobs: dict) -> dict:
    """{gid: (ảnh, kiểu ve)} -> {gid: Path ảnh đã lọc} (sơn dầu vẽ bay / màu nước / chì / mực / in báo / xám)"""
    od = folder / "assets" / "dai" / "ve"
    od.mkdir(parents=True, exist_ok=True)
    work = {g: (str(p), str(od / f"{g}-{v}-{hashlib.md5(f'{p}|{p.stat().st_mtime}|{v}'.encode()).hexdigest()[:8]}.jpg"), v)
            for g, (p, v) in jobs.items() if v in VE_TC + ("son_dau",)}
    out = {}
    with cf.ProcessPoolExecutor(max(1, min(4, (os.cpu_count() or 4) - 2))) as ex:
        for (g, _), (d, e) in zip(work.items(), ex.map(_loc_mot, list(work.values()))):
            if e:
                log(f"⚠ {g}: tranh hoá lỗi {e}")
            else:
                out[g] = Path(d)
    return out


def _xl_mot(job):
    import hw
    src, dst, tu, dur, toc, vf = job
    if Path(dst).exists() and Path(dst).stat().st_size > 5000:
        return dst, None
    n = max(1, round(dur * FPS))
    pre = ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{tu:.3f}", "-t", f"{dur * toc + 0.4:.3f}", "-i", src, "-an",
           "-vf", f"setpts=PTS/{toc:.4f},fps={FPS},{vf},format=yuv420p", "-frames:v", str(n)]
    r = hw.run_enc(pre, ["-r", str(FPS), "-movflags", "+faststart"], dst)
    return dst, ((r.stderr or "")[-200:] if r.returncode else None)


def xu_ly_canh(folder: Path, jobs: dict, pc: dict) -> dict:
    """{gid: (file, từ giây, dài, tốc độ, mức)} -> {gid: đường dẫn tương đối} — cảnh quay thành NỀN KHÔNG KHÍ hợp phong cách:
    mức ro (chỉnh màu + hạt) · mo (mờ nhẹ) · rat_mo (mờ hẳn — dưới đồ hoạ AI, chi tiết lạc không còn đọc được).
    PHONG_CACH "nen": {"muc": ro|mo|rat_mo|goc, "bao_hoa": 0.75, "sang": -0.04, "am": 0.5 (−1 lạnh … 1 ấm), "hat": true, "vien": true}"""
    cfg = {"bao_hoa": 0.78, "sang": -0.04, "tuong_phan": 1.05, "hat": True, "vien": True}
    nh = _rgb(pc.get("nhan"), (200, 120, 60))
    cfg["am"] = max(-1.0, min(1.0, (nh[0] - nh[2]) / 160))  # màu nhấn ấm -> cảnh ấm, lạnh -> cảnh lạnh
    cfg.update((pc.get("nen") or {}))
    am = float(cfg["am"])
    mau = (f"colorbalance=rs={0.05 * am:.3f}:gs={0.01 * am:.3f}:bs={-0.06 * am:.3f}:rm={0.04 * am:.3f}:bm={-0.05 * am:.3f}")
    blur = {"ro": "", "mo": "gblur=sigma=4,", "rat_mo": "scale=640:360,gblur=sigma=9,scale=1920:1080,"}
    od = folder / "assets" / "dai" / "nen"
    od.mkdir(parents=True, exist_ok=True)
    work = {}
    for g, (p, tu, dur, toc, muc) in jobs.items():
        vf = (f"scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,{blur.get(muc, '')}"
              f"eq=saturation={cfg['bao_hoa']}:brightness={cfg['sang'] - (0.05 if muc == 'rat_mo' else 0)}:contrast={cfg['tuong_phan']},{mau}"
              + (",vignette=angle=PI/4.6" if cfg.get("vien") else "") + (",noise=c0s=7:c0f=t" if cfg.get("hat") else ""))
        key = hashlib.md5(f"{p}|{tu}|{dur:.2f}|{toc}|{vf}".encode()).hexdigest()[:10]
        work[g] = (str(p), str(od / f"{g}-{muc}-{key}.mp4"), tu, dur, toc, vf)
    out, n = {}, 0
    with cf.ThreadPoolExecutor(3) as ex:
        for (g, _), (d, e) in zip(work.items(), ex.map(_xl_mot, list(work.values()))):
            n += 1
            if e:
                log(f"⚠ {g}: xử lý cảnh lỗi {e} — dùng cảnh gốc")
            else:
                out[g] = Path(d).relative_to(folder).as_posix()
            if n % 10 == 0:
                tien(folder, 0.82 + 0.06 * n / len(work), f"Xử lý cảnh {n}/{len(work)}")
    return out



def mo_den(folder: Path, plan: dict) -> list:
    """MỞ ĐẦU / KẾT THÚC MƯỢT (chốt 15/12 — mặc định mọi video dài): hình mờ từ đen ra (1s) và mờ về đen (1,5s) bằng cảnh AI
    canh/mo-den (chép từ canh-ai/mau-ngang/mo-den); tiếng to dần / nhỏ dần chỉ ở khoảng KHÔNG có lời (không nuốt chữ đầu / cuối)."""
    import canh_ai
    info = jload(folder / "_work" / "info.json", {}) or {}
    T = float(info.get("durationSec") or 0)
    if T < 5:
        return []
    d = folder / "canh" / "mo-den"
    src = ROOT / "canh-ai" / "mau-ngang" / "mo-den" / "index.html"
    if src.exists():
        d.mkdir(parents=True, exist_ok=True)
        import shutil
        shutil.copy2(src, d / "index.html")
        canh_ai.sync_lib(d)
    ws = jload(folder / "_work" / "words.json", []) or []
    dau = float(ws[0]["start"]) if ws else 0.0
    cuoi = float(ws[-1]["end"]) if ws else T
    VAO, RA = 1.0, 1.5
    els = [{"type": "canhAI", "daiId": "mo-dau", "canh": "canh/mo-den", "data": {"chieu": "vao", "giay": VAO}, "start": 0, "end": VAO,
            "w": 1920, "h": 1080, "z": 60, "fadeIn": 0, "fadeOut": 0},
           {"type": "canhAI", "daiId": "mo-cuoi", "canh": "canh/mo-den", "data": {"chieu": "ra", "giay": RA}, "start": round(T - RA, 3),
            "end": round(T, 3), "w": 1920, "h": 1080, "z": 60, "fadeIn": 0, "fadeOut": 0}]
    a_vao = round(min(0.8, dau), 2)
    a_ra = round(min(1.5, max(0.0, T - cuoi)), 2)
    plan["segFadeIn"] = {"0": a_vao} if a_vao >= 0.15 else {}
    plan["segFadeOut"] = {"0": a_ra} if a_ra >= 0.15 else {}
    return els


def _goc_may(goc: str, pc: dict):
    """GÓC MÁY trên phần MC (chốt 15/12 — như quay nhiều máy): zoom video chính quanh MẶT MC (PHONG_CACH "mc_mat": {x, y} 0–1,
    ước từ sheet.jpg). trung = 1,18 · can = 1,42 · lech = 1,3 đẩy MC về phía nó đang đứng, mở nửa tường bên kia cho chữ.
    -> (scale, x, y, bên tường trống) | None khi toan."""
    m = pc.get("mc_mat") or {}
    fx, fy = float(m.get("x", 0.5)), float(m.get("y", 0.4))
    ben = "phai" if fx < 0.5 else "trai"
    if goc == "trung":
        return 1.18, fx, fy, ben
    if goc == "can":
        return 1.42, fx, fy, ben
    if goc == "lech":
        return 1.3, (1.0 if fx < 0.5 else 0.0), fy, ben
    return None


def _hop_chu(els):
    """hộp bao (x0, y0, x1, y1) px trên khung 1920×1080 của các khối chữ (x = tâm 0–1, y = mép trên)"""
    hs = []
    for e in els:
        if e.get("type") != "text":
            continue
        sz, khung = float(e.get("size") or 48), float(e.get("width") or 1400)
        r = _rong(str(e.get("text") or ""), e.get("font") or "Be Vietnam Pro", sz, weight=int(e.get("weight") or 400),
                  italic=bool(e.get("italic")), upper=bool(e.get("upper")), spacing=float(e.get("spacing") or 0))
        dong = max(1, math.ceil(r / max(1.0, khung - 40)))
        rong = min(r, khung)
        cx = float(e.get("x") if e.get("x") is not None else 0.5) * W
        hs.append((cx - rong / 2, float(e.get("y") or 0), cx + rong / 2, float(e.get("y") or 0) + dong * sz * 1.35))
    if not hs:
        return None
    return (min(h[0] for h in hs), min(h[1] for h in hs), max(h[2] for h in hs), max(h[3] for h in hs))


def _dat_cho_trong(folder: Path, els: list, a: float, b: float, zoom, gid: str) -> list:
    """chốt 16/12: chữ trên phần MC (thẻ tên, từ khoá) đặt theo KHUNG HÌNH THẬT — dò mặt / người + độ rối nền (cho_trong.py), chọn chỗ
    trống nhất, ưu tiên gần vị trí mặc định. Không đọc được khung / thiếu OpenCV -> giữ vị trí mặc định (log ⚠)."""
    hop = _hop_chu(els)
    if not hop:
        return els
    try:
        import cho_trong
        r = cho_trong.tim(folder / "_work" / "ghep.mp4", a, b, hop[2] - hop[0] + 24, hop[3] - hop[1] + 16, zoom=zoom,
                          uu_tien=(hop[0] - 12, hop[1] - 8))
    except Exception as e:  # noqa
        log(f"⚠ {gid}: không phân tích được khung để đặt chữ ({e}) — giữ vị trí mặc định, NHỚ soát bằng mắt")
        return els
    if not r:
        log(f"⚠ {gid}: không đọc được khung để đặt chữ — giữ vị trí mặc định, NHỚ soát bằng mắt")
        return els
    dx, dy = r[0] + 12 - hop[0], r[1] + 8 - hop[1]
    if r[2] > 0.02:
        log(f"⚠ {gid}: chữ trên MC vẫn chạm vùng người {r[2]:.0%} (khung chật) — soát bằng mắt")
    for e in els:
        if e.get("type") == "text":
            e["x"] = round((float(e.get("x") if e.get("x") is not None else 0.5) * W + dx) / W, 4)
            e["y"] = round(float(e.get("y") or 0) + dy)
    return els


def _zoom_luc(items, t, pc):
    """góc máy (k, x, y) đang áp lên phần MC ở giây t (dòng mc có goc phủ t, bắt đầu muộn nhất) — None = toàn"""
    ok = [x for x in items if x["loai"] == "mc" and x.get("goc") and x["t"] <= t + 0.05 and x["t"] + x["dur"] > t]
    if not ok:
        return None
    g = _goc_may(str(max(ok, key=lambda x: x["t"]).get("goc")), pc)
    return (g[0], g[1], g[2]) if g else None


def _cat_mc(a, b, vo, bam=False):
    """[a, b] cắt theo các khoảng voice -> danh sách mảnh nằm trong voice (bam: hít mép khoảng voice nếu lệch < 0,6s)"""
    out = []
    for s, e in vo:
        x, y = max(a, s), min(b, e)
        if y - x > 0.3:
            if bam:
                x = s if x - s < 0.6 else x
                y = e if e - y < 0.6 else y
            out.append((x, y))
    return out


def _het_vo(y, vo):
    """y là mép cuối 1 khoảng voice (sau đó là MC / hết video)?"""
    return any(abs(y - e) < 0.02 for s, e in vo)


def _nen_png(folder: Path, mau: str, nhan: str) -> str:
    """ảnh nền tối cho thẻ chữ (theo màu phong cách)"""
    from PIL import Image, ImageDraw, ImageFilter
    d = folder / "assets" / "dai"
    d.mkdir(parents=True, exist_ok=True)
    key = hashlib.md5(f"{mau}|{nhan}".encode()).hexdigest()[:8]
    p = d / f"nen-{key}.jpg"
    if not p.exists():
        def rgb(h, df):
            try:
                h = h.lstrip("#")
                return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
            except Exception:
                return df
        c = rgb(mau, (20, 20, 24))
        lum = 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
        if lum > 70:  # màu sáng -> nền tối pha màu nhấn
            c = tuple(int(x * 0.12) for x in rgb(nhan, (40, 30, 30)))
        im = Image.new("RGB", (W, H), c)
        dr = ImageDraw.Draw(im)
        hi = tuple(min(255, int(x * 1.8 + 14)) for x in c)
        dr.ellipse([W * 0.15, H * 0.05, W * 0.85, H * 0.95], fill=hi)
        im = im.filter(ImageFilter.GaussianBlur(220))
        import numpy as np
        a = np.asarray(im).astype(np.int16)
        a += np.random.default_rng(1).integers(-6, 7, a.shape[:2], dtype=np.int16)[..., None]
        Image.fromarray(np.clip(a, 0, 255).astype("uint8")).save(p, quality=92)
    return p.relative_to(folder).as_posix()


def _lop_toi(folder: Path) -> str:
    """lớp tối giữa khung (PNG trong suốt) để chữ trích nổi trên cảnh"""
    from PIL import Image, ImageFilter
    d = folder / "assets" / "dai"
    d.mkdir(parents=True, exist_ok=True)
    p = d / "lop-toi.png"
    if not p.exists():
        import numpy as np
        y, x = np.mgrid[0:H, 0:W]
        r = np.sqrt(((x - W / 2) / (W * 0.55)) ** 2 + ((y - H / 2) / (H * 0.6)) ** 2)
        a = np.clip(0.55 + 0.35 * r, 0, 0.92) * 255
        im = np.zeros((H, W, 4), "uint8")
        im[..., 3] = a.astype("uint8")
        Image.fromarray(im, "RGBA").save(p)
    return p.relative_to(folder).as_posix()


_FONTS = {}


def _ttf(family, weight=400, italic=False):
    k = (family, weight, italic)
    if k not in _FONTS:
        try:
            import ve_nhanh
            _FONTS[k] = ve_nhanh.Fonts().get(family, weight, italic)[0]
        except Exception:
            _FONTS[k] = None
    return _FONTS[k]


def _rong(text, family, size, weight=400, italic=False, upper=False, spacing=0):
    """bề ngang chữ (px) — đo bằng đúng file font, không có thì ước lượng"""
    t = text.upper() if upper else text
    try:
        from PIL import ImageFont
        f = ImageFont.truetype(str(_ttf(family, weight, italic)), int(size))
        return max(f.getlength(ln) + spacing * len(ln) for ln in t.split("\n"))
    except Exception:
        return max(len(ln) for ln in t.split("\n")) * size * 0.56 + spacing * len(t)


def _x_trai(text, family, size, left=96, **kw):
    """x (tâm 0–1) để khối chữ canh mép TRÁI ở `left` px"""
    return round((left + _rong(text, family, size, **kw) / 2) / W, 4)


def chu_els(folder: Path, o: dict, a: float, b: float, pc: dict, gid: str, tren_canh=True):
    """khối chữ (kieu trich / moc / ten / tieu_de) trong [a, b]"""
    if not o or not o.get("chu"):
        return []
    kieu = o.get("kieu") or "trich"
    mau, nhan = pc.get("mau_chu") or "#FFFFFF", pc.get("nhan") or "#E8B04B"
    f_chu, f_trich, f_td = pc.get("font_chu") or "Be Vietnam Pro", pc.get("font_trich") or pc.get("font_chu") or "Be Vietnam Pro", \
        pc.get("font_tieu_de") or pc.get("font_chu") or "Be Vietnam Pro"
    a1, b1 = a + 0.35, b - 0.25
    if b1 - a1 < 1.0:
        a1, b1 = a, b
    els, ch, phu = [], str(o["chu"]).strip(), str(o.get("phu") or "").strip()
    base = {"daiId": gid, "start": round(a1, 3), "end": round(b1, 3), "look": "clean", "shadow": "soft", "z": 30}
    if kieu == "trich":
        if tren_canh:
            els.append({"type": "broll", "daiId": gid, "src": _lop_toi(folder), "start": round(a1 - 0.2, 3), "end": round(b1 + 0.2, 3), "z": 25,
                        "kb": False, "transition": "fade", "exit": "fade"})
        sz = int(o.get("co") or 64)
        y0 = 400 if len(ch) < 60 else 360
        els.append({**base, "type": "text", "text": ch, "font": f_trich, "size": sz, "color": mau, "italic": bool(pc.get("trich_nghieng", True)),
                    "width": 1400, "y": y0, "anim": "fade", "out": "fade", "inDur": 0.6, "align": "center"})
        if phu:  # tên người nói ngay dưới câu trích
            # số dòng THẬT sau khi tự xuống dòng (đo bằng font, khung 1400px; chừa hao vì trình duyệt ngắt sớm hơn số đo) — sửa 16/12: câu 44–55 ký tự xuống 2 dòng mà tên người
            # nói vẫn đặt như 1 dòng -> đè lên câu trích
            nd = sum(max(1, math.ceil(_rong(ln, f_trich, sz, italic=bool(pc.get("trich_nghieng", True))) / 1180)) for ln in ch.split("\n"))
            els.append({**base, "type": "text", "text": phu, "font": f_chu, "size": 34, "color": nhan, "y": round(y0 + nd * sz * 1.35 + 36),
                        "anim": "fade", "out": "fade", "start": round(a1 + 0.5, 3), "spacing": 2})
    elif kieu == "moc":
        sz = int(o.get("co") or 40)
        els.append({**base, "type": "text", "text": ch, "font": f_chu, "weight": 700, "size": sz, "color": mau, "upper": True,
                    "spacing": 5, "x": _x_trai(ch, f_chu, sz, weight=700, upper=True, spacing=5), "width": 1400, "align": "left", "y": 70,
                    "anim": "left", "out": "fade"})
        if phu:
            els.append({**base, "type": "text", "text": phu, "font": f_chu, "size": 28, "color": nhan, "x": _x_trai(phu, f_chu, 28), "width": 1400,
                        "align": "left", "y": 128, "anim": "fade", "out": "fade", "start": round(a1 + 0.3, 3)})
    elif kieu == "ten":
        y0 = 720 if (pc.get("phu_de") or {}).get("bat", True) else 840
        sz = int(o.get("co") or 56)
        # thẻ tên gọn (sửa 16/12): mỗi dòng rộng tối đa 760px (chức vụ dài tự xuống dòng) cho lọt vào khoảng tường trống; trên phần MC
        # vị trí cuối cùng do _dat_cho_trong (cho_trong.py) chọn theo khung hình thật
        KH = 760
        r_ten = min(KH, _rong(ch, f_td, sz, weight=700))
        r_phu = min(KH, _rong(phu, f_chu, 32, upper=True, spacing=3)) if phu else 0
        dong_ten = max(1, math.ceil(_rong(ch, f_td, sz, weight=700) / (KH - 40)))
        trai = 96
        if o.get("_ben") == "phai":
            trai = int(max(96, min(W * 0.55, W - 96 - max(r_ten, r_phu))))
        els.append({**base, "type": "text", "text": ch, "font": f_td, "weight": 700, "size": sz, "color": mau, "x": round((trai + r_ten / 2) / W, 4),
                    "width": KH, "align": "left", "y": y0, "anim": "left", "out": "fade"})
        if phu:
            els.append({**base, "type": "text", "text": phu, "font": f_chu, "size": 32, "color": nhan, "upper": True, "spacing": 3,
                        "x": round((trai + r_phu / 2) / W, 4), "width": KH, "align": "left", "y": y0 + round(dong_ten * sz * 1.32) + 4,
                        "anim": "fade", "out": "fade", "start": round(a1 + 0.3, 3)})
    elif kieu == "tu_khoa":  # TỪ KHOÁ trên phần MC: chữ to ở nửa tường trống (o["_ben"] do dòng mc tính theo vị trí mặt MC)
        cx = 0.73 if o.get("_ben", "phai") == "phai" else 0.27
        n = len(ch)
        sz = int(o.get("co") or (110 if n <= 9 else 84 if n <= 16 else 64))
        dong = max(1, math.ceil(n * 0.66 * sz / 740))  # số dòng ước tính (chữ in hoa serif, khung 760px)
        vien = {"look": "plain", "stroke": 5, "strokeColor": "#14100D", "shadow": "soft"}  # tường MC hay rực màu -> viền tối cho dễ đọc
        els.append({**base, **vien, "type": "text", "text": ch, "font": f_td, "weight": 700, "size": sz, "color": mau, "upper": True, "spacing": 3,
                    "x": cx, "width": 760, "y": 330, "anim": "up", "out": "fade", "inDur": 0.5, "align": "center"})
        if phu:
            els.append({**base, **vien, "stroke": 4, "type": "text", "text": phu, "font": f_trich, "size": 42, "color": mau, "italic": True, "x": cx,
                        "width": 760, "y": 330 + round(dong * sz * 1.32) + 22, "anim": "fade", "out": "fade", "start": round(a1 + 0.4, 3),
                        "align": "center"})
    else:  # tieu_de
        els.append({**base, "type": "text", "text": ch, "font": f_td, "weight": 700, "size": int(o.get("co") or 120), "color": mau, "upper": True,
                    "spacing": 6, "width": 1600, "y": 380, "anim": "blur", "out": "fade", "inDur": 0.8, "align": "center"})
        if phu:
            els.append({**base, "type": "text", "text": phu, "font": f_trich, "size": 48, "color": nhan, "italic": True, "width": 1500, "y": 560,
                        "anim": "fade", "out": "fade", "start": round(a1 + 0.6, 3), "align": "center"})
    return els


def nhap(folder: Path, bang: str):
    folder = Path(folder).resolve()
    dd = folder / "_work" / "dai"
    doan = jload(dd / "doan.json")
    info = jload(folder / "_work" / "info.json", {})
    if not doan:
        sys.exit("Chưa ghép mạch chính (dai ghep).")
    T = float(info.get("durationSec") or doan[-1]["e"])
    bp = (folder / bang) if not os.path.isabs(bang) else Path(bang)
    pt, pc, items, loi = doc_bang(bp.read_text(encoding="utf-8"))
    for x in loi:
        log("⚠ " + x)
    if not items:
        sys.exit("Bảng dựng không có dòng nào.")
    if pt:
        (dd / "phan-tich.md").write_text(pt + "\n", encoding="utf-8")
    if pc:
        jsave(dd / "phong-cach.json", pc)
    else:
        pc = jload(dd / "phong-cach.json", {})
    toc0 = float(pc.get("toc") or 1)
    bo_dh = [it for it in items if it["loai"] == "dohoa"]
    if bo_dh:  # bộ đồ hoạ cũ (TrueCrime) đã TẮT — người dùng chê xấu, cứng; đồ hoạ = canhai viết riêng
        log(f"⚠ Bỏ {len(bo_dh)} dòng dohoa (bộ đồ hoạ cũ đã tắt) — viết bằng canhai: " + ", ".join(f"{_mmss(x['t'])} {x.get('mau')}" for x in bo_dh[:6]))
        items = [it for it in items if it["loai"] != "dohoa"]
    buon = any(w in (pt + json.dumps(pc, ensure_ascii=False)).lower() for w in ("buồn", "u tối", "vụ án", "bi kịch", "mất mát", "sad", "dark"))
    vo = _vo_khoang(doan)
    chuong = sorted([it for it in items if it["loai"] == "chuong"], key=lambda x: x["t"])  # chương: nhạc theo cảm xúc + tiếng chuyển chương
    am_ds = sorted([it for it in items if it["loai"] == "am"], key=lambda x: x["t"])  # tiếng đời thường đúng câu (gõ cửa, bước chân…)
    items = [it for it in items if it["loai"] not in ("chuong", "am")]
    if len(am_ds) > 10:
        log(f"⚠ {len(am_ds)} dòng am — video dài nên ít (≤ 6–8 khoảnh khắc quan trọng), xem lại cho đỡ rối.")
    for c in chuong:
        if c.get("cam_xuc") and c["cam_xuc"] not in NHAC_CX:
            log(f"⚠ Chương {_mmss(c['t'])} cảm xúc nhạc lạ '{c['cam_xuc']}' (có: {', '.join(NHAC_CX)}) → nhe_nhang")
            c["cam_xuc"] = "nhe_nhang"
    # TƯ LIỆU RIÊNG của dự án (dòng tulieu: file người dùng tải về, dùng thẳng — không tìm, không lọc màu)
    tl = [_tl_meta(x) for x in tl_ds(folder)]
    tl_dung, giu_ = set(), []
    for it in items:
        if it["loai"] != "tulieu":
            giu_.append(it)
            continue
        x = tl_tim(tl, it.get("file") or it.get("so"))
        if not x:
            log(f"⚠ Bỏ dòng tulieu {_mmss(it['t'])}: không thấy '{it.get('file')}' trong tư liệu (xem danh sách: video_dai.py tulieu)")
            continue
        it["_tl"] = x
        tl_dung.add(x["ten"])
        if x["kind"] == "video":
            it["toc"] = max(0.5, min(1.0, float(it.get("toc") or 1)))
            con = (float(x.get("dur") or 0) - float(it.get("tu") or 0)) / it["toc"]
            if con > 0.5 and it["dur"] > con + 0.3:
                log(f"  {_mmss(it['t'])} tư liệu #{x['so']} chỉ còn {con:.1f}s (từ giây {it.get('tu') or 0}) → rút dòng còn {con:.1f}s")
                it["dur"] = round(con, 2)
        giu_.append(it)
    items = giu_
    items.sort(key=lambda x: x["t"])
    # id + cắt phần lấn MC
    hinh = []
    for k, it in enumerate(items):
        it["id"] = f"g{k + 1:03d}"
        it["t"] = max(0.0, min(T - 0.5, it["t"]))
        it["dur"] = min(it["dur"], T - it["t"])
        if it["loai"] in ("canh", "anh", "dohoa", "tulieu") or (it["loai"] == "chu" and it.get("nen", "toi") == "toi"):  # canhai = lớp phủ, không kéo dài lấp khe
            if it["loai"] == "canh":
                it["toc"] = max(0.5, min(1.0, float(it.get("toc") or toc0)))
            hinh.append(it)
    # phủ kín đoạn voice: kéo dài cảnh trước tới cảnh sau (khe nhỏ), báo khe lớn
    hinh.sort(key=lambda x: x["t"])
    for a, b in zip(hinh, hinh[1:]):
        gap = b["t"] - (a["t"] + a["dur"])
        if 0 < gap < 6 and _cat_mc(a["t"] + a["dur"], b["t"], vo):
            a["dur"] = b["t"] - a["t"]
    khe = []
    for s, e in vo:
        cov = sorted((max(s, x["t"]), min(e, x["t"] + x["dur"])) for x in hinh if x["t"] < e and x["t"] + x["dur"] > s)
        cur = s
        for x, y in cov:
            if x - cur > 0.6:
                khe.append((cur, x, s, e))
            cur = max(cur, y)
        if e - cur > 0.6:
            khe.append((cur, e, s, e))
    # khe còn lại: kéo cảnh gần nhất phủ (≤ 8s), không thì thêm thẻ chữ lời đọc (sau báo để viết thêm cảnh)
    cau = jload(dd / "cau.json", [])
    them = []
    tram_pool = [x for x in tl if x["tram"] and x["ten"] not in tl_dung] + [x for x in tl if x["tram"] and x["ten"] in tl_dung]
    for x, y, s, e in khe:  # chỉ mượn cảnh nằm CÙNG khoảng voice (không vượt qua phần MC)
        prev = max((h for h in hinh if s - 0.6 <= h["t"] + h["dur"] <= x + 0.05 and h["t"] < x), key=lambda h: h["t"] + h["dur"], default=None)
        if prev and y - (prev["t"] + prev["dur"]) <= 8 and (prev["loai"] in ("canh", "anh", "chu", "dohoa") or (prev["loai"] == "tulieu" and prev["_tl"]["kind"] == "anh")):
            prev["dur"] = y - prev["t"]
            continue
        nxt = min((h for h in hinh if y - 0.05 <= h["t"] <= e + 0.05), key=lambda h: h["t"], default=None)
        if nxt and nxt["t"] - x <= 8 and (nxt["loai"] in ("canh", "anh", "chu", "dohoa") or (nxt["loai"] == "tulieu" and nxt["_tl"]["kind"] == "anh")):
            nxt["dur"] += nxt["t"] - x
            nxt["t"] = x
            continue
        if tram_pool:  # ảnh trám của người dùng lấp chỗ trống (mỗi ảnh ≤ 6s, xoay vòng)
            cur_ = x
            while y - cur_ > 0.6:
                d_ = y - cur_ if y - cur_ <= 8.0 else 6.0
                tr = tram_pool.pop(0)
                tram_pool.append(tr)
                if tr["kind"] == "video":
                    d_ = min(d_, max(1.0, float(tr.get("dur") or 1)))
                them.append({"t": cur_, "dur": d_, "loai": "tulieu", "_tl": tr, "file": tr["ten"], "id": f"x{len(them) + 1:03d}",
                             "_tu_lap": True, "_tram": True})
                tl_dung.add(tr["ten"])
                cur_ += d_
            continue
        txt = " ".join(c["text"] for c in cau if c.get("s") is not None and x - 0.5 <= c["s"] < y)[:90]
        them.append({"t": x, "dur": y - x, "loai": "chu", "kieu": "trich", "chu": txt or "…", "nen": "toi", "id": f"x{len(them) + 1:03d}", "_tu_lap": True})
    if them:
        n_tr = sum(1 for t in them if t.get("_tram"))
        chu_ = [t for t in them if not t.get("_tram")]
        if n_tr:
            log(f"Lấp {n_tr} chỗ trống trong đoạn giọng đọc bằng ảnh trám của bạn.")
        if chu_:
            log(f"⚠ {len(chu_)} khe trong đoạn giọng đọc chưa có cảnh (dài > 8s) → tạm đặt thẻ chữ; nên viết thêm dòng canh: "
                + ", ".join(f"{_mmss(t['t'])}–{_mmss(t['t'] + t['dur'])}" for t in chu_[:8]))
        items += them
        hinh += them
    # tìm ứng viên song song
    can = [it for it in items if it["loai"] in ("canh", "anh")]
    tien(folder, 0.1, f"Tìm cảnh cho {len(can)} dòng")
    with cf.ThreadPoolExecutor(6) as ex:
        res = list(ex.map(lambda it: ung_vien(it, buon), can))
    uv = {it["id"]: r for it, r in zip(can, res)}
    dung, chon_ds, khong = set(), {}, []
    old = jload(dd / "chon.json", {})
    theo_tk = {}  # chèn / bỏ dòng làm mã g### dịch đi -> vẫn nhận lại cảnh cũ theo (loại, từ khoá, cảnh)
    for o in old.values():
        theo_tk.setdefault((o.get("loai"), o.get("tu_khoa"), o.get("canh") or ""), o)
    for it in can:
        cs = uv[it["id"]]
        pick = None
        o = old.get(it["id"])
        if not (o and o.get("tu_khoa") == it.get("tu_khoa") and o.get("loai") == it["loai"]):
            o = theo_tk.get((it["loai"], it.get("tu_khoa"), it.get("canh") or ""))
        if o and o.get("tu_khoa") == it.get("tu_khoa") and o.get("loai") == it["loai"]:  # nhập lại cùng dòng -> giữ cảnh cũ
            pick = next((c for c in cs if c["id"] == o["cid"]), None)
        pick = pick if pick and pick["id"] not in dung else chon(it, cs, dung, set())
        if not pick:
            khong.append(it)
            continue
        dung.add(pick["id"])
        chon_ds[it["id"]] = pick
    for it in khong:  # không tìm được cảnh -> cảnh liền trước (cùng khoảng voice) kéo dài phủ chỗ đó, khỏi lộ nền đen
        prev = max((h for h in can if h["id"] in chon_ds and h["t"] < it["t"] and h["t"] + h["dur"] >= it["t"] - 0.1), key=lambda h: h["t"], default=None)
        if prev and it["t"] + it["dur"] - prev["t"] <= 25:
            prev["dur"] = it["t"] + it["dur"] - prev["t"]
    tien(folder, 0.35, f"Tải {len(chon_ds)} cảnh ({6} luồng)")
    loi_tai = []

    def _t(kv):
        k, c = kv
        try:
            return k, tai(folder, c), None
        except Exception as e:  # noqa
            return k, None, str(e)[:100]
    files = {}
    with cf.ThreadPoolExecutor(6) as ex:
        for i, (k, p, e) in enumerate(ex.map(_t, list(chon_ds.items()))):
            if p:
                files[k] = p
            else:
                loi_tai.append(f"{k}: {e}")
            if i % 15 == 0:
                tien(folder, 0.35 + 0.45 * i / max(1, len(chon_ds)), f"Tải cảnh {i + 1}/{len(chon_ds)}")
    # cảnh tải hỏng: thử ứng viên khác 1 lần
    for k in [x.split(":")[0] for x in loi_tai]:
        it = next(i for i in can if i["id"] == k)
        c2 = chon(it, uv[k], dung, {chon_ds[k]["id"]})
        if c2:
            try:
                files[k] = tai(folder, c2)
                chon_ds[k] = c2
                dung.add(c2["id"])
            except Exception:
                pass
    # nhớ lựa chọn + ứng viên (cho soát / thay)
    jsave(dd / "chon.json", {k: {"cid": c["id"], "tu_khoa": next(i for i in can if i["id"] == k).get("tu_khoa"),
                                  "canh": next(i for i in can if i["id"] == k).get("canh") or "", "tk2": next(i for i in can if i["id"] == k).get("tk2") or [],
                                  "loai": next(i for i in can if i["id"] == k)["loai"], "q": c.get("q"), "tags": c.get("tags"), "page": c.get("page"),
                                  "file": files[k].relative_to(folder).as_posix() if k in files else None} for k, c in chon_ds.items()})
    jsave(dd / "ung-vien.json", {k: [{x: c.get(x) for x in ("id", "q", "dur", "url", "w", "h", "tags", "thumb", "page", "khop", "ext", "ov", "credit")}
                                     for c in v[:16]] for k, v in uv.items()})
    # ảnh tranh hoá (chỉ LỌC ảnh: son_dau / mau_nuoc / chi / muc / bao_in / xam — Nhamoi tự lia máy) + XỬ LÝ CẢNH QUAY làm nền không khí
    chuyen = pc.get("chuyen") or "fade"
    cdur = float(pc.get("chuyen_dur") or 0.5)
    tc_files = {}
    ve_jobs = {}
    for it in items:
        if it["loai"] == "anh" and it["id"] in files:
            ve = it.get("ve", pc.get("ve"))
            if it.get("khung") or pc.get("khung_anh"):
                log(f"  {it['id']}: bỏ qua \"khung\" (khung ảnh của bộ đồ hoạ cũ đã tắt)")
            if ve:
                ve_jobs[it["id"]] = (files[it["id"]], ve)
    if ve_jobs:
        tien(folder, 0.8, f"Tranh hoá {len(ve_jobs)} ảnh")
        for gid, p_ in loc_anh(folder, ve_jobs).items():
            files[gid] = p_
    # cảnh quay: cắt đúng đoạn dùng, làm chậm, chỉnh màu theo phong cách, hạt phim; dưới đồ hoạ AI thì làm mờ hẳn
    phu = [(x["t"], x["t"] + x["dur"]) for x in items if x["loai"] == "canhai"]
    nen_jobs = {}
    for it in items:
        if it["loai"] != "canh" or it["id"] not in files:
            continue
        muc = it.get("nen") or ("rat_mo" if any(min(b_, it["t"] + it["dur"]) - max(a_, it["t"]) > 0.5 for a_, b_ in phu) else (pc.get("nen") or {}).get("muc", "ro"))
        if muc == "goc":
            continue
        c = chon_ds[it["id"]]
        need = (it["dur"] + cdur) * it["toc"] + 0.3
        tu = round(max(0.0, min(c["dur"] - need, c["dur"] * 0.15)), 2) if c["dur"] > need + 0.3 else 0.0
        nen_jobs[it["id"]] = (files[it["id"]], tu, it["dur"] + cdur, it["toc"], muc)
    xl = xu_ly_canh(folder, nen_jobs, pc) if nen_jobs else {}
    tl_jobs = {it["id"]: (it["_tl"], float(it.get("tu") or 0), it["dur"] + cdur, float(it.get("toc") or 1)) for it in items if it["loai"] == "tulieu"}
    if tl_jobs:
        tien(folder, 0.86, f"Tư liệu riêng: {len(tl_jobs)} khối")
    tl_files = xu_ly_tl(folder, tl_jobs) if tl_jobs else {}
    cm = jload(dd / "chon.json", {}) or {}
    for it in items:
        if it["loai"] == "tulieu" and it["id"] in tl_files:
            x = it["_tl"]
            cm[it["id"]] = {"cid": "tl:" + x["ten"], "loai": "tulieu", "tu_khoa": None, "canh": f"TL #{x['so']} {x['ten']}",
                            "q": "trám" if x["tram"] else "tư liệu", "tags": x["note"][:40], "file": tl_files[it["id"]],
                            "tl": {"ten": x["ten"], "tu": float(it.get("tu") or 0), "toc": float(it.get("toc") or 1)}}
    for g in cm:  # nhớ cách xử lý để `thay` làm lại y như vậy với cảnh mới
        cm[g].pop("tc", None)
        cm[g].pop("tc_son", None)
        if g in ve_jobs:
            cm[g]["ve"] = ve_jobs[g][1]
        if g in nen_jobs:
            cm[g]["nen"] = {"dur": nen_jobs[g][2], "toc": nen_jobs[g][3], "muc": nen_jobs[g][4]}
    jsave(dd / "chon.json", cm)
    if nen_jobs:
        log(f"Xử lý {len(xl)}/{len(nen_jobs)} cảnh quay (màu theo phong cách{', làm mờ dưới đồ hoạ AI' if phu else ''}).")
    # dựng plan
    els = []
    nen = _nen_png(folder, pc.get("mau") or "#141418", pc.get("nhan") or "#C8553D")
    hinh.sort(key=lambda x: x["t"])
    for it in items:
        gid = it["id"]
        a, b = it["t"], it["t"] + it["dur"]
        if it["loai"] == "dohoa" or (it["loai"] == "anh" and gid in tc_files):
            if gid not in tc_files:
                continue
            for x, y in _cat_mc(a, b, vo, bam=True) or ([(a, b)] if it["loai"] == "dohoa" else []):
                het = _het_vo(y, vo)
                els.append({"type": "broll", "daiId": gid, "src": tc_files[gid], "start": round(x, 3), "end": round(y if het else y + cdur * 0.5, 3),
                            "z": 10, "transition": chuyen, "exit": "fade" if het else "cut", "inDur": cdur, "kb": False, "from": round(max(0.0, x - a), 2)})
            if it.get("chu"):
                els += chu_els(folder, it["chu"], a, b, pc, gid, tren_canh=True)
        elif it["loai"] == "tulieu":
            if gid not in tl_files:
                continue
            vid_ = it["_tl"]["kind"] == "video"
            for x, y in _cat_mc(a, b, vo, bam=True):
                het = _het_vo(y, vo)
                e = {"type": "broll", "daiId": gid, "src": tl_files[gid], "start": round(x, 3), "end": round(y if het else y + cdur * 0.5, 3),
                     "z": 10, "transition": chuyen, "exit": "fade" if het else "cut", "inDur": cdur}
                if vid_:  # đúng đoạn, đúng tốc độ, đã tắt tiếng
                    e.update(rate=1, kb=False, **{"from": round(max(0.0, x - a), 3)})
                else:
                    lia = it.get("lia") or random.Random(gid).choice(["vao", "ra", "trai", "phai"])
                    if lia in ("trai", "phai"):
                        e.update(cropS=1.12, panFrom=0.2 if lia == "phai" else 0.8, panTo=0.8 if lia == "phai" else 0.2)
                els.append(e)
            if it.get("chu"):
                els += chu_els(folder, it["chu"], a, b, pc, gid, tren_canh=True)
        elif it["loai"] in ("canh", "anh"):
            if gid not in files:
                continue
            for x, y in _cat_mc(a, b, vo, bam=True):
                het = _het_vo(y, vo)
                e = {"type": "broll", "daiId": gid, "src": files[gid].relative_to(folder).as_posix(), "start": round(x, 3),
                     "end": round(y if het else y + cdur * 0.5, 3), "z": 10, "transition": chuyen, "exit": "fade" if het else "cut", "inDur": cdur}
                if it["loai"] == "canh" and gid in xl:  # cảnh đã xử lý: đúng đoạn, đúng tốc độ
                    e.update(src=xl[gid], rate=1, kb=False, **{"from": round(max(0.0, x - a), 3)})
                elif it["loai"] == "canh":
                    c = chon_ds[gid]
                    e["rate"] = round(it["toc"], 3)
                    spare = c["dur"] - (y - x) * it["toc"]
                    e["from"] = round(max(0.0, min(spare - 0.3, c["dur"] * 0.15)), 2) if spare > 0.6 else 0
                    e["kb"] = False
                else:
                    lia = it.get("lia") or random.Random(gid).choice(["vao", "ra", "trai", "phai"])
                    if lia in ("trai", "phai"):
                        e.update(cropS=1.12, panFrom=0.2 if lia == "phai" else 0.8, panTo=0.8 if lia == "phai" else 0.2)
                els.append(e)
            if it.get("chu"):
                els += chu_els(folder, it["chu"], a, b, pc, gid, tren_canh=True)
        elif it["loai"] == "chu":
            if it.get("nen", "toi") == "toi":
                for x, y in _cat_mc(a, b, vo, bam=True) or [(a, b)]:
                    het = _het_vo(y, vo)
                    els.append({"type": "broll", "daiId": gid, "src": nen, "start": round(x, 3), "end": round(y if het else y + cdur * 0.5, 3), "z": 10,
                                "transition": chuyen, "exit": "fade" if het else "cut", "kb": True})
            els += chu_els(folder, it, a, b, pc, gid, tren_canh=it.get("nen") == "canh")
        elif it["loai"] == "mc":
            goc_, zb_ = str(it.get("goc") or "toan"), b
            if goc_ == "toan" and (it.get("chu") or {}).get("kieu") == "tu_khoa" and not any(
                    x_["loai"] == "mc" and x_.get("goc") == "lech" and x_["t"] <= a + 0.3 and x_["t"] + x_["dur"] >= b - 0.3 for x_ in items):
                goc_ = "lech"  # từ khoá cần nửa tường trống: không nằm trong 1 cảnh lệch nào -> tự mở góc lệch cho riêng nó
                zb_ = max(b, a + 10.0)  # giữ góc ≥ 10s cho đỡ chóng mặt (chữ vẫn theo đúng mốc dòng)
            g = _goc_may(goc_, pc)
            ben = g[3] if g else _goc_may("trung", pc)[3]
            if g:  # zoom video chính = đổi góc máy; "chuyen": "cat" (đổi góc tức thì) | "lia" (mặc định: máy trôi êm vào / ra)
                els.append({"type": "zoom", "daiId": gid, "start": round(a, 3), "end": round(zb_, 3),
                            "style": "punch" if it.get("chuyen") == "cat" else "smooth", "scale": g[0], "x": round(g[1], 3), "y": round(g[2], 3)})
            if it.get("chu"):
                ce_ = chu_els(folder, {**it["chu"], "_ben": it["chu"].get("ben") or ben}, a, b, pc, gid, tren_canh=False)
                if (it["chu"].get("kieu") or "trich") in ("ten", "tu_khoa") and not it["chu"].get("co_dinh"):
                    zl_ = (g[0], g[1], g[2]) if g else _zoom_luc(items, a + 0.6, pc)
                    ce_ = _dat_cho_trong(folder, ce_, a + 0.35, b - 0.25, zl_, gid)
                els += ce_
        elif it["loai"] == "canhai":
            cp_ = str(it.get("canh") or "")
            cp_ = cp_ if cp_.startswith(("canh/", "canh-ai/")) else "canh/" + cp_
            mau_ = ROOT / "canh-ai" / "mau-ngang" / cp_.split("/")[-1] / "index.html"
            if cp_.startswith("canh/") and not (folder / cp_ / "index.html").exists() and mau_.exists():  # mẫu dùng chung (ten-truyen, bai-hoc…)
                import canh_ai
                import shutil
                (folder / cp_).mkdir(parents=True, exist_ok=True)
                shutil.copy2(mau_, folder / cp_ / "index.html")
                canh_ai.sync_lib(folder / cp_)
            dt = {"_mau": pc.get("mau_chu") or pc.get("mau") or "#F3ECE0", "_nhan": pc.get("nhan") or "#C4502F",
                  "_font_td": pc.get("font_tieu_de") or pc.get("font_chu") or "Be Vietnam Pro", "_font_chu": pc.get("font_chu") or "Be Vietnam Pro",
                  "_font_trich": pc.get("font_trich") or pc.get("font_chu") or "Be Vietnam Pro", **(it.get("data") or {})}
            if it.get("tren_mc") and "ben" not in dt:
                dt["ben"] = _goc_may("trung", pc)[3]
            for x, y in ([(a, b)] if it.get("tren_mc") else (_cat_mc(a, b, vo) or [(a, b)])):  # tren_mc: thẻ tên truyện / bài học chồng lên MC
                e_ = {"type": "canhAI", "daiId": gid, "canh": cp_, "data": dt, "start": round(x, 3), "end": round(y, 3),
                      "w": int(it.get("w") or 1920), "h": int(it.get("h") or 1080), "z": 15, "fadeIn": 0.4, "fadeOut": 0.4}
                if it.get("tren_mc"):
                    e_["mcOk"] = True
                if it.get("sfx"):  # tiếng hiệu ứng lúc cảnh hiện (vd vao-truyen: "whoosh-manh")
                    e_.update(sfx=it["sfx"], sfxVolume=float(it.get("sfx_vol") or 0.7))
                if it.get("z"):
                    e_["z"] = int(it["z"])
                els.append(e_)
            for k_, x_ in enumerate(it.get("sfx2") or []):  # tiếng phụ trong cảnh: [{"ten": "impact", "luc": 1.6, "vol": 0.6}]
                t_ = round(a + float(x_.get("luc") or 0), 3)
                els.append({"type": "sfx", "daiId": gid, "start": t_, "end": round(t_ + 1.5, 3), "sfx": x_.get("ten") or "impact",
                            "sfxVolume": float(x_.get("vol") or 0.6)})
    # nối: cảnh sau phủ lên cảnh trước 1 chút để mờ chồng không lộ nền MC
    brs = sorted([e for e in els if e["type"] == "broll" and e["z"] == 10], key=lambda e: e["start"])
    for p_, q_ in zip(brs, brs[1:]):
        if 0 <= q_["start"] - p_["end"] < 0.25 and not _het_vo(p_["end"], vo):
            p_["end"] = round(q_["start"] + cdur, 3)
    plan_p = folder / "plan.json"
    plan = jload(plan_p, {}) or {}
    giu = [e for e in plan.get("elements") or [] if e and (not e.get("daiId") or e.get("locked"))]
    khoa = {e.get("daiId") for e in giu if e.get("daiId")}
    els = [e for e in els if e["daiId"] not in khoa]
    pd = pc.get("phu_de") or {}
    try:
        els += [e for e in mo_den(folder, plan) if e["daiId"] not in khoa]
    except Exception as e:  # noqa
        log(f"⚠ Không gắn được mờ đầu / cuối: {e}")
    # tiếng chuyển chương: CHỈ ở đầu mỗi chương (trừ chương mở đầu), nhẹ — người dùng chốt 16/12 không rải sfx khắp video
    for k, c in enumerate(chuong):
        if c["t"] < 5 or c.get("sfx") is False or f"ch{k + 1:02d}" in khoa:
            continue
        t_ = round(max(0.0, c["t"] - 0.3), 3)
        els.append({"type": "sfx", "daiId": f"ch{k + 1:02d}", "start": t_, "end": round(t_ + 1.6, 3), "sfx": c.get("sfx") or SFX_CHUONG,
                    "sfxVolume": max(0.15, min(0.6, float(c.get("sfx_vol") or 0.35)))})
    for k, a_ in enumerate(am_ds):
        if f"am{k + 1:02d}" in khoa or not a_.get("ten"):
            continue
        t_ = round(max(0.0, a_["t"]), 3)
        els.append({"type": "sfx", "daiId": f"am{k + 1:02d}", "start": t_, "end": round(t_ + max(1.0, float(a_.get("dur") or 3)), 3),
                    "sfx": a_["ten"], "sfxVolume": max(0.1, min(0.8, float(a_.get("vol") or 0.4)))})
    # nhạc nền theo chương (giữ nhạc người dùng tự đặt trong ✂ Chỉnh sửa — không có cờ "dai")
    m0 = plan.get("music") or {}
    if m0.get("src") and not m0.get("dai"):
        log(f"Nhạc nền: giữ bài bạn đã đặt ({m0['src']}) — muốn tool tự chọn theo chương thì xoá nhạc nền trong ✂ Chỉnh sửa rồi nhập lại.")
    else:
        try:
            src_n, cr_n = nhac_nen(folder, chuong, T, pc)
        except Exception as e:  # noqa
            src_n, cr_n = None, []
            log(f"⚠ Không làm được nhạc nền: {e}")
        if src_n:
            vol = max(0.03, min(0.06, float(pc.get("nhac_vol") or 0.04)))  # NHỎ (người dùng chốt 16/12: ~4% như "ke khieng quan tai"); giọng −16 LUFS, nhạc chuẩn −16 × 0,04 ≈ −44 LUFS
            plan["music"] = {"src": src_n, "volume": round(vol, 3), "from": 0, "dai": True}
            plan["musicDuck"] = {"lift": 1.4}  # khoảng lặng chỉ to lên nhẹ
        else:
            plan.pop("music", None)
    plan.update({"template": "review", "elements": giu + els, "cheMo": False, "shots": [], "transition": plan.get("transition", "cut"),
                 "cutFx": "none", "veNhanh": plan.get("veNhanh", True)})
    plan.setdefault("brandMark", False)  # logo tự chèn bắt cả video đi Chrome (rất chậm với video dài) — bật lại nếu cần
    br = (folder / "brief.txt").read_text(encoding="utf-8", errors="replace").lower() if (folder / "brief.txt").exists() else ""
    tat = any(k in br for k in ("không phụ đề", "tắt phụ đề", "bỏ phụ đề", "khong phu de", "tat phu de"))
    if not tat:  # phụ đề LUÔN BẬT (người dùng chốt 15/12) — chỉ tắt khi brief ghi "không phụ đề" / "tắt phụ đề"
        plan["captions"] = phu_de_trang(folder, int(pd.get("chu_moi_dong") or 9))
        plan["captionTop"] = int(pd.get("top") or 900)
        plan["captionSize"] = int(pd.get("co") or 46)
        plan["captionUpper"] = bool(pd.get("in_hoa", False))
        st = plan.setdefault("style", {})
        cap = st.setdefault("captions", {})
        cap.update({"preset": pd.get("kieu") or "minimal", "font": pd.get("font") or pc.get("font_chu") or "Be Vietnam Pro",
                    "color": pd.get("mau") or "#FFFFFF", "stroke": int(pd.get("vien") or 6), "strokeColor": "#000000"})
    else:
        plan["captions"] = False
    st = plan.setdefault("style", {})
    st.setdefault("text", {}).update({"font": pc.get("font_chu") or "Be Vietnam Pro"})
    plan["dai"] = {"phong_cach": pc.get("ten") or "", "nhap": time.strftime("%Y-%m-%d %H:%M")}
    jsave(plan_p, plan)
    kd = [c["kho"] for c in chon_ds.values() if c.get("kho")]
    if kd:
        dung_k = jload(KHO_DUNG, {}) or {}
        dung_k.update({k: time.time() for k in kd})
        jsave(KHO_DUNG, dung_k)
        log(f"Kho cảnh riêng: dùng {len(kd)} clip.")
    tien(folder, 0.9, "Làm bảng soát hình")
    trang = soat(folder)
    n_canh = sum(1 for i in items if i["loai"] in ("canh", "anh"))
    log(f"XONG nhập: {len(items)} dòng → {len(els)} khối ({len(files)}/{n_canh} cảnh có hình, {len(ve_jobs)} ảnh tranh hoá, {len(xl)} cảnh đã xử lý màu). "
        "plan.json đã ghi (khung 16:9).")
    for it in khong:
        log(f"⚠ {it['id']} [{_mmss(it['t'])}] không tìm được cảnh cho '{it.get('tu_khoa')}' (tk2 {it.get('tk2')}) → tạm kéo cảnh trước phủ; "
            "muốn cảnh riêng thì sửa từ khoá dòng đó trong bảng rồi nhập lại.")
    for x in loi_tai:
        log("⚠ tải lỗi " + x)
    if tl:
        ds_ = [x for x in tl if not x["tram"]]
        log(f"Tư liệu riêng: {len(tl_files)} khối · dùng {sum(1 for x in ds_ if x['ten'] in tl_dung)}/{len(ds_)} tư liệu"
            + (f" + {sum(1 for x in tl if x['tram'])} ảnh trám" if any(x["tram"] for x in tl) else ""))
    log(f"SOÁT HÌNH (bắt buộc): xem hết {', '.join(trang)} — cảnh lệch bối cảnh / lộ mặt / sai cảm xúc → ghi _work/dai/thay.txt rồi "
        "`python scripts/nho_may.py dai \"<folder>\" thay _work/dai/thay.txt`.")
    kiem(folder)


_NOI = {"và", "nhưng", "rồi", "thì", "là", "mà", "nên", "vì", "để", "khi", "nếu", "hay", "hoặc", "của", "cho", "với", "từ", "đến", "tới",
        "trong", "ngoài", "sau", "trước", "rằng", "chỉ", "cũng", "còn", "lại", "đã", "đang", "sẽ", "không", "chưa", "ai", "gì", "nào"}


_DINH_SAU = {"ra", "lại", "được", "thể", "xong", "nổi", "mất", "nghiệp", "nhau", "tai", "lên", "xuống"}  # chữ hay dính với chữ trước
_DINH_CAP = {("khu", "công"), ("bông", "tai"), ("có", "thể"), ("nhà", "nghỉ"), ("điện", "thoại"), ("xe", "máy"), ("tay", "ga"),
             ("công", "an"), ("chứng", "minh"), ("nhân", "dân"), ("giấy", "tờ"), ("cao", "su"), ("tạp", "hóa"), ("tạp", "hoá")}


def _chia_cum(ws: list, M: int) -> list:
    """chia 1 câu dài thành các trang ≤ M chữ, ngắt ở chỗ TỰ NHIÊN: sau dấu câu, trước chữ nối (và, nhưng, rồi…), ở chỗ người đọc
    ngừng hơi (khoảng lặng giữa 2 chữ) — KHÔNG ngắt giữa 2 tiếng của 1 từ ghép ("hạnh | phúc": khoảng lặng ≈ 0)."""
    if len(ws) <= M:
        return [ws]
    best, bi = -1e9, None
    for i in range(3, len(ws) - 2):  # mỗi bên ≥ 3 chữ
        gap = max(0.0, ws[i]["start"] - ws[i - 1]["end"])
        sc = min(gap, 0.6) * 12
        if re.search(r"[,;:—–\-…]$|[\"”»)]$", ws[i - 1]["w"]):
            sc += 6
        if re.sub(r"[^\wÀ-ỹ]", "", ws[i]["w"].lower()) in _NOI:
            sc += 2.5
        if gap < 0.04 and not re.search(r"[,;:…]$", ws[i - 1]["w"]):
            sc -= 4  # dính liền: rất có thể cùng 1 từ / cụm
        tr_, sa_ = re.sub(r"[^\wÀ-ỹ]", "", ws[i - 1]["w"].lower()), re.sub(r"[^\wÀ-ỹ]", "", ws[i]["w"].lower())
        if (tr_, sa_) in _DINH_CAP or (sa_ in _DINH_SAU and gap < 0.15) or (tr_ in ("số", "phòng") and sa_[:1].isdigit()):
            sc -= 9  # không tách từ ghép / động từ + bổ ngữ ("tìm | ra", "bông | tai", "số | 6")
        sc -= abs(i - len(ws) / 2) * (0.35 if len(ws) <= 2 * M else 0.12)  # ưu tiên chia đều
        if i > M or len(ws) - i > M * 2:
            sc -= 3
        if sc > best:
            best, bi = sc, i
    return _chia_cum(ws[:bi], M) + _chia_cum(ws[bi:], M)


def phu_de_trang(folder: Path, n=9):
    """phụ đề theo câu KỊCH BẢN (đúng chính tả). Ngắt theo CÂU / dấu câu / chỗ ngừng hơi, không bao giờ cắt ngang từ ghép
    (sửa 15/12: bản cũ cắt khi đủ n chữ -> "vui vẻ, hạnh" | "phúc"). Trang ≤ n + 3 chữ; câu ngắn liền nhau được ghép chung 1 trang."""
    words = [dict(w) for w in jload(folder / "_work" / "words.json", [])]
    for k in range(len(words) - 2):  # chữ cuối câu bị khớp giờ trễ, lọt ra sau chữ đầu câu kế ("vồ Chỉ vập.") -> đưa về đúng chỗ
        a_, b_, c_ = words[k], words[k + 1], words[k + 2]
        if (re.search(r"[.!?…]+[\"”»)]*$", c_["w"]) and c_["w"][:1].islower() and b_["w"][:1].isupper()
                and not re.search(r"[.!?…,:;\"”»)]$", a_["w"]) and c_["start"] - b_["start"] < 0.4):
            c_["start"], c_["end"] = a_["end"], max(a_["end"] + 0.12, min(c_["end"], b_["start"]))
            words[k + 1], words[k + 2] = c_, b_
    M = n + 3
    cau, cur = [], []
    for k, w in enumerate(words):
        cur.append({"w": w["w"], "start": w["start"], "end": w["end"], "keep": True})  # giữ chữ hoa / thường như kịch bản
        nxt = words[k + 1] if k + 1 < len(words) else None
        if not nxt or nxt["start"] - w["end"] > 0.6 or re.search(r"[.!?…]+[\"”»)]*$", w["w"]):
            cau.append(cur)
            cur = []
    pages = []
    for c in cau:
        for pg in _chia_cum(c, M):
            prev = pages[-1] if pages else None
            if prev and len(prev) + len(pg) <= n and len(pg) <= 4 and pg[0]["start"] - prev[-1]["end"] < 0.6 \
                    and re.search(r"[.!?…]+[\"”»)]*$", prev[-1]["w"]):  # câu rất ngắn ("Ừ.", "Lạnh ngắt.") ghép với câu trước
                prev.extend(pg)
            else:
                pages.append(pg)
    for a, b in zip(pages, pages[1:]):
        a[-1]["end"] = round(min(b[0]["start"], a[-1]["end"] + 0.6), 2)
    return pages


# ================================================================ SOÁT HÌNH bằng mắt (bảng ảnh có mã)
def _font(sz):
    from PIL import ImageFont
    try:
        return ImageFont.truetype(str(_ttf("Be Vietnam Pro", 700)), sz)
    except Exception:
        pass
    for p in list((ROOT / "public" / "fonts").glob("BeVietnamPro-Bold*")) + list((ROOT / "public" / "fonts").glob("*.ttf"))[:1] + \
            list((ROOT / "gui" / "editor" / "fonts").glob("*.ttf"))[:1]:
        try:
            return ImageFont.truetype(str(p), sz)
        except Exception:
            continue
    return ImageFont.load_default()


def _khung(folder: Path, src: Path, t: float, w=384, h=216):
    from PIL import Image
    import io
    if src.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
        im = Image.open(src).convert("RGB")
        im.thumbnail((w * 2, h * 2))
    else:
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.2f}", "-i", str(src), "-frames:v", "1", "-vf", f"scale={w}:-2",
                            "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
        if not r.stdout:
            return None
        im = Image.open(io.BytesIO(r.stdout)).convert("RGB")
    k = max(w / im.width, h / im.height)
    im = im.resize((max(w, round(im.width * k)), max(h, round(im.height * k))))
    l, t_ = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((l, t_, l + w, t_ + h))


def soat(folder: Path, chi=None, ten="trang"):
    """bảng ảnh: mỗi cảnh 1 ô (khung giữa đoạn dùng) + mã g### + mốc + cảnh mong muốn -> _work/dai/soat/<ten>-NN.jpg"""
    from PIL import Image, ImageDraw
    folder = Path(folder).resolve()
    plan = jload(folder / "plan.json", {})
    bang = {}
    cm0 = jload(folder / "_work" / "dai" / "chon.json", {}) or {}
    for e in plan.get("elements") or []:
        if e.get("daiId") in cm0 and e.get("type") == "broll" and e.get("z", 10) == 10:
            bang.setdefault(e["daiId"], e)
    ids = sorted(bang) if not chi else [i for i in chi if i in bang]
    od = folder / "_work" / "dai" / "soat"
    od.mkdir(parents=True, exist_ok=True)
    for f in od.glob(f"{ten}-*.jpg"):
        try:
            f.unlink()
        except Exception:
            pass
    chon_m = jload(folder / "_work" / "dai" / "chon.json", {})
    tw, th, cols, rows = 384, 216, 5, 5
    f1, f2 = _font(26), _font(19)

    def ve(i):
        e = bang[i]
        src = folder / e["src"]
        mid = float(e.get("from") or 0) + (e["end"] - e["start"]) * float(e.get("rate") or 1) / 2
        return i, _khung(folder, src, mid, tw, th)
    with cf.ThreadPoolExecutor(4) as ex:
        tiles = dict(ex.map(ve, ids))
    out = []
    per = cols * rows
    for pg in range(0, len(ids), per):
        part = ids[pg:pg + per]
        nr = (len(part) + cols - 1) // cols
        rh = th + 54
        sh = Image.new("RGB", (cols * tw + (cols - 1) * 6, nr * rh), "#111")
        d = ImageDraw.Draw(sh)
        for k, i in enumerate(part):
            x, y = (k % cols) * (tw + 6), (k // cols) * rh
            if tiles.get(i):
                sh.paste(tiles[i], (x, y))
            e = bang[i]
            cm = chon_m.get(i) or {}
            d.rectangle([x, y, x + 78, y + 32], fill="#000")
            d.text((x + 6, y + 2), i, fill="#FFD84D", font=f1)
            d.text((x + 4, y + th + 3), f"{_mmss(e['start'])} · {e['end'] - e['start']:.0f}s · {cm.get('canh') or cm.get('q') or ''}"[:36], fill="#eee", font=f2)
            d.text((x + 4, y + th + 27), f"[{cm.get('q') or ''}] {cm.get('tags') or ''}"[:40], fill="#999", font=f2)
        p = od / f"{ten}-{pg // per + 1:02d}.jpg"
        sh.save(p, quality=80)
        out.append(p.relative_to(folder).as_posix())
    return out


def ungvien(folder: Path, ids: list):
    """bảng ỨNG VIÊN để Claude chọn bằng mắt: mỗi dòng 1 mã, ≤ 8 ảnh xem trước đánh số -> _work/dai/soat/ungvien-NN.jpg;
    chọn bằng thay.txt: g012|3"""
    from PIL import Image, ImageDraw
    import io
    import stock
    folder = Path(folder).resolve()
    dd = folder / "_work" / "dai"
    uv = jload(dd / "ung-vien.json", {}) or {}
    cm = jload(dd / "chon.json", {}) or {}
    ids = [i for i in ids if uv.get(i)]
    if not ids:
        sys.exit("Không có ứng viên cho các mã này (chạy nhap trước).")
    tw, th, top = 300, 169, 40

    def anh(c):
        try:
            if c.get("kho"):
                return _khung(folder, Path(c["kho"]), 2.0, tw, th)
            im = Image.open(io.BytesIO(stock.fetch(c["thumb"]))).convert("RGB")
            k = max(tw / im.width, th / im.height)
            im = im.resize((max(tw, round(im.width * k)), max(th, round(im.height * k))))
            return im.crop(((im.width - tw) // 2, (im.height - th) // 2, (im.width - tw) // 2 + tw, (im.height - th) // 2 + th))
        except Exception:
            return None
    jobs = [(g, k, c) for g in ids for k, c in enumerate(uv[g][:8])]
    with cf.ThreadPoolExecutor(8) as ex:
        ims = dict(zip([(g, k) for g, k, _ in jobs], ex.map(lambda j: anh(j[2]), jobs)))
    f1, f2 = _font(24), _font(17)
    od = dd / "soat"
    od.mkdir(parents=True, exist_ok=True)
    out = []
    for pg in range(0, len(ids), 6):
        part = ids[pg:pg + 6]
        sh = Image.new("RGB", (8 * (tw + 6), len(part) * (th + top + 30)), "#111")
        d = ImageDraw.Draw(sh)
        for r_, g in enumerate(part):
            y = r_ * (th + top + 30)
            cu = cm.get(g) or {}
            d.text((6, y + 8), f"{g} · {cu.get('canh') or cu.get('tu_khoa') or ''}"[:90], fill="#FFD84D", font=f1)
            for k, c in enumerate(uv[g][:8]):
                x = k * (tw + 6)
                im = ims.get((g, k))
                if im:
                    sh.paste(im, (x, y + top))
                d.rectangle([x, y + top, x + 34, y + top + 30], fill="#000")
                d.text((x + 8, y + top + 3), str(k + 1), fill="#fff", font=f1)
                if c.get("id") == cu.get("cid"):
                    d.rectangle([x, y + top, x + tw - 1, y + top + th - 1], outline="#FFD84D", width=4)
                d.text((x + 4, y + top + th + 4), f"{c.get('dur') or 0:.0f}s · {c.get('tags') or ''}"[:34], fill="#999", font=f2)
        p_ = od / f"ungvien-{pg // 6 + 1:02d}.jpg"
        sh.save(p_, quality=80)
        out.append(p_.relative_to(folder).as_posix())
    log("Bảng ứng viên (khung vàng = đang dùng): " + ", ".join(out) + " → chọn: _work/dai/thay.txt dòng g012|3")
    return out


def thay(folder: Path, tep: str):
    """dòng: g012|{"tu_khoa":"…","tk2":[…]} (tìm lại) · g012|thu (ứng viên kế) · g012|bo (bỏ cảnh, kéo cảnh trước phủ)"""
    folder = Path(folder).resolve()
    dd = folder / "_work" / "dai"
    plan = jload(folder / "plan.json", {})
    chon_m = jload(dd / "chon.json", {})
    uv = jload(dd / "ung-vien.json", {})
    pc = jload(dd / "phong-cach.json", {})
    buon = "buồn" in json.dumps(pc, ensure_ascii=False)
    tp = (folder / tep) if not os.path.isabs(tep) else Path(tep)
    dung = {v["cid"] for v in chon_m.values()}
    doi = []
    tl_all = None
    for ln in tp.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#") or "|" not in ln:
            continue
        gid, lenh = ln.split("|", 1)
        gid = gid.strip()
        els = [e for e in plan.get("elements") or [] if e.get("daiId") == gid and e["type"] == "broll" and e.get("z", 10) == 10
               and "assets/dai/nen-" not in e.get("src", "")]
        if not els:
            log(f"⚠ không thấy {gid}")
            continue
        if any(e.get("locked") for e in els):
            log(f"⚠ {gid} đã khoá — bỏ qua")
            continue
        lenh = lenh.strip()
        cu = chon_m.get(gid) or {}
        if lenh.startswith("tl:"):  # g012|tl:<tên file hoặc #số> -> dùng tư liệu riêng của dự án cho chỗ này
            tl_all = tl_all or [_tl_meta(x) for x in tl_ds(folder)]
            x = tl_tim(tl_all, lenh[3:].strip())
            if not x:
                log(f"⚠ {gid}: không thấy tư liệu '{lenh[3:]}' (xem: video_dai.py tulieu)")
                continue
            a0, b0 = min(e["start"] for e in els), max(e["end"] for e in els)
            r_ = xu_ly_tl(folder, {gid: (x, 0.0, b0 - a0 + 0.6, 1.0)})
            if gid not in r_:
                continue
            for e in els:
                e["src"] = r_[gid]
                for k_ in ("cropS", "panFrom", "panTo", "rate", "from", "kb"):
                    e.pop(k_, None)
                if x["kind"] == "video":
                    e.update(rate=1, kb=False, **{"from": round(e["start"] - a0, 3)})
            chon_m[gid] = {"cid": "tl:" + x["ten"], "loai": "tulieu", "tu_khoa": None, "canh": f"TL #{x['so']} {x['ten']}",
                           "q": "trám" if x["tram"] else "tư liệu", "tags": x["note"][:40], "file": r_[gid], "tl": {"ten": x["ten"], "tu": 0.0, "toc": 1.0}}
            doi.append(gid)
            log(f"  {gid}: → tư liệu #{x['so']} {x['ten']}")
            continue
        if cu.get("loai") == "tulieu" and lenh != "bo":
            log(f"⚠ {gid} đang là tư liệu riêng — đổi bằng {gid}|tl:<tên file hoặc #số>, hoặc {gid}|bo")
            continue
        if lenh == "bo":  # bỏ cảnh: cảnh nền liền trước kéo dài phủ chỗ đó (không lộ MC / nền đen)
            for x in els:
                prev = max((e for e in plan["elements"] if e.get("type") == "broll" and e.get("z", 10) == 10 and e.get("daiId") != gid
                            and e["start"] < x["start"] and e["end"] >= x["start"] - 0.1), key=lambda e: e["start"], default=None)
                if prev:
                    prev["end"] = round(max(prev["end"], x["end"]), 3)
                    prev["exit"] = x.get("exit", prev.get("exit"))
            plan["elements"] = [e for e in plan["elements"] if e.get("daiId") != gid or e["type"] != "broll" or e.get("z", 10) != 10
                                or "assets/dai/nen-" in e.get("src", "")]
            log(f"  {gid}: bỏ, cảnh trước kéo dài phủ")
            continue
        loai = cu.get("loai") or ("anh" if Path(els[0]["src"]).suffix.lower() in (".jpg", ".png", ".jpeg", ".webp") else "canh")
        it = {"id": gid, "loai": loai, "dur": els[0]["end"] - els[0]["start"],
              "toc": float((cu.get("nen") or {}).get("toc") or els[0].get("rate") or 1), "tu_khoa": cu.get("tu_khoa")}
        chon_so = None
        if re.fullmatch(r"\d+", lenh):  # g012|3 = lấy ứng viên số 3 trong bảng ứng viên (lệnh ungvien)
            cs = [dict(c) for c in uv.get(gid) or []]
            k = int(lenh) - 1
            chon_so = cs[k] if 0 <= k < len(cs) else None
            if not chon_so:
                log(f"⚠ {gid}: không có ứng viên số {lenh}")
                continue
        elif lenh.startswith("{"):
            o = json.loads(lenh)
            it.update(o)
            cs = ung_vien(it, buon)
        else:  # "thu": ứng viên kế — tìm lại (đã lưu sẵn kết quả tìm, nhanh) để áp bộ lọc mới nhất
            cs = ung_vien({**it, "tk2": (jload(dd / "chon.json", {}).get(gid) or {}).get("tk2") or []}, buon) if it.get("tu_khoa") else []
            cs = cs or [c for c in uv.get(gid) or []]
            for c in cs:
                c.setdefault("q", cu.get("tu_khoa"))
        bo = {cu.get("cid")} | dung
        pick = chon_so or chon(it, cs, set(), bo)
        if not pick:
            log(f"⚠ {gid}: hết ứng viên — ghi từ khoá mới: {gid}|{{\"tu_khoa\":\"…\"}}")
            continue
        try:
            p = tai(folder, pick)
        except Exception as e:  # noqa
            log(f"⚠ {gid}: tải lỗi {e}")
            continue
        dung.add(pick["id"])
        src_moi = p.relative_to(folder).as_posix()
        xu = False
        if cu.get("ve") and loai == "anh":  # ảnh tranh hoá: lọc lại ảnh mới
            r_ = loc_anh(folder, {gid: (p, cu["ve"])})
            if gid in r_:
                src_moi = r_[gid].relative_to(folder).as_posix()
        if cu.get("nen") and loai == "canh":  # cảnh nền đã xử lý màu / mờ: làm lại với cảnh mới
            n_ = cu["nen"]
            need = n_["dur"] * n_["toc"] + 0.3
            tu = round(max(0.0, min(pick["dur"] - need, pick["dur"] * 0.15)), 2) if pick["dur"] > need + 0.3 else 0.0
            r_ = xu_ly_canh(folder, {gid: (p, tu, n_["dur"], n_["toc"], n_["muc"])}, pc)
            if gid in r_:
                src_moi, xu = r_[gid], True
        els_goc = [e for e in plan["elements"] if e.get("daiId") == gid and e["type"] == "broll" and e.get("z", 10) == 10]
        a0 = min((e["start"] for e in els_goc), default=0)
        for e in els_goc:
            e["src"] = src_moi
            if xu:
                e.update(rate=1, kb=False, **{"from": round(e["start"] - a0, 3)})
        for e in ([] if xu else els_goc):
            if loai == "canh":
                spare = pick["dur"] - (e["end"] - e["start"]) * float(e.get("rate") or 1)
                e["from"] = round(max(0.0, min(spare - 0.3, pick["dur"] * 0.15)), 2) if spare > 0.6 else 0
        chon_m[gid] = {"cid": pick["id"], "tu_khoa": it.get("tu_khoa"), "tk2": it.get("tk2") or cu.get("tk2") or [], "canh": it.get("canh") or cu.get("canh") or "", "loai": loai, "q": pick.get("q"), "tags": pick.get("tags"), "page": pick.get("page"),
                       "file": p.relative_to(folder).as_posix(), **{k: cu[k] for k in ("ve", "nen") if cu.get(k)}}
        uv[gid] = cs[:16]
        doi.append(gid)
    jsave(folder / "plan.json", plan)
    jsave(dd / "chon.json", chon_m)
    jsave(dd / "ung-vien.json", uv)
    n = len(list((dd / "soat").glob("vua-thay-*.jpg"))) if (dd / "soat").exists() else 0
    pages = soat(folder, [g for g in doi if g in {e.get("daiId") for e in plan["elements"]}], ten=f"vua-thay-{n + 1}") if doi else []
    tp.replace(tp.with_name(f"{tp.stem}.da-dung-{time.strftime('%H%M%S')}{tp.suffix}"))
    log(f"Đã thay {len(doi)} cảnh. Xem lại: {', '.join(pages) or '(không có)'}")
    kiem(folder)


# ================================================================ KIỂM TRA
def kiem(folder: Path):
    folder = Path(folder).resolve()
    dd = folder / "_work" / "dai"
    doan = jload(dd / "doan.json", [])
    plan = jload(folder / "plan.json", {})
    vo = _vo_khoang(doan)
    mc = [(d["s"], d["e"]) for d in doan if d["loai"] == "mc"]
    hinh = [e for e in plan.get("elements") or [] if not e.get("hidden") and (e["type"] == "broll" and e.get("z", 10) <= 12 or e["type"] == "canhAI")]
    bao = []
    for s, e in vo:
        cov = sorted((max(s, x["start"]), min(e, x["end"])) for x in hinh if x["start"] < e and x["end"] > s)
        cur = s
        for x, y in cov:
            if x - cur > 0.3:
                bao.append(f"TRỐNG {_mmss(cur)}–{_mmss(x)} ({x - cur:.1f}s) trong đoạn giọng đọc → lộ nền đen")
            cur = max(cur, y)
        if e - cur > 0.3:
            bao.append(f"TRỐNG {_mmss(cur)}–{_mmss(e)} ({e - cur:.1f}s) trong đoạn giọng đọc → lộ nền đen")
    for x in hinh:
        for s, e in mc:
            ov = min(x["end"], e) - max(x["start"], s)
            if ov > 0.6 and not x.get("mcOk"):
                bao.append(f"Cảnh {x.get('daiId')} đè MC {_mmss(max(x['start'], s))} ({ov:.1f}s)")
    thieu = [e.get("src") for e in plan.get("elements") or [] if e.get("src") and not (folder / e["src"]).exists()]
    for s in thieu[:10]:
        bao.append(f"Thiếu file {s}")
    long_ = [x for x in hinh if x["type"] == "broll" and x["end"] - x["start"] > 20]
    for x in long_[:6]:
        bao.append(f"Cảnh {x.get('daiId')} dài {x['end'] - x['start']:.0f}s (> 20s, dễ nhàm) ở {_mmss(x['start'])}")
    txt = [e for e in plan.get("elements") or [] if e["type"] == "text"]
    T = doan[-1]["e"] if doan else 0
    if T > 300 and len(txt) < T / 150:
        bao.append(f"Ít chữ trên màn hình ({len(txt)} khối / {T / 60:.0f} phút) — thêm câu trích / mốc / tên chương.")
    # tỉ lệ nguồn hình trong đoạn giọng đọc so với bộ minh hoạ
    pc = jload(dd / "phong-cach.json", {}) or {}
    BO = {"tam_ly": {"anh": (40, 55), "canh": (20, 35), "dohoa": (5, 20), "chu": (5, 15)},  # ảnh trước, video khi khớp (15/12)
          "vu_an": {"anh": (35, 55), "dohoa": (15, 35), "canh": (15, 30)},
          "lich_su": {"anh": (40, 70), "dohoa": (10, 30), "canh": (10, 35)}, "kien_thuc": {"dohoa": (30, 60), "canh": (20, 45), "chu": (5, 20)},
          "du_lich": {"anh": (30, 60), "canh": (30, 60), "dohoa": (5, 15)}}
    cm = jload(dd / "chon.json", {}) or {}

    def kieu(e):
        src = e.get("src", "")
        if e["type"] == "canhAI":
            return "dohoa"
        if "assets/dai/nen-" in src:
            return "chu"
        if "/dai/dh/" in src and e.get("daiId") not in cm:
            return "dohoa"
        return (cm.get(e.get("daiId")) or {}).get("loai") or "canh"
    tl, tong = {}, sum(e - s for s, e in vo) or 1
    for x in hinh:
        d_ = sum(max(0.0, min(x["end"], e) - max(x["start"], s)) for s, e in vo)
        tl[kieu(x)] = tl.get(kieu(x), 0) + d_
    tl_txt = " · ".join(f"{k} {v / tong * 100:.0f}%" for k, v in sorted(tl.items(), key=lambda kv: -kv[1]))
    log(f"Tỉ lệ hình trong đoạn giọng đọc: {tl_txt}" + (f" (bộ {pc.get('bo')})" if pc.get("bo") else ""))
    ds_tl = [x for x in tl_ds(folder) if not x["tram"]]
    if ds_tl:
        co_ = {(v.get("tl") or {}).get("ten") for g, v in cm.items() if v.get("loai") == "tulieu" and any(e.get("daiId") == g for e in hinh)}
        chua = [x for x in ds_tl if x["ten"] not in co_]
        log(f"Tư liệu riêng: dùng {len(ds_tl) - len(chua)}/{len(ds_tl)}")
        if chua:
            bao.append("Tư liệu riêng CHƯA dùng: " + ", ".join(f"#{x['so']} {x['ten']}" for x in chua[:12])
                       + " → đặt vào câu nhắc tới (dòng tulieu / thay g###|tl:<tên>) hoặc ghi lý do bỏ vào bao-cao.md")
    tl_bo = dict(tl)
    tl_bo["anh"] = tl_bo.get("anh", 0) + tl_bo.pop("tulieu", 0)
    kho_n = sum(1 for v in cm.values() if str(v.get("cid", "")).startswith("kho"))
    if kho_n:
        log(f"Cảnh từ kho riêng: {kho_n}/{len(cm)}")
    for k, (lo, hi) in (BO.get(pc.get("bo")) or {}).items():
        v = tl_bo.get(k, 0) / tong * 100
        if v < lo - 3 or v > hi + 5:
            bao.append(f"Bộ minh hoạ '{pc.get('bo')}': {k} chiếm {v:.0f}% (nên {lo}–{hi}%) — {'thêm' if v < lo else 'bớt'} dòng {k}")
    (dd / "kiem-tra.txt").write_text("\n".join(bao) or "Ổn: phủ kín đoạn giọng đọc, không đè MC, đủ file.", encoding="utf-8")
    if bao:
        log(f"KIỂM TRA: {len(bao)} mục cần xem (_work/dai/kiem-tra.txt):")
        for b in bao[:15]:
            log("  - " + b)
    else:
        log("KIỂM TRA: ổn — phủ kín đoạn giọng đọc, không đè MC, đủ file.")
    return bao


# ================================================================ XEM THỬ 1 ĐOẠN (dựng riêng đoạn [a, b] để duyệt nhanh, khỏi xuất cả video)
def xem(folder: Path, a: float, b: float):
    """-> dự án tạm cho-edit/_xem-<tên>: mạch chính cắt [a, b] + mọi khối trong đoạn (dời mốc) -> render ra final.mp4 của dự án tạm"""
    import shutil
    folder = Path(folder).resolve()
    out = folder.parent / f"_xem-{folder.name}"
    (out / "_work").mkdir(parents=True, exist_ok=True)
    src = folder / "_work" / "ghep.mp4"
    r = run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{a:.3f}", "-i", src, "-t", f"{b - a:.3f}", "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", out / "_work" / "ghep.mp4"])
    if r.returncode:
        sys.exit("Cắt đoạn lỗi: " + r.stderr[-300:])
    info = jload(folder / "_work" / "info.json", {})
    info.update(video="_work/ghep.mp4", durationSec=round(b - a, 3))
    jsave(out / "_work" / "info.json", info)
    words = [dict(w, start=round(w["start"] - a, 3), end=round(w["end"] - a, 3)) for w in jload(folder / "_work" / "words.json", []) if a <= w["start"] < b]
    jsave(out / "_work" / "words.json", words)
    (out / "_work" / "transcript.txt").write_text(" ".join(w["w"] for w in words), encoding="utf-8")
    jsave(out / "_work" / "cuts.json", [])
    plan = jload(folder / "plan.json", {})
    els = []
    for e in plan.get("elements") or []:
        s0, e0 = float(e.get("start", 0)), float(e.get("end", 0))
        if e0 <= a or s0 >= b:
            continue
        e = dict(e, start=round(max(s0, a) - a, 3), end=round(min(e0, b) - a, 3))
        if s0 < a and e.get("type") in ("broll", "canhAI", "pip"):
            e["from"] = round(float(e.get("from") or 0) + (a - s0) * float(e.get("rate") or e.get("speed") or 1), 3)
        els.append(e)
    plan["elements"] = els
    if isinstance(plan.get("captions"), list):
        plan["captions"] = [[dict(w, start=round(w["start"] - a, 3), end=round(w["end"] - a, 3)) for w in pg] for pg in plan["captions"]
                            if pg and a <= pg[0]["start"] < b]
    plan.pop("segments", None)
    plan.pop("markers", None)
    jsave(out / "plan.json", plan)
    for f in ("khung.json", "thuong-hieu.json"):
        if (folder / f).exists():
            shutil.copyfile(folder / f, out / f)
    for e in els:  # file của các khối: liên kết cứng (không tốn chỗ)
        for k in ("src", "fillSrc"):
            if e.get(k) and (folder / e[k]).exists():
                d = out / e[k]
                d.parent.mkdir(parents=True, exist_ok=True)
                if not d.exists():
                    try:
                        os.link(folder / e[k], d)
                    except Exception:
                        shutil.copyfile(folder / e[k], d)
        if e.get("type") == "canhAI" and e.get("canh") and (folder / e["canh"]).is_dir():
            shutil.copytree(folder / e["canh"], out / e["canh"], dirs_exist_ok=True)
    for f in ("assets/stock/_nguon.json",):
        if (folder / f).exists():
            (out / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(folder / f, out / f)
    log(f"Dự án xem thử: {out.name} ({b - a:.0f}s, {len(els)} khối) → xuất: python scripts/nho_may.py render \"{out}\"")
    return out


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    lenh, folder = sys.argv[1], Path(sys.argv[2]).resolve()
    if not folder.is_dir():
        alt = ROOT / "cho-edit" / sys.argv[2]
        folder = alt if alt.is_dir() else folder
    try:
        _chay(lenh, folder)
    except SystemExit as e:
        tien_xong(folder, not e.code)
        raise
    tien_xong(folder, True)


def _chay(lenh, folder):
    if lenh == "ghep":
        ghep(folder)
    elif lenh == "de":
        de(folder)
    elif lenh == "nhap":
        nhap(folder, sys.argv[3] if len(sys.argv) > 3 else "_work/dai/bang.txt")
    elif lenh == "thay":
        thay(folder, sys.argv[3] if len(sys.argv) > 3 else "_work/dai/thay.txt")
    elif lenh == "soat":
        log("Bảng soát: " + ", ".join(soat(folder)))
    elif lenh == "kiem":
        kiem(folder)
    elif lenh == "ungvien":  # video_dai.py ungvien "<folder>" g012,g015
        ungvien(folder, [x.strip() for x in sys.argv[3].split(",") if x.strip()])
    elif lenh == "xem":  # video_dai.py xem "<folder>" 650-702   (giây trên mạch chính)
        a, b = [float(x) for x in re.split(r"[-,]", sys.argv[3])]
        xem(folder, a, b)
    elif lenh == "tulieu":  # video_dai.py tulieu "<folder>" ["<thư mục tư liệu ngoài>" | bo]
        tulieu(folder, sys.argv[3] if len(sys.argv) > 3 else None)
    elif lenh == "khonhac":  # video_dai.py khonhac "<folder bất kỳ>" ["<thư mục kho nhạc>"]  (mặc định <tool>/kho-nhac)
        kho_nhac_tao(sys.argv[3] if len(sys.argv) > 3 else None)
    elif lenh == "kho":  # video_dai.py kho "<folder bất kỳ>" "<thư mục kho cảnh>"  (không có đường dẫn = xem kho hiện tại)
        if len(sys.argv) > 3:
            kho_tao(sys.argv[3])
        else:
            g = kho_goc()
            log(f"Kho cảnh: {g or '(chưa đặt — settings.json khoCanh)'}")
            for k, ten in CAM_XUC.items():
                log(f"  {k:12s} {ten}  ({len(_kho_ds(g, k)) if g else 0} clip)")
    else:
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
