"""MỨC CHỦ ĐỘNG 1–5 của dự án (huong-dan/muc-chu-dong.md).
  python scripts/muc.py xem "<dự án>"        in mức đang áp dụng (muc.json của dự án → settings.json mucChuDong → 3) + tóm tắt việc phải làm
  python scripts/muc.py dat "<dự án>" <1-5>  ghi muc.json
"<dự án>" = đường dẫn thư mục, hoặc tên dự án trong thư mục làm việc (settings.json workspace, mặc định cho-edit/)."""
import json
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parent.parent
TEN = {1: "Nhanh", 2: "Chuẩn", 3: "Sáng tạo", 4: "Đạo diễn", 5: "Editor chuyên nghiệp"}
TOM = {
    1: "phong cách / khối có sẵn, dựng 1 lượt, --check 3–4 mốc rồi xuất.",
    2: "dao_dien.py + sheet.jpg, khối chọn theo nội dung, 1 vòng sửa.",
    3: "theo huong-dan/sang-tao.md: lớp ánh sáng, đồ hoạ tương tác cảnh, 1 khoảnh khắc chữ ký, 1–2 cảnh tự viết, ≥ 2 vòng xem.",
    4: "xem_canh.py --moi 2 → _work/so-canh.md; _work/y-do.md TRƯỚC khi dựng; ≥ 3 thứ tự chế gắn cảnh quay; intro riêng; ≥ 3 vòng xem.",
    5: "xem_canh.py --moi 1 (cảnh đắt từng khung) → so-canh.md + y-do.md; không khối nào bắt buộc, tự chế mọi thứ cần; thử 2 phương án "
       "mỗi khoảnh khắc chính; xem lại như khán giả (--video final.mp4 --moi 0.5), chưa đạt thì làm lại.",
}


def settings() -> dict:
    p = ROOT / "settings.json"
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except Exception:
        return {}


def folder(arg: str) -> Path:
    p = Path(arg)
    if p.is_dir():
        return p
    w = Path(settings().get("workspace") or ROOT / "cho-edit")
    if (w / arg).is_dir():
        return w / arg
    if (ROOT / "cho-edit" / arg).is_dir():
        return ROOT / "cho-edit" / arg
    sys.exit(f"Không thấy dự án: {arg}")


def muc_of(f: Path):
    """(mức, nguồn)"""
    try:
        m = int(json.loads((f / "muc.json").read_text(encoding="utf-8")).get("muc"))
        if 1 <= m <= 5:
            return m, "muc.json của dự án"
    except Exception:
        pass
    try:
        m = int(settings().get("mucChuDong") or 0)
        if 1 <= m <= 5:
            return m, "mặc định trong ⚙ Cài đặt"
    except Exception:
        pass
    return 3, "mặc định của tool"


def main():
    a = sys.argv[1:]
    if len(a) >= 2 and a[0] == "xem":
        f = folder(a[1])
        m, src = muc_of(f)
        dai = (f / "_work" / "dai").is_dir() or any(f.glob("kich-ban.*"))
        print(f"MỨC CHỦ ĐỘNG {m}/5 — {TEN[m]} ({src})")
        print("Việc phải làm:", TOM[m])
        if dai:
            print(f"Video dài: hiểu nội dung + intro, mở chương, cao trào, kết ở mức {m}; phần thân mức {max(1, m - 1)} (muc-chu-dong.md mục 3).")
        print("Chi tiết: huong-dan/muc-chu-dong.md")
    elif len(a) >= 3 and a[0] == "dat":
        f = folder(a[1])
        m = int(a[2])
        if not 1 <= m <= 5:
            sys.exit("Mức phải từ 1 đến 5")
        (f / "muc.json").write_text(json.dumps({"muc": m}), encoding="utf-8")
        print(f"Đã đặt mức chủ động {m}/5 — {TEN[m]} cho {f.name}")
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
