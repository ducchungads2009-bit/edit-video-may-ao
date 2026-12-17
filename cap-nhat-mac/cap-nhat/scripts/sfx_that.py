"""(người phát triển) THAY THƯ VIỆN TIẾNG HIỆU ỨNG TỔNG HỢP BẰNG TIẾNG THẬT — bản ghi CC0 (Freesound qua Openverse:
dùng thương mại, không cần ghi nguồn).

  python scripts/sfx_that.py tim  [tên…]     tải ứng viên → _cache/sfx-that/<tên>/*.mp3 + cham.json (điểm từng file)
  python scripts/sfx_that.py lap  [tên…]     chọn 3 bản tốt nhất / tên → cắt lặng, vuốt, chuẩn âm lượng → public/sfx/<tên>.wav,
                                            <tên>~2.wav, <tên>~3.wav (biến thể — render tự xoay vòng để không lặp 1 tiếng)
                                            bản tổng hợp cũ giữ ở public/sfx/_tong-hop/; nguồn ghi ở public/sfx/_nguon.json
  python scripts/sfx_that.py nghe            trang nghe thử cũ ↔ mới: _cache/sfx-that/nghe-thu.html
  python scripts/sfx_that.py bo <tên> <số>   loại 1 file (theo số trong cham.json) rồi chạy lại lap <tên>
"""
import base64, hashlib, json, math, re, shutil, subprocess, sys, urllib.parse, urllib.request
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SFX = ROOT / "public" / "sfx"
CA = ROOT / "_cache" / "sfx-that"
SR = 48000
API = "https://api.openverse.org/v1/audio/"
CAM = re.compile(r"voice|vocal|speech|say|says|saying|word|talk|loop|music|song|melody|ambien|atmos|field|recording of|"
                 r"^LL-Q|breath|inhale|exhale|birds?|dog|cat\b|rain|crowd|people|kid|child|scream|moan|fart|burp|bodily|asmr|podcast|interview|"
                 r"compilation|pack|collection|several|multiple|various|\d+\s*(sounds|variations|takes)", re.I)

# tên: (truy vấn, giây ngắn nhất, dài nhất, kiểu)   kiểu: ngan (1 phát) | dai (kéo dài) | len (to dần) | chuoi (nhiều phát)
DS = {
    "whoosh": (["whoosh", "swoosh transition"], 0.3, 1.3, "ngan"),
    "whoosh-nhe": (["soft whoosh", "gentle air swish", "soft swish"], 0.4, 1.6, "ngan"),
    "whoosh-manh": (["fast whoosh", "hard swoosh", "whip whoosh"], 0.2, 0.9, "ngan"),
    "swoosh": (["swoosh", "swish"], 0.2, 0.8, "ngan"),
    "swipe": (["swipe", "short swish", "card swipe"], 0.08, 0.5, "ngan"),
    "riser": (["riser", "uplifter", "tension riser", "rising sweep"], 1.0, 4.5, "len"),
    "impact": (["cinematic impact", "trailer hit", "heavy impact"], 0.5, 5.5, "ngan"),
    "boom": (["cinematic boom", "sub boom", "deep boom"], 1.0, 6.0, "ngan"),
    "hit": (["punch hit", "drum hit", "short hit"], 0.1, 0.7, "ngan"),
    "pop": (["pop", "mouth pop", "cork pop"], 0.04, 0.35, "ngan"),
    "bubble": (["bubble pop", "bubble"], 0.1, 0.7, "ngan"),
    "click": (["ui click", "button click", "mouse click"], 0.02, 0.25, "ngan"),
    "tick": (["tick", "soft click", "tap"], 0.02, 0.25, "ngan"),
    "typing": (["keyboard typing", "typing"], 1.0, 3.0, "chuoi"),
    "boing": (["boing", "spring boing", "jaw harp boing"], 0.3, 1.3, "ngan"),
    "tada": (["tada", "fanfare short", "success fanfare"], 0.8, 3.0, "dai"),
    "ding": (["ding", "bell ding", "chime ding"], 0.3, 2.0, "ngan"),
    "bell": (["small bell", "service bell", "desk bell"], 0.4, 2.5, "ngan"),
    "notify": (["notification", "notification sound", "message notification"], 0.3, 1.5, "ngan"),
    "success": (["success", "positive chime", "achievement"], 0.4, 2.0, "ngan"),
    "cash": (["cash register", "cha ching", "cash register ka-ching"], 0.4, 2.0, "ngan"),
    "sparkle": (["sparkle", "magic shimmer", "glitter sparkle", "twinkle"], 0.5, 3.5, "dai"),
    "glitch": (["glitch", "digital glitch", "data glitch"], 0.2, 1.3, "ngan"),
    "camera": (["camera shutter", "shutter click"], 0.1, 0.7, "ngan"),
    "error": (["error buzz", "wrong buzzer", "error beep"], 0.2, 1.2, "ngan"),
    # MỚI
    "vo-kinh": (["glass shatter", "glass break", "breaking glass"], 0.6, 3.5, "ngan"),
    "bass-drop": (["bass drop", "sub drop", "808 drop"], 0.8, 3.5, "ngan"),
    "reverse": (["reverse cymbal", "reverse swell", "reverse crash"], 0.8, 3.5, "len"),
    "thud": (["thud", "heavy thud", "box thud"], 0.15, 1.0, "ngan"),
    "coin": (["coin", "coin drop", "coins"], 0.2, 1.5, "ngan"),
    # TIẾNG ĐỜI THƯỜNG cho truyện kể / video dài (16/12) — phần tử thứ 5 "rieng" = bỏ bộ lọc CAM (vd "dog", "breath", "rain" là chính tiếng cần)
    "go-cua": (["door knock", "knocking on wooden door", "knock knock door"], 0.6, 4.0, "chuoi"),
    "dong-cua": (["door close", "door shut", "wooden door closing"], 0.3, 2.5, "ngan"),
    "dong-ho": (["clock ticking", "wall clock tick tock", "ticking clock"], 3.0, 10.0, "chuoi"),
    "chuong-dien-thoai": (["phone ringing", "old telephone ring", "mobile phone ringtone"], 2.0, 8.0, "chuoi"),
    "cho-sua": (["dog barking distant", "dog bark night", "dog barking"], 1.0, 6.0, "chuoi", "rieng"),
    "tho-dai": (["sigh", "deep sigh", "tired sigh"], 0.6, 3.0, "ngan", "rieng"),
    "khoc-nu": (["woman crying", "woman sobbing", "female crying"], 3.0, 20.0, "dai", "rieng"),
    "coi-cuu-thuong": (["ambulance siren", "siren passing", "siren distant"], 3.0, 15.0, "dai"),
    "sam": (["thunder rumble", "distant thunder", "thunder clap"], 2.0, 10.0, "ngan", "rieng"),
    "xe-may": (["motorbike pass by", "scooter passing", "motorcycle passing by"], 2.0, 10.0, "dai"),
}
CAM2 = re.compile(r"music|song|melody|voice over|speech|podcast|interview|compilation|pack|collection|several|multiple|various|^LL-Q", re.I)
MOI = {  # mô tả cho sfx.json (tên mới)
    "vo-kinh": ("nhan-manh", "Vỡ kính", "chữ / khung vỡ vụn (blender chu-vo), phá vỡ định kiến, cú sốc"),
    "bass-drop": ("nhan-manh", "Bass rơi trầm", "ngay sau riser, lúc tiết lộ con số / cao trào, chuyển đoạn mạnh"),
    "reverse": ("chuyen-canh", "Dâng ngược (reverse cymbal)", "hút vào trước cú cắt / trước chữ lớn hiện, mềm hơn riser"),
    "thud": ("nhan-manh", "Đặt xuống chắc nịch", "khối / nhà / thẻ rơi xuống đất (blender nha-moc), dấu chấm câu"),
    "coin": ("thong-bao", "Đồng xu", "giảm giá, tiết kiệm, tiền lẻ, nhỏ hơn cash"),
    "go-cua": ("doi-thuong", "Gõ cửa", "có người đến, tin dữ gõ cửa — đặt đúng câu nhắc"),
    "dong-cua": ("doi-thuong", "Đóng cửa", "bỏ đi, cắt đứt, cánh cửa khép lại"),
    "dong-ho": ("doi-thuong", "Đồng hồ tích tắc", "chờ đợi, thời gian trôi, đêm dài"),
    "chuong-dien-thoai": ("doi-thuong", "Chuông điện thoại", "cuộc gọi lúc nửa đêm, tin báo"),
    "cho-sua": ("doi-thuong", "Chó sủa xa", "đêm ở làng quê, có người lạ"),
    "tho-dai": ("doi-thuong", "Thở dài", "mệt mỏi, buông xuôi"),
    "khoc-nu": ("doi-thuong", "Phụ nữ khóc", "đau buồn, mất mát — rất nhỏ, ít dùng"),
    "coi-cuu-thuong": ("doi-thuong", "Còi cứu thương", "tai nạn, bệnh viện"),
    "sam": ("doi-thuong", "Sấm", "biến cố, giông bão, khoảnh khắc nặng"),
    "xe-may": ("doi-thuong", "Xe máy chạy qua", "phố, ai đó đến / đi"),
}


def _get(url, raw=False, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": "nhamoi-ai-edit"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        b = r.read()
    return b if raw else json.loads(b.decode("utf-8"))


def _doc(p):
    """giải mã về mono float32 48k"""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


def _cham(x, lo, hi, kieu):
    """điểm 0–1: sạch (nền lặng), một phát gọn, không méo, đúng độ dài, đúng dáng"""
    if len(x) < SR * 0.02:
        return 0, {}
    pk = float(np.max(np.abs(x))) + 1e-9
    x = x / pk
    w = int(SR * 0.01)
    n = len(x) // w
    e = np.sqrt(np.mean(x[:n * w].reshape(n, w) ** 2, axis=1)) + 1e-6
    db = 20 * np.log10(e)
    on = np.where(db > -35)[0]
    if not len(on):
        return 0, {}
    a, b = on[0], on[-1]
    d_hd = (b - a + 1) * 0.01  # độ dài phần có tiếng
    nen = float(np.percentile(db, 10))  # nền
    clip = float(np.mean(np.abs(x) > 0.995))
    s = 1.0
    # độ dài
    if d_hd < lo * 0.6 or d_hd > hi * 1.6:
        s *= 0.25
    elif d_hd < lo or d_hd > hi:
        s *= 0.7
    # nền ồn
    s *= float(np.clip((-nen - 25) / 35, 0.1, 1))
    s *= 1 - min(0.8, clip * 40)
    seg = db[a:b + 1]
    if kieu == "ngan":  # 1 phát: đỉnh sớm, không có nhiều cụm cách xa nhau
        dinh = int(np.argmax(seg))
        s *= 1.0 if dinh * 0.01 < max(0.25, d_hd * 0.6) else 0.6
        cum = np.sum(np.diff((seg > np.max(seg) - 12).astype(int)) == 1)
        s *= 1.0 if cum <= 2 else (0.75 if cum <= 4 else 0.45)
    elif kieu == "len":  # to dần về cuối
        k = len(seg) // 3 or 1
        s *= 1.0 if np.mean(seg[-k:]) > np.mean(seg[:k]) + 6 else 0.4
    elif kieu == "chuoi":
        cum = np.sum(np.diff((seg > np.max(seg) - 15).astype(int)) == 1)
        s *= 1.0 if cum >= 5 else 0.5
    # độ sáng phổ (loại tiếng đục / rè quá)
    X = np.abs(np.fft.rfft(x[a * w:(b + 1) * w][: SR * 2] * 1.0))
    f = np.fft.rfftfreq(min(len(x[a * w:(b + 1) * w]), SR * 2), 1 / SR)
    tam = float(np.sum(f * X) / (np.sum(X) + 1e-9)) if len(X) else 0
    return round(s, 3), {"dai": round(d_hd, 2), "nen": round(nen, 1), "tam": round(tam), "clip": round(clip, 4)}


def tim(ten_ds):
    for ten in ten_ds:
        qs, lo, hi, kieu, *rieng = DS[ten]
        cam = CAM2 if rieng else CAM
        d = CA / ten
        d.mkdir(parents=True, exist_ok=True)
        seen, out = set(), []
        for q in qs:
            cq = d / f"_api_{re.sub(r'[^a-z0-9]+', '-', q)}.json"
            r = None
            if cq.exists():
                r = json.loads(cq.read_text(encoding="utf-8"))
            else:
                import time
                for lan in range(6):  # Openverse giới hạn tần suất khi không có khoá: chờ rồi thử lại
                    try:
                        r = _get(API + "?" + urllib.parse.urlencode({"q": q, "license": "cc0", "page_size": 20, "mature": "false"}))
                        cq.write_text(json.dumps(r), encoding="utf-8")
                        break
                    except Exception as ex:  # noqa
                        if "429" in str(ex):
                            time.sleep(20 * (lan + 1))
                            continue
                        print(f"  [!] {ten}: {q}: {ex}")
                        break
                time.sleep(4)
            if not r:
                continue
            for it in r.get("results", []):
                dur = (it.get("duration") or 0) / 1000
                if it["id"] in seen or (dur and (dur < lo * 0.5 or dur > hi * 3 + 2)):
                    continue
                if cam.search((it.get("title") or "") + " " + " ".join(t.get("name", "") for t in it.get("tags") or [])[:300]):
                    continue
                seen.add(it["id"])
                out.append(it)
        print(f"{ten}: {len(out)} ứng viên", flush=True)
        from concurrent.futures import ThreadPoolExecutor

        def mot(kit):
            k, it = kit
            fp = d / f"{k:02d}.mp3"
            if not fp.exists() or fp.stat().st_size < 500:
                try:
                    fp.write_bytes(_get(it["url"], raw=True, timeout=60))
                except Exception:
                    return None
            sc, info = _cham(_doc(fp), lo, hi, kieu)
            return {"so": k, "diem": sc, **info, "ten": it.get("title"), "tacgia": it.get("creator"), "nguon": it.get("foreign_landing_url"),
                    "url": it["url"], "giayphep": "CC0"}

        with ThreadPoolExecutor(8) as ex:
            cham = [c for c in ex.map(mot, enumerate(out[:18])) if c]
        cham.sort(key=lambda c: -c["diem"])
        (d / "cham.json").write_text(json.dumps(cham, ensure_ascii=False, indent=1), encoding="utf-8")
        for c in cham[:4]:
            print(f"   {c['so']:02d} {c['diem']:.2f} {c.get('dai')}s nền {c.get('nen')}dB  {c['ten'][:50]}")


def _xu_ly(src, dst, kieu, hi):
    """cắt lặng đầu (từ chỗ tiếng lên tới −30 dB so với đỉnh) / cuối (−50 dB), giới hạn độ dài, vuốt cuối;
    âm lượng: đỉnh −1 dBFS nhưng RMS phần có tiếng không quá −13 dBFS (tiếng ngắn đủ to, tiếng dài không lấn lời nói)"""
    x = _doc(src)
    pk = np.max(np.abs(x)) + 1e-9
    w = int(SR * 0.005)
    n = len(x) // w
    db = 20 * np.log10(np.sqrt(np.mean((x[:n * w] / pk).reshape(n, w) ** 2, axis=1)) + 1e-7)
    vao = np.where(db > -30)[0]
    het = np.where(db > -50)[0]
    a = max(0, vao[0] * w - int(SR * 0.012))
    b = min(len(x), (het[-1] + 1) * w + int(SR * 0.05))
    y = x[a:b].copy()
    mx = int(SR * hi * 1.15)
    if len(y) > mx:
        y = y[:mx]
    fo = min(len(y) // 3, int(SR * (0.3 if kieu != "ngan" else 0.1)))
    if fo > 0:
        y[-fo:] *= np.linspace(1, 0, fo) ** 2
    fi = int(SR * 0.003)
    y[:fi] *= np.linspace(0, 1, fi)
    p = float(np.max(np.abs(y))) + 1e-9
    m = int(SR * 0.05)
    k = max(1, len(y) // m)
    rms = float(np.max(np.sqrt(np.mean(y[:k * m].reshape(k, m) ** 2, axis=1)))) if len(y) >= m else float(np.sqrt(np.mean(y ** 2)))
    g = min(0.89 / p, (10 ** (-13 / 20)) / (rms + 1e-9))
    y *= g
    st = np.stack([y, y], axis=1)
    pcm = (np.clip(st, -1, 1) * 32767).astype("<i2").tobytes()
    import wave
    with wave.open(str(dst), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm)
    return round(len(y) / SR, 2)


def lap(ten_ds, so_bien=3):
    cu = SFX / "_tong-hop"
    cu.mkdir(exist_ok=True)
    lib = json.loads((SFX / "sfx.json").read_text(encoding="utf-8"))
    by = {e["name"]: e for e in lib}
    try:
        nguon = json.loads((SFX / "_nguon.json").read_text(encoding="utf-8"))
    except Exception:
        nguon = {}
    for ten in ten_ds:
        qs, lo, hi, kieu, *_ = DS[ten]
        cj = CA / ten / "cham.json"
        if not cj.exists():
            print(f"[!] {ten}: chưa tim")
            continue
        cham = [c for c in json.loads(cj.read_text(encoding="utf-8")) if c["diem"] >= 0.35 and not c.get("bo")]
        if not cham:
            print(f"[!] {ten}: không có ứng viên đủ tốt — giữ bản cũ")
            continue
        if (SFX / f"{ten}.wav").exists() and not (cu / f"{ten}.wav").exists():
            shutil.copy2(SFX / f"{ten}.wav", cu / f"{ten}.wav")
        ra = []
        for i, c in enumerate(cham[:so_bien]):
            dst = SFX / (f"{ten}.wav" if i == 0 else f"{ten}~{i + 1}.wav")
            dur = _xu_ly(CA / ten / f"{c['so']:02d}.mp3", dst, kieu, hi)
            ra.append(dst.stem)
            nguon[dst.stem] = {"ten": c["ten"], "tacgia": c["tacgia"], "nguon": c["nguon"], "giayphep": "CC0 1.0"}
            if i == 0:
                if ten in by:
                    by[ten]["dur"] = dur
                else:
                    cat, desc, use = MOI.get(ten, ("khac", ten, ""))
                    e = {"name": ten, "cat": cat, "desc": desc, "use": use, "dur": dur}
                    lib.append(e)
                    by[ten] = e
        by[ten]["bien"] = ra[1:]
        by[ten]["that"] = True
        print(f"✓ {ten}: {', '.join(ra)}")
    (SFX / "sfx.json").write_text(json.dumps(lib, ensure_ascii=False, indent=1), encoding="utf-8")
    (SFX / "_nguon.json").write_text(json.dumps(nguon, ensure_ascii=False, indent=1), encoding="utf-8")


def nghe():
    lib = json.loads((SFX / "sfx.json").read_text(encoding="utf-8"))

    def b64(p):
        if not p.exists():
            return ""
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-c:a", "libmp3lame", "-b:a", "96k", "-f", "mp3", "-"], capture_output=True)
        return "data:audio/mpeg;base64," + base64.b64encode(r.stdout).decode()

    rows = []
    for e in lib:
        n = e["name"]
        cu = b64(SFX / "_tong-hop" / f"{n}.wav")
        moi = [b64(SFX / f"{n}.wav")] + [b64(SFX / f"{v}.wav") for v in e.get("bien", [])]
        btn = lambda src, lb: f'<button onclick="play(this)" data-s="{src}">{lb}</button>' if src else ""
        rows.append(f"<tr><td><b>{n}</b><br><small>{e.get('desc','')} — {e.get('use','')}</small></td><td>{btn(cu, '▶ cũ')}</td>"
                    f"<td>{''.join(btn(s, f'▶ mới {i + 1}') for i, s in enumerate(moi))}</td></tr>")
    html = f"""<!doctype html><meta charset=utf-8><title>Nghe thử tiếng hiệu ứng</title>
<style>body{{font:15px system-ui;margin:24px;max-width:900px}}td{{padding:8px;border-bottom:1px solid #ddd;vertical-align:top}}
button{{margin:2px;padding:6px 10px;border-radius:8px;border:1px solid #bbb;background:#f6f6f6;cursor:pointer}}button.on{{background:#ffd76a}}</style>
<h2>Tiếng hiệu ứng: cũ (tổng hợp) ↔ mới (bản ghi thật CC0)</h2>
<p>Mỗi tên có tới 3 biến thể — khi xuất video, tool tự xoay vòng để không lặp một tiếng.</p>
<table>{''.join(rows)}</table>
<script>let a=new Audio();function play(b){{document.querySelectorAll('button').forEach(x=>x.classList.remove('on'));b.classList.add('on');a.pause();a=new Audio(b.dataset.s);a.play();}}</script>"""
    out = CA / "nghe-thu.html"
    out.write_text(html, encoding="utf-8")
    print(out)


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    ds = a[1:] or list(DS)
    if a[0] == "tim":
        return tim(ds)
    if a[0] == "lap":
        return lap(ds)
    if a[0] == "nghe":
        return nghe()
    if a[0] == "bo" and len(a) == 3:
        cj = CA / a[1] / "cham.json"
        c = json.loads(cj.read_text(encoding="utf-8"))
        for x in c:
            if x["so"] == int(a[2]):
                x["bo"] = True
        cj.write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")
        return lap([a[1]])
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main() or 0)
