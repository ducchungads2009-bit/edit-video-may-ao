#!/usr/bin/env python3
"""MÔ TẢ YOUTUBE — file `mo-ta-youtube.txt` trong thư mục dự án (người dùng chỉ việc copy → dán khi đăng).

Claude viết phần chữ (tiêu đề, mô tả chuẩn SEO, chương, hashtag, thẻ — xem huong-dan/video-dai.md mục "Mô tả YouTube").
Script này CHỈ lo phần NGUỒN ẢNH: dựng lại từ đúng những ảnh / video đang dùng trong plan.json + assets/stock/_nguon.json,
nên luôn đủ và đúng kể cả khi người dùng thay / bỏ cảnh trong ✂ Chỉnh sửa. Chạy lại bao nhiêu lần cũng được.

  python scripts/mo_ta.py "<folder>"                 # cập nhật khối nguồn trong mo-ta-youtube.txt (tạo khung nếu chưa có)
  python scripts/mo_ta.py "<folder>" --in            # in ra màn hình
render.py tự gọi khi xuất và chép thêm "<tên dự án> - mô tả YouTube.txt" cạnh video trong thư mục xuất.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEN = "mo-ta-youtube.txt"
DAU = "━━━ NGUỒN HÌNH ẢNH ━━━"
CUOI = "━━━ HẾT NGUỒN ━━━"


def _fdir(folder: str) -> Path:
    d = Path(folder)
    return d if d.is_dir() else ROOT / "cho-edit" / folder


def nguon(f: Path) -> list:
    """dòng ghi nguồn cho mọi ảnh Openverse (CC) đang thật sự dùng trong plan.json"""
    try:
        plan = json.loads((f / "plan.json").read_text(encoding="utf-8"))
    except Exception:
        plan = {}
    try:
        ng = json.loads((f / "assets" / "stock" / "_nguon.json").read_text(encoding="utf-8"))
    except Exception:
        ng = {}
    dung = {Path(str(e.get("src") or "")).name for e in plan.get("elements") or [] if e and e.get("src")}
    out, thay = [], set()
    for k, v in ng.items():
        if Path(k).name not in dung:
            continue
        c = v.get("credit") if isinstance(v, dict) else str(v)
        pg = v.get("page") if isinstance(v, dict) else ""
        c = re.sub(r"^Ảnh\s*(:|·)\s*", "", (c or "").strip()).strip()
        if not c or c.upper().startswith(("CC", "PUBLIC")):  # không có tên tác giả
            c = "Không ghi tác giả" + (f" · {c}" if c else "")
        dong = f"• {c}" + (f" — {pg}" if pg else "")
        if dong not in thay:
            thay.add(dong)
            out.append(dong)
    return sorted(out)


def nhac(f: Path) -> list:
    """dòng ghi nguồn NHẠC NỀN đang dùng (plan.json "music"): video dài -> assets/dai/nhac/_nguon.json; video ngắn -> assets/nhac/_nguon.txt"""
    try:
        m = (json.loads((f / "plan.json").read_text(encoding="utf-8")).get("music") or {}).get("src") or ""
    except Exception:
        m = ""
    if not m:
        return []
    ten = Path(m).name
    out = []
    try:
        for x in json.loads((f / "assets" / "dai" / "nhac" / "_nguon.json").read_text(encoding="utf-8")).get(ten) or []:
            if x.get("credit"):
                d = "• " + re.sub(r"\s*\n\s*", " · ", x["credit"].strip())
            else:  # bài YouTube Audio Library giấy phép thường: không bắt buộc ghi công, vẫn ghi tên cho rõ
                d = f"• \"{x.get('ten') or 'không tên'}\" — Thư viện âm thanh YouTube (YouTube Audio Library)"
            if d not in out:
                out.append(d)
    except Exception:
        pass
    try:
        for ln in (f / "assets" / "nhac" / "_nguon.txt").read_text(encoding="utf-8").splitlines():
            if ln.startswith(ten + ":"):
                d = "• " + ln.split(":", 1)[1].strip()
                if d not in out:
                    out.append(d)
    except Exception:
        pass
    return out


def khoi(f: Path) -> str:
    ds = nguon(f)
    nh = nhac(f)
    dau = (f"Nhạc nền:\n" + "\n".join(nh) + "\n\n") if nh else ""
    if not ds:
        return f"{DAU}\n{dau}Hình minh hoạ: Pixabay (giấy phép Pixabay, không bắt buộc ghi nguồn).\n{CUOI}"
    return (f"{DAU}\n{dau}Video có dùng ảnh giấy phép Creative Commons (tác giả · giấy phép · nguồn):\n" + "\n".join(ds)
            + "\nCác hình minh hoạ khác: Pixabay.\n" + CUOI)


def cap_nhat(f: Path) -> Path:
    p = f / TEN
    k = khoi(f)
    if p.exists():
        s = p.read_text(encoding="utf-8")
        if DAU in s and CUOI in s:
            s = s[:s.index(DAU)] + k + s[s.index(CUOI) + len(CUOI):]
        else:
            s = s.rstrip() + "\n\n" + k + "\n"
    else:
        s = ("(Claude chưa viết phần mô tả — nhờ Claude: \"viết mô tả YouTube cho dự án này\")\n\n" + k + "\n")
    p.write_text(s, encoding="utf-8")
    return p


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    f = _fdir(a[0])
    p = cap_nhat(f)
    if "--in" in a:
        print(p.read_text(encoding="utf-8"))
    else:
        t = p.read_text(encoding="utf-8")
        mt = t[t.index("━━━ MÔ TẢ"):] if "━━━ MÔ TẢ" in t else t
        print(f"Đã cập nhật {p} ({len(nguon(f))} nguồn ảnh CC; phần mô tả ≈ {len(mt)} ký tự"
              + (" — QUÁ 5000, YouTube không nhận: rút gọn phần chữ" if len(mt) > 4900 else "") + ").")


if __name__ == "__main__":
    main()
