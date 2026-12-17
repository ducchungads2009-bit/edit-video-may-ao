#!/usr/bin/env python3
"""VẼ NHANH bằng fframes (Rust + Skia GPU) — thay Chrome cho các khúc chỉ có CHỮ + ZOOM.

Bộ dựng nhanh (dung_nhanh.py) chia video thành khúc thường (ffmpeg) và khúc đồ hoạ (Chrome/Remotion).
Khúc đồ hoạ nào chỉ có khối chữ (type text, các look plain/clean/outline/shadow/solid/neon/highlight)
và zoom video chính thì đi đường này: ffmpeg cắt nền như khúc thường -> nhamoi-ve phóng nền + vẽ chữ -> mã hoá.
Bố cục + chuyển động tính ở đây, chép từ remotion/src/Styled.tsx, style.ts, EditPlan.tsx (useZoomFx, FxWrap) — sửa
bên đó thì sửa cả bên này. Khối / thông số chưa hỗ trợ -> khúc đó vẫn dựng bằng Chrome như cũ.

Tắt: settings.json "veNhanh": false hoặc NHM_VE=0.   Chương trình vẽ: _cache/fframes/src/target/release/nhamoi-ve
  python scripts/ve_nhanh.py cai    dịch chương trình vẽ (cần Rust trong _cache/rust — scripts/fframes_thu.py cai)
  python scripts/ve_nhanh.py may    có dùng được không
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
FPS = 30
W, H = 1080, 1920
SRC = ROOT / "_cache" / "fframes" / "src"
BIN = SRC / "target" / "release" / ("nhamoi-ve.exe" if os.name == "nt" else "nhamoi-ve")
RUST = ROOT / "_cache" / "rust"
DEFAULT_FONT = "Be Vietnam Pro"
SAFE_TOP = 300
TOP_ANCHOR = {"text", "chip", "phrase", "counter", "tabs", "tiles", "note", "chart", "checklist", "rangeCard", "pip", "priceHook",
              "bigQuestion", "scene", "bubble", "cta", "theNha"}
LOOKS = {"plain", "clean", "outline", "shadow", "solid", "neon", "highlight"}
ANIM_OK = {"pop", "bounce", "fade", "up", "down", "left", "right", "blur", "zoomOut", "spin", "drop", "none", "type", "words",
           "rise", "stagger", "wave", "spoken"}
KINETIC = {"rise", "stagger", "wave", "spoken"}
OUT_OK = {"none", "fade", "pop", "up", "down", "left", "right", "blur", "zoom", "spin"}
NO_VISUAL = {"audio", "sfx", "zoom"}


def co_may():
    """(dùng được?, lý do)"""
    if os.environ.get("NHM_VE") == "0":
        return False, "NHM_VE=0"
    try:
        st = json.loads((ROOT / "settings.json").read_text(encoding="utf-8"))
        if st.get("veNhanh") is False:
            return False, "đã tắt trong cài đặt (veNhanh)"
    except Exception:  # noqa
        pass
    if not BIN.exists():
        return False, "chưa có chương trình vẽ (python scripts/ve_nhanh.py cai)"
    return True, None


# ---------------------------------------------------------------- toán chuyển động (y như Remotion)
_SP = {}


def spring(frame, damping=10.0, stiffness=100.0, mass=1.0, fps=FPS):
    """remotion spring() từ 0 tới 1 (cùng công thức + bước tích phân từng khung)"""
    frame = max(0.0, float(frame))
    key = (frame, damping, stiffness, mass, fps)
    if key in _SP:
        return _SP[key]
    cur, vel, last = 0.0, 0.0, 0.0
    c, m, k = damping, mass, stiffness
    zeta = c / (2 * math.sqrt(k * m))
    w0 = math.sqrt(k / m)
    w1 = w0 * math.sqrt(1 - zeta ** 2) if zeta < 1 else 0.0

    def adv(cur, vel, last, now):
        dt = min(now - last, 64.0) / 1000.0
        v0, x0 = -vel, 1.0 - cur
        if zeta < 1:
            s1, c1 = math.sin(w1 * dt), math.cos(w1 * dt)
            env = math.exp(-zeta * w0 * dt)
            fr = env * (s1 * ((v0 + zeta * w0 * x0) / w1) + x0 * c1)
            pos = 1.0 - fr
            v = zeta * w0 * fr - env * (c1 * (v0 + zeta * w0 * x0) - w1 * x0 * s1)
        else:
            env = math.exp(-w0 * dt)
            pos = 1.0 - env * (x0 + (v0 + w0 * x0) * dt)
            v = env * (v0 * (dt * w0 - 1) + dt * x0 * w0 * w0)
        return pos, v, now
    for f in range(0, int(math.floor(frame)) + 1):
        cur, vel, last = adv(cur, vel, last, f / fps * 1000.0)
    rest = frame % 1
    if rest > 0:
        cur, vel, last = adv(cur, vel, last, frame / fps * 1000.0)
    _SP[key] = cur
    return cur


def interp(x, xs, ys, clamp=True):
    if x <= xs[0]:
        if clamp:
            return ys[0]
        i = 0
    elif x >= xs[-1]:
        if clamp:
            return ys[-1]
        i = len(xs) - 2
    else:
        i = max(j for j in range(len(xs) - 1) if xs[j] <= x)
    a, b = xs[i], xs[i + 1]
    t = (x - a) / (b - a) if b != a else 0
    return ys[i] + (ys[i + 1] - ys[i]) * t


def ease3(x):
    return 0 if x <= 0 else 1 if x >= 1 else (4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2)


EASES = {"spring": (14, 160), "smooth": (200, 90), "snappy": (22, 320), "bouncy": (8, 190), "elastic": (5, 140)}


def anim_core(anim, out, f0, dur, inF=None, outF=None, ease=None):
    """style.ts animCore -> tx, ty, sc, op, blur, rot"""
    ki = 8 / inF if inF and inF > 0 else 1
    f = f0 * ki
    oF = max(1, min(dur - 1, outF if outF and outF > 0 else 7))
    lin = interp(f, [0, 8], [0, 1])
    cfg = EASES.get(ease or "", EASES["spring"])
    inn = lin if ease == "linear" else spring(f, *cfg)
    bnc = lin if ease == "linear" else spring(f, *(cfg if ease and ease in EASES else (7, 180)))
    o = interp(f0, [dur - oF, dur], [1, 0])
    tx = ty = blur = rot = 0.0
    sc = op = 1.0
    if anim == "pop":
        sc, op = 0.6 + 0.4 * inn, interp(f, [0, 4], [0, 1])
    elif anim == "bounce":
        sc = bnc
    elif anim == "fade":
        op = lin
    elif anim == "up":
        ty, op = (1 - inn) * 90, lin
    elif anim == "down":
        ty, op = -(1 - inn) * 90, lin
    elif anim == "left":
        tx, op = (1 - inn) * 160, lin
    elif anim == "right":
        tx, op = -(1 - inn) * 160, lin
    elif anim == "blur":
        blur, op, sc = (1 - lin) * 22, lin, 1.08 - 0.08 * lin
    elif anim == "zoomOut":
        sc, op = 1.8 - 0.8 * inn, lin
    elif anim == "spin":
        rot, sc, op = -(1 - inn) * 180, inn, lin
    elif anim == "drop":
        ty, op = -(1 - bnc) * 260, lin
    if out != "none" and o < 1:
        k = 1 - o
        op *= o
        if out == "pop":
            sc *= 1 - 0.4 * k
        elif out == "up":
            ty -= 70 * k
        elif out == "down":
            ty += 70 * k
        elif out == "left":
            tx -= 160 * k
        elif out == "right":
            tx += 160 * k
        elif out == "blur":
            blur += 20 * k
        elif out == "zoom":
            sc *= 1 + 0.6 * k
        elif out == "spin":
            rot += 180 * k
            sc *= 1 - 0.7 * k
    return tx, ty, sc, op, blur, rot


def zoom_at(zooms, f, soft):
    """EditPlan.tsx useZoomFx -> (k, ox, oy, tx, ty) — ox/oy theo px"""
    k, ox, oy, tx, ty = 1.0, 0.5, 0.4, 0.0, 0.0
    for z in zooms:
        a, b = z["start"] * FPS, z["end"] * FPS
        if f < a - 1 or f > b + 1:
            continue
        s = max(1.01, z.get("scale") or (1.08 if z.get("style") == "shake" else 1.2))
        d, t = max(1, b - a), f - a
        outR = min(6, d / 3)
        m = 0.0
        st = "smooth" if soft else (z.get("style") or "punch")
        if st == "smooth":
            ai, ao = min(FPS * 1.0, d * 0.4), min(FPS * 1.2, d * 0.45)
            m = ease3(t / ai) if t < ai else (1 - ease3((t - (d - ao)) / ao) if t > d - ao else 1)
        elif st == "punch":
            m = interp(t, [0, 3, d - outR, d], [0, 1, 1, 0])
        elif st == "in":
            m = ease3(t / max(1, d - outR)) if t < d - outR else interp(t, [d - outR, d], [1, 0])
        elif st == "out":
            m = interp(t, [0, 3], [0, 1], clamp=False) if t < 3 else 1 - ease3((t - 3) / max(1, d - 3))
        elif st == "pulse":
            m = math.sin(math.pi * min(1, max(0, t / d)))
        elif st == "shake":
            m = interp(t, [0, 2, d - 3, d], [0, 1, 1, 0])
            amp = 14 * m * max(0.2, 1 - t / d)
            tx += math.sin(t * 2.9) * amp
            ty += math.cos(t * 3.7) * amp * 0.7
        if m > 0:
            k *= 1 + (s - 1) * m
            ox, oy = z.get("x", 0.5) if z.get("x") is not None else 0.5, z.get("y", 0.4) if z.get("y") is not None else 0.4
    return k, ox * W, oy * H, tx, ty


# ---------------------------------------------------------------- ma trận 2D [a b c d e f]
def mm(*ms):
    r = [1, 0, 0, 1, 0, 0]
    for m in ms:
        a, b, c, d, e, f = r
        A, B, C, D, E, F = m
        r = [a * A + c * B, b * A + d * B, a * C + c * D, b * C + d * D, a * E + c * F + e, b * E + d * F + f]
    return r


def T(x, y):
    return [1, 0, 0, 1, x, y]


def S(s, s2=None):
    return [s, 0, 0, s if s2 is None else s2, 0, 0]


def R(deg):
    r = math.radians(deg)
    return [math.cos(r), math.sin(r), -math.sin(r), math.cos(r), 0, 0]


def about(cx, cy, *ms):
    return mm(T(cx, cy), *ms, T(-cx, -cy))


def r4(m):
    return [round(v, 4) for v in m]


# ---------------------------------------------------------------- màu
NAMED = {"white": "#ffffff", "black": "#000000", "red": "#ff0000", "yellow": "#ffff00", "gold": "#ffd700", "orange": "#ffa500",
         "transparent": "#000000"}


def color(c):
    """-> (#rrggbb, alpha) hoặc None nếu không hiểu"""
    if not isinstance(c, str):
        return None
    s = c.strip().lower()
    if s == "transparent":
        return "#000000", 0.0
    if s in NAMED:
        return NAMED[s], 1.0
    m = re.fullmatch(r"#([0-9a-f]{3,8})", s)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(ch * 2 for ch in h)
        if len(h) == 6:
            return "#" + h, 1.0
        if len(h) == 8:
            return "#" + h[:6], int(h[6:], 16) / 255
        return None
    m = re.fullmatch(r"rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*(?:,\s*([\d.]+%?)\s*)?\)", s)
    if m:
        r, g, b = (max(0, min(255, round(float(x)))) for x in m.groups()[:3])
        a = m.group(4)
        al = 1.0 if a is None else (float(a[:-1]) / 100 if a.endswith("%") else float(a))
        return f"#{r:02x}{g:02x}{b:02x}", max(0.0, min(1.0, al))
    return None


# ---------------------------------------------------------------- font
_FONTS = None


def fonts_list():
    global _FONTS
    if _FONTS is None:
        try:
            _FONTS = json.loads((ROOT / "remotion" / "fonts.json").read_text(encoding="utf-8"))
        except Exception:  # noqa
            _FONTS = []
    return _FONTS


def font_info(name):
    for f in fonts_list():
        if name and (f["family"].lower() == str(name).lower() or f["id"] == str(name).lower()):
            return f
    return None


def font_weight(name, want):
    f = font_info(name)
    ws = f["weights"] if f else [400, 700, 900]
    return min(ws, key=lambda b: (abs(b - want), ws.index(b)))


class Fonts:
    """(họ, độ đậm, nghiêng) -> file .ttf (assets-chung/font-ttf, tải bằng font_moi) + đo chữ bằng PIL"""

    def __init__(self):
        self.files = {}   # key -> (path, family trong file, weight, italic)
        self.pil = {}

    def get(self, family, weight, italic):
        key = (family, weight, italic)
        if key in self.files:
            return self.files[key]
        import font_moi
        p = Path(font_moi.ttf(family, weight, italic))
        from fontTools.ttLib import TTFont
        tf = TTFont(str(p), lazy=True)
        nm = tf["name"]
        fam = (nm.getDebugName(16) or nm.getDebugName(1) or family).strip()  # fontdb nhận họ "typographic" (ID16) trước
        wcls = tf["OS/2"].usWeightClass if "OS/2" in tf else weight
        it = bool(tf["head"].macStyle & 2) if "head" in tf else italic
        tf.close()
        self.files[key] = (p, fam, wcls, it)
        return self.files[key]

    def font(self, key, size):
        k2 = (key, round(size * 4) / 4)
        if k2 not in self.pil:
            from PIL import ImageFont
            p = self.get(*key)[0]
            try:
                lay = ImageFont.Layout.RAQM if _raqm() else ImageFont.Layout.BASIC
                self.pil[k2] = ImageFont.truetype(str(p), k2[1], layout_engine=lay)
            except Exception:  # noqa
                self.pil[k2] = ImageFont.truetype(str(p), max(1, int(round(k2[1]))))
        return self.pil[k2]

    def width(self, key, size, s, ls=0.0):
        if not s:
            return 0.0
        return self.font(key, size).getlength(s) + ls * len(s)

    def metrics(self, key, size):
        a, d = self.font(key, size).getmetrics()
        return float(a), float(d)


_RQ = None


def _raqm():
    global _RQ
    if _RQ is None:
        try:
            from PIL import features
            _RQ = bool(features.check("raqm"))
        except Exception:  # noqa
            _RQ = False
    return _RQ


# ---------------------------------------------------------------- khối chữ
def split_hl(text, hl):
    lst = [h for h in (hl if isinstance(hl, list) else [hl] if hl else []) if h]
    if not lst:
        return [(text, False)]
    rx = re.compile("(" + "|".join(re.escape(h) for h in lst) + ")", re.I)
    out = []
    for t in rx.split(text):
        if t:
            out.append((t, any(h.lower() == t.lower() for h in lst)))
    return out


def shadows(kind, color_):
    if kind == "none":
        return []
    if kind == "hard":
        c = color(color_) or ("#000000", 0.55)
        return [{"dx": 6, "dy": 7, "b": 0, "c": c[0], "o": c[1]}]
    if kind == "glow":
        c = color(color_) or ("#000000", 0.55)
        return [{"dx": 0, "dy": 0, "b": 9, "c": c[0], "o": c[1]}, {"dx": 0, "dy": 0, "b": 21, "c": c[0], "o": c[1]}]
    return [{"dx": 0, "dy": 8, "b": 12, "c": "#000000", "o": 0.55}]


def text_why(e, st):
    """lý do khối chữ này CHƯA vẽ được bằng fframes (None = được)"""
    d = st.get("text") or {}
    look = e.get("look") or d.get("look") or "plain"
    if look not in LOOKS:
        return f"look {look}"
    anim = e.get("anim") or d.get("anim") or "pop"
    if anim not in ANIM_OK:
        return f"kiểu hiện {anim}"
    out = e.get("out") or d.get("out") or "fade"
    if out not in OUT_OK:
        return f"kiểu ẩn {out}"
    for k in ("curve", "grad", "fillSrc", "count", "kf", "follow", "trackPts", "mask", "view", "credit", "behind", "_light"):
        if e.get(k):
            return k
    if e.get("light") or d.get("light"):
        return "lớp ánh sáng"
    if (e.get("blend") or "normal") != "normal":
        return "blend"
    if e.get("mblur") or d.get("mblur") or (st.get("motion") or {}).get("mblur"):
        return "mblur"
    hs = e.get("hlStyle") or d.get("hlStyle") or "color"
    if e.get("hl") and hs != "color":
        return f"hlStyle {hs}"
    if isinstance(e.get("z"), (int, float)) and e["z"] < 0:
        return "z âm"
    for k in ("color", "bg", "strokeColor", "hlColor"):
        v = e.get(k) or d.get(k)
        if v and not color(v):
            return f"màu {v}"
    if not isinstance(e.get("text"), str):
        return "không có chữ"
    return None


class TextEl:
    def __init__(self, e, props, fonts: Fonts):
        st = props.get("style") or {}
        d = st.get("text") or {}
        t = props.get("theme") or {}
        self.e = e
        self.from_ = round(e["start"] * FPS)
        self.dur = max(1, round((e["end"] - e["start"]) * FPS))
        look = self.look = e.get("look") or d.get("look") or "plain"
        g = lambda k, dv=None: e.get(k) if e.get(k) is not None else (d.get(k) if d.get(k) is not None else dv)  # noqa
        size = float(g("size", 80))
        font = e.get("font") or st.get("heading") or st.get("font")
        fi = font_info(font)
        self.family = fi["family"] if fi else DEFAULT_FONT
        self.weight = font_weight(self.family, g("weight", 900))
        self.italic = bool(e.get("italic"))
        self.color = e.get("color") or d.get("color") or "white"
        self.bg = e.get("bg") or d.get("bg") or t.get("mid") or "#2070B8"
        self.sc = e.get("strokeColor") or d.get("strokeColor") or ("#000" if look == "outline" else t.get("dark") or "#0B3570")
        self.stroke = float(g("stroke", round(size / 5) if look == "outline" else round(size / 7) if look == "plain" else 0))
        self.shadow = e.get("shadow") or d.get("shadow") or ("none" if look in ("outline", "solid", "highlight") else "glow" if look == "neon" else "hard" if look == "shadow" else "soft")
        self.anim = e.get("anim") or d.get("anim") or "pop"
        self.out = e.get("out") or d.get("out") or "fade"
        upper = bool(g("upper", False))
        self.hlColor = e.get("hlColor") or d.get("hlColor") or t.get("gold1") or "#FFEFB0"
        self.radius = float(g("radius", 18))
        text = unicodedata.normalize("NFC", e["text"])
        self.text = text.upper() if upper else text
        hl = e.get("hl")
        if upper and hl:
            hl = [s.upper() for s in (hl if isinstance(hl, list) else [hl])]
        self.hl = hl
        self.hlc = {(k.upper() if upper else k): v for k, v in (e.get("hlColors") or {}).items()}
        self.ease = e.get("ease") or d.get("ease") or (st.get("motion") or {}).get("ease")
        inD, outD = g("inDur"), g("outDur")
        self.inF = inD * FPS if inD else None
        self.outF = outD * FPS if outD else None
        self.ls = float(g("spacing", 0) or 0)
        self.align = e.get("align") or (st.get("layout") or {}).get("align") or "center"
        self.mx = 60 if self.align == "center" else max(24, min(240, (st.get("layout") or {}).get("marginX") or 60))
        self.w = float(e.get("width") or 960)
        self.x = e.get("x")
        self.y = float(e.get("y") if e.get("y") is not None else 700)
        self.rotate = float(e.get("rotate") or 0)
        self.lh = 1.4 if look == "highlight" else 1.35 if upper and "\n" in self.text else 1.28 if upper else 1.18
        self.fx = {"dx": e.get("dx") or 0, "dy": e.get("dy") or 0, "sc": e.get("sc") if (e.get("sc") or 0) > 0 else 1,
                   "rot": e.get("rot") or 0, "op": e.get("op") if e.get("op") is not None else 1}
        self.org = e.get("org") or [540, 960]
        self.fonts = fonts
        self.key = (self.family, self.weight, self.italic)
        fonts.get(*self.key)
        self.size = size
        if e.get("autofit") and e.get("width"):
            self.size = self._autofit(size)
        self._cache = {}

    def _pads(self, size):
        if self.look == "solid":
            return round(size * 0.18), round(size * 0.12), round(size * 0.45)
        return round(size * 0.12), 0, 0

    def _autofit(self, size):
        padX = size * 0.9 if self.look == "solid" else 24
        avail = self.w - padX
        maxL = self.e.get("maxLines") or (3 if len(self.text.split()) > 6 else 2)

        def lines_at(px):
            n = 0
            for para in self.text.split("\n"):
                cur = ""
                n += 1
                for wd in para.split():
                    nx = cur + " " + wd if cur else wd
                    if self.fonts.width(self.key, px, nx, self.ls) > avail and cur:
                        n += 1
                        cur = wd
                    else:
                        cur = nx
                    if self.fonts.width(self.key, px, wd, self.ls) > avail:
                        return 99
            return n
        lo, hi = round(size * 0.3), int(size)
        if lines_at(hi) > maxL:
            while hi - lo > 1:
                mid = (lo + hi) >> 1
                if lines_at(mid) <= maxL:
                    lo = mid
                else:
                    hi = mid
            return float(lo)
        return size

    def _col(self, seg_t, is_hl):
        if not is_hl:
            return self.color
        for k, v in self.hlc.items():
            if k == seg_t or k.lower() == seg_t.lower():
                return v
        return self.hlColor

    def layout(self, text):
        """-> dict: box (x,y,w,h), lines [(y_top, x0, lw, [word: (x, [(text, color)])])]"""
        if text in self._cache:
            return self._cache[text]
        size, ls, key = self.size, self.ls, self.key
        pt, pb, ph = self._pads(size)
        cont = self.w if self.x is not None else (W - 2 * self.mx)
        avail = max(10.0, min(self.w, cont) - 2 * ph)
        # từ (giữ màu từng đoạn tô)
        segs = split_hl(text, self.hl)
        paras, cur_words, cur = [], [], []   # word = [(piece, color)]
        for s, is_hl in segs:
            col = self._col(s, is_hl)
            for part in re.split(r"(\s+)", s):
                if not part:
                    continue
                if re.fullmatch(r"\s+", part):
                    if cur:
                        cur_words.append(cur)
                        cur = []
                    if "\n" in part:
                        for _ in range(part.count("\n")):
                            paras.append(cur_words)
                            cur_words = []
                    continue
                cur.append((part, col))
        if cur:
            cur_words.append(cur)
        paras.append(cur_words)
        wtxt = lambda wd: "".join(p for p, _ in wd)  # noqa
        lines = []
        maxc = 0.0
        for words in paras:
            line = []
            for wd in words:
                cand = " ".join(wtxt(x) for x in line + [wd])
                if line and self.fonts.width(key, size, cand, ls) > avail:
                    lines.append(line)
                    line = [wd]
                else:
                    line.append(wd)
            lines.append(line)
        for line in lines:
            maxc = max(maxc, self.fonts.width(key, size, " ".join(wtxt(x) for x in line), ls))
        bw = min(maxc, avail)
        boxW = bw + 2 * ph
        lhp = self.lh * size
        boxH = pt + len(lines) * lhp + pb
        if self.x is not None:
            boxX = float(self.x) * W - boxW / 2
        else:
            boxX = (W - boxW) / 2 if self.align == "center" else self.mx if self.align == "left" else W - self.mx - boxW
        boxY = self.y
        asc, desc = self.fonts.metrics(key, size)
        out_lines = []
        for i, line in enumerate(lines):
            s = " ".join(wtxt(x) for x in line)
            lw = self.fonts.width(key, size, s, ls)
            x0 = boxX + ph + ((bw - lw) / 2 if self.align == "center" else 0 if self.align == "left" else bw - lw)
            top = boxY + pt + i * lhp
            base = top + (lhp - (asc + desc)) / 2 + asc
            wds, acc = [], ""
            for j, wd in enumerate(line):
                pre = (acc + " ") if j else ""
                wx = x0 + self.fonts.width(key, size, pre, ls) if pre else x0
                pieces, inner = [], ""
                for p, col in wd:
                    px = wx + (self.fonts.width(key, size, inner, ls) if inner else 0)
                    pieces.append((px, p, col))
                    inner += p
                wds.append({"x": wx, "w": self.fonts.width(key, size, wtxt(wd), ls), "p": pieces})
                acc = pre + wtxt(wd)
            out_lines.append({"top": top, "base": base, "x0": x0, "lw": lw, "w": wds})
        r = {"box": (boxX, boxY, boxW, boxH), "lines": out_lines, "asc": asc, "desc": desc}
        self._cache[text] = r
        return r

    def frame(self, g):
        """khung toàn cục g -> El cho nhamoi-ve (None nếu chưa / hết hiện)"""
        f = g - self.from_
        if f < 0 or f >= self.dur:
            return None
        text = self.text
        if self.anim == "type":
            n = min(len(text), int(math.floor(f * 1.6)))
            text = text[:n]
            if not text.strip():
                return None
        L = self.layout(text)
        bx, by, bw, bh = L["box"]
        cx, cy = bx + bw / 2, by + bh / 2
        fam, wcls, it = self.fonts.get(*self.key)[1:]
        sw = self.stroke
        scol = color(self.sc) or ("#000000", 1)
        sh = shadows(self.shadow, self.color if self.look == "neon" else (self.sc if self.look == "shadow" else "rgba(0,0,0,0.55)"))
        prims = []
        if self.look == "solid":
            c = color(self.bg) or ("#2070B8", 1)
            prims.append({"k": "r", "x": r2(bx), "y": r2(by), "w": r2(bw), "h": r2(bh), "rx": self.radius, "fill": c[0], "fo": c[1]})
        if self.look == "highlight":
            c = color(self.bg) or ("#2070B8", 1)
            ch = L["asc"] + L["desc"]
            for ln in L["lines"]:
                if not ln["w"]:
                    continue
                ct = ln["top"] + (self.lh * self.size - ch) / 2
                prims.append({"k": "r", "x": r2(ln["x0"] - 10), "y": r2(ct + 0.6 * ch), "w": r2(ln["lw"] + 20), "h": r2(0.37 * ch), "rx": 0, "fill": c[0], "fo": c[1]})
        kin = self.anim in KINETIC or self.anim == "words"
        wt = self.e.get("wt")
        ui = 0
        per_char = self.anim in ("stagger", "wave")
        for ln in L["lines"]:
            lt, lhp = ln["top"], self.lh * self.size
            units = []   # (tâm x, [(x, chữ, màu)])
            for wd in ln["w"]:
                if per_char:
                    for px, ptxt, col in wd["p"]:
                        acc = ""
                        for ch in ptxt:
                            cx0 = px + (self.fonts.width(self.key, self.size, acc, self.ls) if acc else 0)
                            cw = self.fonts.width(self.key, self.size, ch, self.ls)
                            units.append((cx0 + cw / 2, [(cx0, ch, col)]))
                            acc += ch
                else:
                    units.append((wd["x"] + wd["w"] / 2, wd["p"]))
            for ux, pieces in units:
                uy = lt + lhp / 2
                m, op, bl, recol = [1, 0, 0, 1, 0, 0], 1.0, 0.0, None
                if kin:
                    i = ui
                    if self.anim == "rise":
                        sp = spring(f - i * 3, *EASES.get(self.ease or "", EASES["smooth"]))
                        m, op, bl = about(ux, uy, T(0, (1 - sp) * 60)), sp, ((1 - sp) * 10 if sp < 0.97 else 0)
                    elif self.anim == "stagger":
                        sp = spring(f - i * 1.5, *EASES.get(self.ease or "", EASES["spring"]))
                        m, op = about(ux, uy, T(0, (1 - sp) * self.size * 0.5), S(0.3 + 0.7 * sp)), min(1, sp * 1.6)
                    elif self.anim == "wave":
                        sp = spring(f - i * 1.5, *EASES.get(self.ease or "", EASES["spring"]))
                        wv = math.sin(f * 0.22 - i * 0.55) * self.size * 0.07 * sp
                        m, op = about(ux, uy, T(0, (1 - sp) * self.size * 0.5 + wv)), min(1, sp * 1.6)
                    elif self.anim == "spoken":
                        at = (wt[i] if isinstance(wt, list) and i < len(wt) and wt[i] is not None else i * 0.3) * FPS
                        nx = (wt[i + 1] if isinstance(wt, list) and i + 1 < len(wt) and wt[i + 1] is not None else (i + 1) * 0.3) * FPS
                        sp = spring(f - at, 14, 220)
                        cur = at <= f < nx
                        m, op = about(ux, uy, T(0, (1 - sp) * 20), S(1.08 if cur else 1)), (0.0 if f < at else 1.0)
                        if cur:
                            recol = self.hlColor
                    elif self.anim == "words":
                        pop = spring(f - i * 4, 12, 200)
                        m, op = about(ux, uy, S(0.5 + 0.5 * pop), T(0, (1 - pop) * 30)), min(1, pop * 2)
                ui += 1
                if op <= 0.001:
                    continue
                for px, ptxt, col in pieces:
                    cc = color(recol if (recol and col == self.color) else col) or ("#ffffff", 1)
                    prims.append({"k": "t", "x": r2(px), "y": r2(ln["base"]), "t": ptxt, "ff": fam, "fw": wcls, "it": it, "fs": self.size,
                                  "fill": cc[0], "fo": cc[1], "ls": self.ls, "sw": sw, "sc": scol[0], "sh": sh,
                                  "m": r4(m), "op": round(op, 4), "bl": round(bl, 3)})
        # hiệu ứng vào/ra của cả khối (kiểu kinetic: chỉ phần ẩn)
        tx, ty, sc, op, blur, rot = anim_core("none" if kin or self.anim == "type" else self.anim, self.out, f, self.dur,
                                                 self.inF, self.outF, self.ease)
        v = self.fx
        o = self.org
        M = mm(about(o[0], o[1], T(v["dx"], v["dy"]), R(v["rot"]), S(v["sc"])),
               about(cx, cy, R(self.rotate)),
               about(cx, cy, T(tx, ty), S(sc), R(rot)))
        opa = max(0.0, min(1.0, v["op"])) * op
        if opa <= 0.001:
            return None
        return {"k": "g", "m": r4(M), "op": round(opa, 4), "bl": round(blur, 3) if blur > 0.3 else 0, "c": prims}


def r2(v):
    return round(float(v), 2)


# ---------------------------------------------------------------- ảnh / video trám (Media.tsx BRoll, khung đầy)
BR_IN = {"fade", "cut", "slide", "up", "zoom", "zoomout", "spin", "drop", "blur", "whip", "wipe", "split", "circle", "diag", "flash"}
BR_OUT = {"fade", "cut", "slide", "zoom", "zoomout", "blur", "up", "down", "whip", "wipe", "circle", "flash"}
_PROBE = {}


def media_path(props, src):
    if not isinstance(src, str) or not src:
        return None
    jd = props.get("_jobDir")
    p = Path(jd) / Path(src).name if jd else None
    return p if p and p.exists() else None


def probe(p: Path):
    """-> (w, h, giây, là video, xoay) hoặc None"""
    k = str(p)
    if k in _PROBE:
        return _PROBE[k]
    r = None
    if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
        try:
            from PIL import Image
            with Image.open(p) as im:
                r = (im.width, im.height, 0.0, False, 0)
        except Exception:  # noqa
            r = None
    else:
        try:
            o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                "stream=width,height:stream_side_data=rotation:stream_tags=rotate:format=duration", "-of", "json", str(p)],
                               capture_output=True, text=True, timeout=30)
            j = json.loads(o.stdout or "{}")
            stv = (j.get("streams") or [{}])[0]
            rot = 0
            for sd in stv.get("side_data_list") or []:
                if "rotation" in sd:
                    rot = int(float(sd["rotation"]))
            rot = rot or int(float((stv.get("tags") or {}).get("rotate", 0) or 0))
            r = (int(stv["width"]), int(stv["height"]), float((j.get("format") or {}).get("duration") or 0), True, rot % 360)
        except Exception:  # noqa
            r = None
    _PROBE[k] = r
    return r


def broll_why(e, props):
    if e.get("light"):
        return "lớp ánh sáng"
    st = (props.get("style") or {}).get("broll") or {}
    if (e.get("area") or st.get("area") or "full") != "full":
        return "trám nửa khung"
    tr = e.get("transition") or st.get("enter") or "zoom"
    ex = e.get("exit") or st.get("exit") or "fade"
    if tr not in BR_IN:
        return f"trám vào kiểu {tr}"
    if ex not in BR_OUT:
        return f"trám ra kiểu {ex}"
    for k in ("label", "mask", "kf", "follow", "trackPts", "credit", "behind", "fxIn", "fxOut", "rotIn"):
        if e.get(k) and e.get(k) != "none":
            return f"trám có {k}"
    if e.get("fit") in ("contain", "blur"):
        return "trám fit " + e["fit"]
    if (e.get("blend") or "normal") != "normal":
        return "trám blend"
    if isinstance(e.get("z"), (int, float)) and e["z"] < 0:
        return "trám sau người"
    p = media_path(props, e.get("src"))
    if not p:
        return "trám thiếu file"
    if p.suffix.lower() == ".webm":
        return "trám webm trong suốt"
    pr = probe(p)
    if not pr:
        return "trám không đọc được file"
    if pr[4]:
        return "trám video xoay"
    return None


def _ss(x):
    return 0 if x <= 0 else 1 if x >= 1 else x * x * (3 - 2 * x)


class BrollEl:
    def __init__(self, e, props, name):
        st = (props.get("style") or {}).get("broll") or {}
        self.e, self.name = e, name
        self.from_ = round(e["start"] * FPS)
        self.dur = max(1, round((e["end"] - e["start"]) * FPS))
        self.noiVao, self.noiRa = e.get("noiVao"), e.get("noiRa")  # chuyển cảnh bằng chính hình (scripts/noi.py)
        self.tr = "cut" if self.noiVao else (e.get("transition") or st.get("enter") or "zoom")
        self.ex = "cut" if self.noiRa else (e.get("exit") or st.get("exit") or "fade")
        td = e.get("inDur")
        self.slowN = max(2, round(td * FPS)) if td and td > 0 else 0
        self.kbOn = st.get("kenburns") is not False
        self.overlay = st.get("overlay") is not False
        p = media_path(props, e["src"])
        self.iw, self.ih, self.sdur, self.video, _ = probe(p)
        self.png = p.suffix.lower() == ".png"
        self.fromF = round(float(e.get("from") or 0) * FPS)
        self.rate = float(e["rate"]) if e.get("rate") and e["rate"] > 0 else 1.0
        self.kb_el = e.get("kb")
        self.flip = e.get("flip") or ""
        self.cs = e["cropS"] if (e.get("cropS") or 0) > 1 else 1
        self.cx = e.get("cropX") if e.get("cropX") is not None else 0.5
        self.cy = e.get("cropY") if e.get("cropY") is not None else 0.5
        self.p0, self.p1, self.q0, self.q1 = e.get("panFrom"), e.get("panTo"), e.get("panYFrom"), e.get("panYTo")
        self.freeze = bool(e.get("freeze"))
        self.fx = {"dx": e.get("dx") or 0, "dy": e.get("dy") or 0, "sc": e.get("sc") if (e.get("sc") or 0) > 0 else 1,
                   "rot": e.get("rot") or 0, "op": e.get("op") if e.get("op") is not None else 1}
        self.org = e.get("org") or [540, 960]

    def frame(self, g):
        f = g - self.from_
        dur = self.dur
        if f < 0 or f >= dur:
            return None
        cl = lambda x, a, b: interp(x, [a, b], [0, 1])  # noqa
        sn = self.slowN
        slow = _ss(cl(f, 0, sn)) if sn else 0
        inn = slow if sn else spring(f, 16, 140)
        fast = cl(f, 0, 6)
        med = slow if sn else 1 - (1 - cl(f, 0, 12)) ** 3
        bnc = spring(f, 11, 120)
        k = cl(f, dur - 6, dur)
        kb = interp(f, [0, dur], [1.04, 1.16], clamp=False) if self.kbOn else 1
        pan = interp(f, [0, dur], [-20, 20], clamp=False) if self.kbOn else 0
        C = (W / 2, H / 2)
        R0 = math.hypot(W, H) / math.sqrt(2)
        # vào
        em, eop, ebl, eclip, erad = [1, 0, 0, 1, 0, 0], 1.0, 0.0, None, 0.0
        tr = self.tr
        if tr == "slide":
            em = T((1 - inn) * W, 0)
        elif tr == "up":
            em = T(0, (1 - inn) * H)
        elif tr == "fade":
            eop = inn
        elif tr == "whip":
            em, ebl = T((1 - fast) * W, 0), ((1 - fast) * 30 if fast < 1 else 0)
        elif tr == "circle":
            eclip = {"k": "c", "x": W / 2, "y": H / 2, "r": fast * 1.2 * R0}
        elif tr == "blur":
            eop, ebl, em = med, ((1 - med) * 36 if med < 1 else 0), about(*C, S(1.06 - 0.06 * med))
        elif tr == "zoomout":
            em, eop = about(*C, S(1.35 - 0.35 * inn)), min(1, inn * 1.5)
        elif tr == "wipe":
            eclip = {"k": "r", "x": 0, "y": -2000, "w": W * med, "h": H + 4000}
        elif tr == "diag":
            a, b = med * 2.2 * W, (med * 2.2 - 1.2) * W
            eclip = {"k": "p", "pts": f"0,0 {a:.1f},0 {b:.1f},{H} 0,{H}"}
        elif tr == "split":
            eclip = {"k": "r", "x": (1 - med) * 0.5 * W, "y": -2000, "w": W * med, "h": H + 4000}
        elif tr == "spin":
            em, eop = about(*C, R((1 - inn) * -25), S(0.6 + 0.4 * inn)), min(1, inn * 1.6)
        elif tr == "drop":
            em = T(0, (1 - bnc) * -H)
        elif tr in ("flash", "cut"):
            pass
        else:  # zoom (mặc định)
            em, eop, erad = about(*C, S(0.85 + 0.15 * inn)), inn, (1 - inn) * 80
        # ra
        lm, lop, lbl, lclip = [1, 0, 0, 1, 0, 0], 1.0, 0.0, None
        ex = self.ex
        if ex in ("cut", "flash"):
            lop = 0.0 if f >= dur - 1 else 1.0
        elif ex == "slide":
            lm = T(-k * W, 0)
        elif ex == "zoom":
            lm, lop = about(*C, S(1 + k * 0.3)), 1 - k
        elif ex == "zoomout":
            lm, lop = about(*C, S(1 - k * 0.25)), 1 - k
        elif ex == "blur":
            lop, lbl = 1 - k, (k * 36 if k > 0.01 else 0)
        elif ex == "up":
            lm = T(0, -k * k * H)
        elif ex == "down":
            lm = T(0, k * k * H)
        elif ex == "whip":
            lm, lbl = T(-k * k * W, 0), (k * 30 if k > 0.01 else 0)
        elif ex == "wipe":
            lclip = {"k": "r", "x": k * W, "y": -2000, "w": W * (1 - k), "h": H + 4000}
        elif ex == "circle":
            lclip = {"k": "c", "x": W / 2, "y": H / 2, "r": (1 - k) * 1.2 * R0}
        else:  # fade
            lop = 1 - k
        # ảnh / video: object-fit cover theo điểm giữ (cx, cy), Ken Burns + lia quanh điểm đó, lật quanh tâm
        z = 1 if self.kb_el is False else kb
        px = 0 if self.kb_el is False else pan
        pt = min(1, max(0, f / max(1, dur)))
        ez = lambda x: 0.5 - math.cos(x * math.pi) / 2  # noqa
        cxv = self.p0 + (self.p1 - self.p0) * ez(pt) if self.p0 is not None and self.p1 is not None else self.cx
        cyv = self.q0 + (self.q1 - self.q0) * ez(pt) if self.q0 is not None and self.q1 is not None else self.cy
        sfit = max(W / self.iw, H / self.ih)
        dw, dh = self.iw * sfit, self.ih * sfit
        ox, oy = cxv * W, cyv * H
        mm_media = about(ox, oy, S(z * self.cs), T(px, 0))
        fxs, fys = (-1 if "h" in self.flip else 1), (-1 if "v" in self.flip else 1)
        if fxs < 0 or fys < 0:
            mm_media = mm(about(*C, S(fxs, fys)), mm_media)
        if self.video:
            t = (self.fromF + (0 if self.freeze else f * self.rate)) / FPS
            t = max(0.0, min(t, max(0.0, self.sdur - 1.0 / FPS)))
            med_node = {"k": "v", "src": self.name, "s": round(t, 4), "x": r2((W - dw) * cxv), "y": r2((H - dh) * cyv), "w": r2(dw), "h": r2(dh), "m": r4(mm_media)}
        else:
            med_node = {"k": "i", "src": self.name, "x": r2((W - dw) * cxv), "y": r2((H - dh) * cyv), "w": r2(dw), "h": r2(dh), "m": r4(mm_media)}
        inner = []
        if not self.png:
            inner.append({"k": "r", "x": 0, "y": 0, "w": W, "h": H, "fill": "#000000"})
        inner.append(med_node)
        tabs0 = (self.from_ + f) / FPS
        tat_toi = any(x and (x.get("spec") or {}).get("toi") is False and x["t0"] <= tabs0 <= x["t0"] + x["d"] for x in (self.noiVao, self.noiRa))
        if self.overlay and not tat_toi:  # spec "toi": false -> tắt lớp tối mép trong lúc chuyển (vd đẩy: kẻo thành dải tối ở đường giáp)
            inner.append({"k": "lg", "x": 0, "y": 0, "w": W, "h": H, "stops": [
                {"o": 0, "c": "#000000", "a": 0.35}, {"o": 0.25, "c": "#000000", "a": 0}, {"o": 0.65, "c": "#000000", "a": 0}, {"o": 1, "c": "#000000", "a": 0.45}]})
        ent = {"k": "g", "m": r4(em), "op": round(max(0, min(1, eop)), 4), "bl": round(ebl, 2), "clip": {"k": "r", "x": 0, "y": 0, "w": W, "h": H, "rx": round(erad, 2)},
               "c": [{"k": "g", "clip": eclip, "c": inner}] if eclip else inner}
        kids = [ent]
        if tr == "flash" and f < 8:
            kids.append({"k": "r", "x": 0, "y": 0, "w": W, "h": H, "fill": "#ffffff", "fo": round((1 - f / 8) * 0.9, 4)})
        if ex == "flash" and f >= dur - 6:
            kids.append({"k": "r", "x": 0, "y": 0, "w": W, "h": H, "fill": "#ffffff", "fo": round(((f - (dur - 6)) / 6) * 0.9, 4)})
        v, o = self.fx, self.org
        node = {"k": "g", "m": r4(lm), "op": 1, "bl": round(lbl, 2), "clip": lclip, "c": kids}
        # chuyển cảnh bằng chính hình (scripts/noi.py, file mô tả spec) — y như Media.tsx BRoll: lớp biến đổi quanh tâm + nhoè 2 chiều,
        # lớp TRÊN có thể chia dải / có mặt nạ / có chớp màu
        tabs = (self.from_ + f) / FPS
        ni = (self.noiVao, "vao") if self.noiVao and tabs <= self.noiVao["t0"] + self.noiVao["d"] else \
             (self.noiRa, "ra") if self.noiRa and tabs >= self.noiRa["t0"] else (None, None)
        nop = 1.0
        if ni[0]:
            import noi
            spec, vai = ni[0].get("spec") or {}, ni[1]
            pp = (tabs - ni[0]["t0"]) / ni[0]["d"]
            top = (spec.get("tren") or "vao") == vai

            def bao(L, inner, clip=None):
                g = {"k": "g", "m": r4(about(L["cx"], L["cy"], T(L["tx"], L["ty"]), R(L["rot"]), S(L["sc"]))), "op": round(L["op"], 4), "c": [inner]}
                if L["bx"] > 0.3 or L["by"] > 0.3:
                    g["bl"], g["bly"] = round(L["bx"], 2), round(L["by"], 2)
                return {"k": "g", "clip": clip, "c": [g]} if clip else g
            strips = noi.manh(spec, pp) if top else None
            if strips:
                grp = {"k": "g", "c": [bao(noi.lop(spec, pi, vai), node, {"k": "r", "x": x, "y": y, "w": w, "h": h}) for pi, x, y, w, h in strips]}
            else:
                grp = bao(noi.lop(spec, pp, vai), node)
            mk = noi.mat(spec, pp) if top else None
            if mk:
                grp = {"k": "g", "clip": mk, "c": [grp]}
            ch = noi.chop(spec, pp) if top else None
            if ch and ch[1] > 0.001:
                c = color(ch[0]) or ("#ffffff", 1)
                grp = {"k": "g", "c": [grp, {"k": "r", "x": 0, "y": 0, "w": W, "h": H, "fill": c[0], "fo": round(ch[1] * c[1], 4)}]}
            node = grp
        M = about(o[0], o[1], T(v["dx"], v["dy"]), R(v["rot"]), S(v["sc"]))
        opa = max(0.0, min(1.0, v["op"])) * lop * nop
        if opa <= 0.001:
            return None
        node["m"] = r4(mm(M, node.get("m") or [1, 0, 0, 1, 0, 0]))
        node["op"] = round(opa, 4)
        return node


# ---------------------------------------------------------------- hiệu ứng Blender (BlenderFx.tsx): chuỗi khung -> video ProRes 4444 (giữ nền trong suốt)
FX_BLEND = {"normal", "screen", "multiply", "overlay", "lighten", "darken"}
FXCACHE = ROOT / "_cache" / "ve-fx"


def fx_dir(props, e):
    jd = props.get("_jobDir")
    if not jd or not e.get("fx"):
        return None
    d = Path(jd) / Path(str(e["fx"]).rstrip("/")).name
    return d if d.is_dir() else None


def fx_why(e, props):
    if e.get("light"):
        return "lớp ánh sáng"
    for k in ("kf", "follow", "trackPts", "mask", "credit", "behind", "fxIn", "fxOut"):
        if e.get(k) and e.get(k) != "none":
            return f"Blender có {k}"
    bl = e.get("blend") or "normal"
    if bl not in FX_BLEND:
        return f"Blender blend {bl}"
    if isinstance(e.get("z"), (int, float)) and e["z"] < 0:
        return "Blender sau người"
    if not int(e.get("fxFrames") or 0):
        return "Blender chưa có khung"
    d = fx_dir(props, e)
    if not d:
        return "Blender thiếu thư mục khung"
    return None


def fx_video(d: Path, e) -> Path:
    """chuỗi khung 0001.webp… -> _cache/ve-fx/<khoá>.mov (ProRes 4444, nền trong suốt); dựng 1 lần rồi dùng lại"""
    ext = e.get("fxExt") or "webp"
    n = int(e["fxFrames"])
    fps = float(e.get("fxFps") or 30)
    first, last = d / f"{1:04d}.{ext}", d / f"{n:04d}.{ext}"
    st1, st2 = first.stat(), last.stat()
    import hashlib
    key = hashlib.sha1(f"{d.name}|{n}|{fps}|{st1.st_size}|{st1.st_mtime_ns}|{st2.st_size}|{st2.st_mtime_ns}".encode()).hexdigest()[:16]
    FXCACHE.mkdir(parents=True, exist_ok=True)
    out = FXCACHE / f"{key}.mov"
    if out.exists() and out.stat().st_size > 0:
        return out
    tmp = FXCACHE / f"{key}.tmp.mov"
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", f"{fps:g}", "-i", str(d / f"%04d.{ext}"), "-frames:v", str(n),
                        "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-vendor", "apl0", str(tmp)],
                       capture_output=True, text=True, errors="replace")
    if r.returncode or not tmp.exists():
        raise RuntimeError("đổi khung Blender sang video lỗi: " + (r.stderr or "")[-300:])
    tmp.replace(out)
    return out


class FxEl:
    def __init__(self, e, props, name, src_path):
        self.e, self.name = e, name
        self.from_ = round(e["start"] * FPS)
        self.dur = max(1, round((e["end"] - e["start"]) * FPS))
        self.n = int(e["fxFrames"])
        self.ffps = float(e.get("fxFps") or 30)
        sw, sh = float(e.get("fxW") or W), float(e.get("fxH") or H)
        k = min(W / sw, H / sh) if e.get("fit") == "contain" else max(W / sw, H / sh)
        self.box = ((W - sw * k) / 2, (H - sh * k) / 2, sw * k, sh * k)
        self.fi = max(0.0, float(e.get("fadeIn") or 0)) * FPS
        self.fo = max(0.0, float(e.get("fadeOut") if e.get("fadeOut") is not None else 0.2)) * FPS
        self.opacity = float(e.get("opacity") if e.get("opacity") is not None else 1)
        self.blend = e.get("blend") or "normal"
        self.fx = {"dx": e.get("dx") or 0, "dy": e.get("dy") or 0, "sc": e.get("sc") if (e.get("sc") or 0) > 0 else 1,
                   "rot": e.get("rot") or 0, "op": e.get("op") if e.get("op") is not None else 1}
        self.org = e.get("org") or [540, 960]

    def frame(self, g):
        f = g - self.from_
        if f < 0 or f >= self.dur:
            return None
        e = self.e
        t = max(0.0, float(e.get("from") or 0) + (f / FPS) * float(e.get("speed") or 1))
        i = int(math.floor(t * self.ffps + 1e-6))
        i = i % self.n if e.get("loop") else min(self.n - 1, i)
        op = self.opacity * (interp(f, [0, self.fi], [0, 1]) if self.fi > 0 else 1) * (interp(f, [self.dur - self.fo, self.dur], [1, 0]) if self.fo > 0 else 1)
        v, o = self.fx, self.org
        M = about(o[0], o[1], T(v["dx"], v["dy"]), R(v["rot"]), S(v["sc"]))
        opa = max(0.0, min(1.0, v["op"])) * op
        if opa <= 0.001:
            return None
        x, y, w, h = self.box
        node = {"k": "v", "src": self.name, "s": round((i + 0.25) / self.ffps, 5), "x": r2(x), "y": r2(y), "w": r2(w), "h": r2(h)}
        return {"k": "g", "m": r4(M), "op": round(opa, 4), "bm": "" if self.blend == "normal" else self.blend, "clip": {"k": "r", "x": 0, "y": 0, "w": W, "h": H}, "c": [node]}


# ---------------------------------------------------------------- khối CHỤP 1 TẤM (chip, cta): Chrome chụp khối đứng yên (EditPlan __sprite),
# fframes chạy chuyển động y như EditPlan.tsx (useInOut, Chip, CTA, Shine) + hiệu ứng vào/ra chung (FxWrap fxIn/fxOut)
SPRITE_TYPES = {"chip", "cta"}


def sprite_why(e, props):
    if e.get("light"):
        return f"{e['type']} có lớp ánh sáng"
    for k in ("kf", "follow", "trackPts", "mask", "credit", "behind"):
        if e.get(k) and e.get(k) != "none":
            return f"{e['type']} có {k}"
    if (e.get("blend") or "normal") != "normal":
        return f"{e['type']} blend"
    if isinstance(e.get("z"), (int, float)) and e["z"] < 0:
        return f"{e['type']} sau người"
    for k in ("fxIn", "fxOut"):
        v = e.get(k)
        if v and v != "none" and v not in ANIM_OK | OUT_OK:
            return f"{e['type']} {k} {v}"
        if v in ("wipe", "flip"):
            return f"{e['type']} {k} {v}"
    if e.get("mblur"):
        return "mblur"
    return None


def sprite_els(props, ranges):
    """các khối cần chụp (đã dời vùng an toàn trên) — thứ tự = khung của lần chụp"""
    lift = lift_of(props)
    out = []
    for i, e in enumerate(props.get("elements") or []):
        if not e or e.get("hidden") or e.get("type") not in SPRITE_TYPES or float(e.get("end", 0)) <= float(e.get("start", 0)):
            continue
        if not any(math.floor(e["start"] * FPS) < f1 and math.ceil(e["end"] * FPS) > f0 for f0, f1 in ranges):
            continue
        e2 = dict(e)
        e2["_i"] = e.get("_i", i)
        y0 = e2.get("y")
        if y0 is None:
            y0 = {"chip": 320, "cta": 1120}[e2["type"]]
        if lift and isinstance(y0, (int, float)) and y0 > 1 and y0 + (e2.get("dy") or 0) < 900:
            e2["y"] = y0 + lift
        for k in ("dx", "dy", "sc", "rot", "op", "fxIn", "fxOut", "kf"):  # chụp không dời / không hiệu ứng — fframes tự làm
            e2.pop(k, None)
        e2["start"], e2["end"] = 0, 9999
        out.append((e2, e))
    return out


def sprite_cut(png: Path, out: Path):
    """cắt ảnh chụp theo vùng có hình -> (x, y, w, h, hộp khối x, y, w, h)"""
    from PIL import Image
    im = Image.open(png).convert("RGBA")
    a = im.getchannel("A")
    bb = a.getbbox()
    if not bb:
        return None
    core = a.point(lambda v: 255 if v >= 128 else 0).getbbox() or bb  # thân khối (bỏ bóng đổ mờ) — tâm phóng / xoay
    im.crop(bb).save(out)
    return (bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1]), (core[0], core[1], core[2] - core[0], core[3] - core[1])


class SpriteEl:
    def __init__(self, e, props, name, box, core):
        st = props.get("style") or {}
        self.e, self.name, self.box, self.core = e, name, box, core
        self.from_ = round(e["start"] * FPS)
        self.dur = max(1, round((e["end"] - e["start"]) * FPS))
        self.flat = (st.get("skin") or "3d") != "3d"
        self.align = (st.get("layout") or {}).get("align") or "left"
        self.fx = {"dx": e.get("dx") or 0, "dy": e.get("dy") or 0, "sc": e.get("sc") if (e.get("sc") or 0) > 0 else 1,
                   "rot": e.get("rot") or 0, "op": e.get("op") if e.get("op") is not None else 1}
        self.org = e.get("org") or [540, 960]
        mo = st.get("motion") or {}
        self.ease = e.get("ease") or mo.get("ease")

    def frame(self, g):
        f = g - self.from_
        dur = self.dur
        if f < 0 or f >= dur:
            return None
        e = self.e
        cx, cy = self.core[0] + self.core[2] / 2, self.core[1] + self.core[3] / 2
        inn = spring(f, 13, 160)
        kids = [{"k": "i", "src": self.name, "x": self.box[0], "y": self.box[1], "w": self.box[2], "h": self.box[3]}]
        if e["type"] == "chip":
            out = interp(f, [dur - 8, dur], [1, 0])
            fl = math.sin(f / 12) * 4
            slide = 700 if self.align == "right" else 0 if self.align == "center" else -700
            if self.align == "center":
                dm, dop = mm(T((1 - inn) * slide, fl), about(cx, cy, S(0.6 + 0.4 * inn))), out * inn
            else:
                dm, dop = T((1 - inn) * slide, fl), out
        else:  # cta — không mờ ra ở cuối (useInOut(dur + 100))
            if self.flat:
                dm, dop = mm(T(0, (1 - inn) * 200), about(cx, cy, S(1 + math.sin(f / 7) * 0.02))), 1.0
            else:
                dm, dop = mm(T(0, (1 - inn) * 300), about(cx, cy, S(1 + math.sin(f / 5) * 0.035)))  , 1.0
                # vệt sáng quét ngang (Shine, chu kỳ 50 khung) trong thân khối bo tròn
                x = interp(f % 50, [0, 25], [-60, 160])
                bx, by, bw, bh = self.core
                if -22 < x < 100:
                    kids.append({"k": "g", "clip": {"k": "r", "x": bx, "y": by, "w": bw, "h": bh, "rx": bh / 2}, "c": [
                        {"k": "g", "m": r4(about(bx + bw * (x + 11) / 100, by + bh / 2, [1, 0, math.tan(math.radians(-20)), 1, 0, 0])), "c": [
                            {"k": "lg", "hz": True, "x": r2(bx + bw * x / 100), "y": r2(by - bh * 0.2), "w": r2(bw * 0.22), "h": r2(bh * 1.4), "stops": [
                                {"o": 0, "c": "#ffffff", "a": 0}, {"o": 0.5, "c": "#ffffff", "a": 0.55}, {"o": 1, "c": "#ffffff", "a": 0}]}]}]})
        # hiệu ứng vào / ra chung (FxWrap: khối không có kiểu hiện riêng)
        fin = e.get("fxIn") if e.get("fxIn") not in (None, "none") else ""
        fout = e.get("fxOut") if e.get("fxOut") not in (None, "none") else ""
        am, aop, abl = [1, 0, 0, 1, 0, 0], 1.0, 0.0
        o = self.org
        if fin or fout:
            tx, ty, sc, aop, abl, rot = anim_core(fin or "none", fout or "none", f, dur, (e.get("inDur") or 0) * FPS or None,
                                                   (e.get("outDur") or 0) * FPS or None, self.ease)
            am = about(o[0], o[1], T(tx, ty), S(sc), R(rot))
        v = self.fx
        M = mm(about(o[0], o[1], T(v["dx"], v["dy"]), R(v["rot"]), S(v["sc"])), am)
        opa = max(0.0, min(1.0, v["op"])) * aop
        if opa * dop <= 0.001:
            return None
        return {"k": "g", "m": r4(M), "op": round(opa, 4), "bl": round(abl, 2) if abl > 0.3 else 0,
                "c": [{"k": "g", "m": r4(dm), "op": round(max(0, min(1, dop)), 4), "c": kids}]}


# ---------------------------------------------------------------- chọn khúc
def lift_of(props):
    els = [e for e in props.get("elements") or [] if e and not e.get("hidden") and float(e.get("end", 0)) > float(e.get("start", 0))]
    st = props.get("safeTop")
    safe = 0 if st is False or H != 1920 else (st if isinstance(st, (int, float)) and not isinstance(st, bool) else SAFE_TOP)
    tops = [e["y"] + (e.get("dy") or 0) for e in els if e.get("type") in TOP_ANCHOR and isinstance(e.get("y"), (int, float)) and e["y"] > 1]
    highs = [v for v in tops if v < 900]
    return min(220, max(0, safe - min(highs))) if safe and highs else 0


KHUNG_OK = {(1080, 1920), (1920, 1080)}  # dọc TikTok · ngang YouTube (video dài — scripts/video_dai.py)
BIN_KHUNG = BIN.with_name("nhamoi-ve.khung")  # cai() ghi sau khi dịch bản biết đổi khung (NHM_W / NHM_H)


def dat_khung(W_, H_):
    """đặt khung vẽ (mọi phép tính bố cục dùng W, H toàn cục)"""
    global W, H
    W, H = int(W_), int(H_)


def global_why(props, W_, H_):
    if (W_, H_) not in KHUNG_OK:
        return f"khung {W_}x{H_} (mới hỗ trợ 1080x1920 và 1920x1080)"
    if (W_, H_) != (1080, 1920) and not BIN_KHUNG.exists():
        return "chương trình vẽ chưa dịch lại cho khung ngang (python scripts/ve_nhanh.py cai)"
    dat_khung(W_, H_)
    if (props.get("color") or {}).get("all"):
        return "chỉnh màu cả đồ hoạ"
    b = props.get("beauty") or {}
    if any((b.get(k) or 0) > 0 for k in ("smooth", "bright", "sharpen", "lip", "blush")):
        return "làm đẹp"
    if props.get("person") or props.get("personLayers"):
        return "lớp người"
    st = props.get("style") or {}
    if st.get("backdrop") or st.get("presenter"):
        return "nền vẽ / người nói"
    return None


def range_why(props, f0, f1, lay, seg_opt):
    """lý do khúc [f0, f1) CHƯA vẽ được bằng fframes (None = được)"""
    st = props.get("style") or {}
    for e in props.get("elements") or []:
        if not e or e.get("hidden"):
            continue
        a, b = math.floor(float(e.get("start", 0)) * FPS), math.ceil(float(e.get("end", 0)) * FPS)
        if b <= f0 or a >= f1 or b <= a:
            continue
        t = e.get("type")
        if t in NO_VISUAL:
            continue
        if t != "text":
            return f"khối {t}"
        w = text_why(e, st)
        if w:
            return f"chữ: {w}"
    OV = {"fade", "whip", "slide", "up", "zoomin", "blur", "flash"}
    if not lay:
        return "không có danh sách đoạn"
    end_main = lay[-1][2] + lay[-1][3]
    if f1 > end_main or (props.get("tailFrom") and f1 > float(props["tailFrom"]) * FPS - 3):
        return "đứng hình cuối"
    segxf, segcurve = props.get("segXf") or {}, props.get("segCurve") or {}
    for (a, b, fr, ln, sc, nxt) in lay:
        if fr + ln <= f0 or fr >= f1:
            if nxt in OV and fr + ln - 12 < f1 and fr + ln + 12 > f0:
                return "chuyển cảnh chồng"
            continue
        if seg_opt(segcurve, a) or not _ident(seg_opt(segxf, a)):
            return "biến đổi đoạn"
        if nxt in OV and fr + ln < f1 + 12:
            return "chuyển cảnh chồng"
    cfx = props.get("cutFx") or "none"
    if "flash" in cfx or "bump" in cfx:
        for c in props.get("cuts") or []:
            t = c if isinstance(c, (int, float)) else (c.get("t") if isinstance(c, dict) else None)
            if t is not None and f0 - 14 < t * FPS < f1 + 12:
                return "chớp / giật ở điểm cắt"
    if any(b and not b.get("off") and b.get("track") for b in props.get("blurs") or []):
        return "che mờ"
    return None


def _ident(x):
    if not x:
        return True
    return all(abs(float(x.get(k, d)) - d) < 1e-6 for k, d in (("x", 0), ("y", 0), ("s", 1), ("r", 0), ("rot", 0), ("sc", 1), ("dx", 0), ("dy", 0)) if k in x)


def split(props, pieces, lay, src_time=None, PAD=3, TR=6, MINF=12):
    """chia các khúc đồ hoạ "R" thành khung vẽ được bằng fframes ("F") và khung vẫn cần Chrome ("R").
    -> (pieces mới, {lý do: số khối})"""
    N = max((f1 for _, _, f1 in pieces), default=0)
    need = bytearray(N)
    why = {}

    def mark(a, b, w=None):
        a, b = max(0, int(a)), min(N, int(b))
        if b > a:
            need[a:b] = b"\x01" * (b - a)
            if w:
                why[w] = why.get(w, 0) + 1
    st = props.get("style") or {}
    for e in props.get("elements") or []:
        if not e or e.get("hidden") or float(e.get("end", 0)) <= float(e.get("start", 0)):
            continue
        t = e.get("type")
        if t in NO_VISUAL:
            continue
        w = (lambda x: f"chữ: {x}" if x else None)(text_why(e, st)) if t == "text" else broll_why(e, props) if t == "broll" else fx_why(e, props) if t == "blenderFx" else sprite_why(e, props) if t in SPRITE_TYPES else f"khối {t}"
        if w:
            mark(math.floor(float(e["start"]) * FPS) - PAD, math.ceil(float(e["end"]) * FPS) + PAD, w)
    OV = {"fade", "whip", "slide", "up", "zoomin", "blur"}
    segxf, segcurve = props.get("segXf") or {}, props.get("segCurve") or {}

    def sopt(m, a):
        for k, v in (m or {}).items():
            try:
                if abs(float(k) - a) < 0.011:
                    return v
            except ValueError:
                pass
        return None
    if lay:
        for (a, b, fr, ln, sc, nxt) in lay:
            if sopt(segcurve, a) or not _ident(sopt(segxf, a)):
                mark(fr - PAD, fr + ln + PAD, "biến đổi đoạn")
            if nxt in OV or nxt == "flash":
                ex = 10 if nxt == "flash" else 0
                mark(fr + ln - TR - PAD - ex, fr + ln + TR + PAD + ex, "chuyển cảnh chồng")
        end_main = lay[-1][2] + lay[-1][3]
        if end_main < N:
            mark(end_main - PAD, N, "đứng hình cuối")
    if props.get("tailFrom"):
        mark(float(props["tailFrom"]) * FPS - PAD, N, "đứng hình cuối")
    cfx = props.get("cutFx") or "none"
    if "flash" in cfx or "bump" in cfx:
        for c in props.get("cuts") or []:
            t = c if isinstance(c, (int, float)) else (c.get("t") if isinstance(c, dict) else None)
            if t is not None:
                mark(t * FPS - 12, t * FPS + 14, "chớp / giật ở điểm cắt")
    blurs = [b for b in props.get("blurs") or [] if b and not b.get("off") and b.get("track")]
    if blurs:
        rngs = [(b["track"][0][0] - 0.3, b["track"][-1][0] + 0.3) for b in blurs]
        for f in range(N):
            ts = src_time(lay, f) if (src_time and lay) else None
            if ts is None or any(r0 <= ts <= r1 for r0, r1 in rngs):
                need[f] = 1
        why["che mờ"] = len(blurs)
    out = []
    for kind, f0, f1 in pieces:
        if kind != "R":
            out.append((kind, f0, f1))
            continue
        runs, a = [], f0
        while a < f1:
            b = a
            while b < f1 and need[b] == need[a]:
                b += 1
            runs.append(["R" if need[a] else "F", a, b])
            a = b
        for r in runs:  # khúc vẽ nhanh quá ngắn -> để Chrome luôn (đỡ vụn)
            if r[0] == "F" and r[2] - r[1] < MINF:
                r[0] = "R"
        for r in runs:
            if out and out[-1][0] == r[0] and out[-1][2] == r[1] and r[0] in ("R", "F"):
                out[-1] = (r[0], out[-1][1], r[2])
            else:
                out.append((r[0], r[1], r[2]))
    return out, why


# ---------------------------------------------------------------- dựng
def spec(props, ranges, fonts: Fonts, sprites=None):
    """ranges [(f0, f1)] -> (spec dict, các file font cần chép)"""
    st = props.get("style") or {}
    lift = lift_of(props)
    els = []
    for i, e in enumerate(props.get("elements") or []):
        if not e or e.get("hidden") or e.get("type") not in ("text", "broll", "blenderFx", *SPRITE_TYPES) or float(e.get("end", 0)) <= float(e.get("start", 0)):
            continue
        if not any(math.floor(e["start"] * FPS) < f1 and math.ceil(e["end"] * FPS) > f0 for f0, f1 in ranges):
            continue
        e2 = dict(e)
        e2["_i"] = e.get("_i", i)
        if e2["type"] == "text" and lift and isinstance(e2.get("y"), (int, float)) and e2["y"] > 1 and e2["y"] + (e2.get("dy") or 0) < 900:
            e2["y"] = e2["y"] + lift
        els.append(e2)
    zdef = lambda e: 10 if e["type"] == "broll" else 30  # noqa  (EditPlan.tsx zOf)
    els.sort(key=lambda e: (e["z"] if isinstance(e.get("z"), (int, float)) else zdef(e), e["_i"]))
    tes, media = [], {}
    for e in els:
        if e["type"] == "text":
            tes.append(TextEl(e, props, fonts))
        elif e["type"] in SPRITE_TYPES:
            sp = (sprites or {}).get(e["_i"])
            if not sp:
                raise RuntimeError(f"thiếu ảnh chụp khối {e['type']} #{e['_i']}")
            nm = media.setdefault(str(sp[0]), f"m{len(media)}.png")
            tes.append(SpriteEl(e, props, nm, sp[1], sp[2]))
        elif e["type"] == "blenderFx":
            p = fx_video(fx_dir(props, e), e)
            nm = media.setdefault(str(p), f"m{len(media)}.mov")
            tes.append(FxEl(e, props, nm, p))
        else:
            p = media_path(props, e["src"])
            nm = media.setdefault(str(p), f"m{len(media)}{p.suffix.lower()}")
            tes.append(BrollEl(e, props, nm))
    zooms = [e for e in props.get("elements") or [] if e and not e.get("hidden") and e.get("type") == "zoom"]
    soft = (st.get("effects") or {}).get("zoomEase") == "smooth"
    frames = []
    for f0, f1 in ranges:
        for g in range(f0, f1):
            k, ox, oy, tx, ty = zoom_at(zooms, g, soft)
            bg = [k, 0, 0, k, ox + tx - k * ox, oy + ty - k * oy]
            frames.append({"bg": r4(bg), "e": [x for x in (te.frame(g) for te in tes) if x]})
    files = sorted({str(v[0]) for v in fonts.files.values()})
    return {"n": len(frames), "frames": frames}, files, media


def render(work: Path, props, ranges, base: Path, out: Path, sprites=None):
    """vẽ các khúc ranges (đã ghép nền liền nhau trong base) -> out (mp4). Trả (ok, lý do / thời gian)"""
    t0 = time.time()
    fonts = Fonts()
    sp, files, media = spec(props, ranges, fonts, sprites)
    md = work / "_ve_media"
    if md.exists():
        for p in md.iterdir():
            try:
                p.unlink()
            except Exception:  # noqa
                pass
    md.mkdir(parents=True, exist_ok=True)
    try:  # cùng ổ đĩa -> liên kết cứng (khỏi chép file nền vài trăm MB)
        os.link(base, md / "base.mp4")
    except Exception:  # noqa
        shutil.copy2(base, md / "base.mp4")
    for p in files:
        shutil.copy2(p, md / Path(p).name)
    for src, nm in media.items():
        try:
            os.link(src, md / nm)
        except Exception:  # noqa
            shutil.copy2(src, md / nm)
    spf = work / "_ve_spec.json"
    spf.write_text(json.dumps(sp, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    t1 = time.time()
    env = {**os.environ, "NHM_SPEC": str(spf), "NHM_MEDIA": str(md), "NHM_W": str(W), "NHM_H": str(H)}
    r = subprocess.run([str(BIN), "render", "-o", str(out), "--renderer", os.environ.get("NHM_VE_RENDERER", "gpu")],
                       capture_output=True, text=True, env=env, errors="replace")
    if os.environ.get("NHANH_GIU") != "1":
        shutil.rmtree(md, ignore_errors=True)
        spf.unlink(missing_ok=True)
    if r.returncode or not out.exists():
        return False, ((r.stderr or "") + (r.stdout or ""))[-1200:]
    warn = [ln for ln in (r.stderr or "").splitlines() if "No match for" in ln or "font" in ln.lower() and "warn" in ln.lower()]
    if warn:
        print("   [!] nhamoi-ve:", "; ".join(sorted(set(warn))[:3]), flush=True)
    return True, f"tính {t1 - t0:.1f}s + vẽ {time.time() - t1:.1f}s"


# ---------------------------------------------------------------- dịch chương trình vẽ
def cai():
    """chép mã nhamoi-ve vào _cache/fframes/src/examples và dịch (cần Rust + mã fframes: scripts/fframes_thu.py cai)"""
    cargo = RUST / "cargo" / "bin" / ("cargo.exe" if os.name == "nt" else "cargo")
    if not cargo.exists() or not (SRC / "Cargo.toml").exists():
        print("Chưa có Rust / mã fframes — chạy trước: python scripts/fframes_thu.py cai")
        return 1
    me = ROOT / "scripts" / "nhamoi-ve"
    dst = SRC / "examples" / "nhamoi-ve"
    shutil.copytree(me, dst, dirs_exist_ok=True)
    ct = (SRC / "Cargo.toml").read_text(encoding="utf-8")
    if '"examples/nhamoi-ve"' not in ct:
        ct = ct.replace('    "examples/anamorphic-video",\n', '    "examples/anamorphic-video",\n    "examples/nhamoi-ve",\n', 1)
        (SRC / "Cargo.toml").write_text(ct, encoding="utf-8")
    env = {**os.environ, "RUSTUP_HOME": str(RUST / "rustup"), "CARGO_HOME": str(RUST / "cargo"),
           "PATH": f"{RUST / 'cargo' / 'bin'}{os.pathsep}{os.environ.get('PATH', '')}"}
    t = time.time()
    r = subprocess.run([str(cargo), "build", "--release", "-p", "nhamoi-ve"], cwd=SRC, env=env, capture_output=True, text=True, errors="replace")
    if r.returncode:
        print(r.stderr[-3000:])
        print("LỖI: dịch không được")
        return 1
    BIN_KHUNG.write_text("1080x1920 1920x1080\n", encoding="utf-8")  # bản này đọc NHM_W / NHM_H
    print(f"XONG: dịch {time.time() - t:.0f}s → {BIN}")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["cai"]:
        sys.exit(cai())
    ok, why = co_may()
    print("Vẽ nhanh (fframes):", "DÙNG ĐƯỢC" if ok else f"chưa dùng ({why})")
    sys.exit(0 if ok else 1)
