"""Cập nhật Nhamoi AI edit trên Windows từ gói NhamoiAI-Windows-cap-nhat-*.zip (CAP-NHAT.bat gọi).
Chép cap-nhat\\* đè vào thư mục tool, cất bản cũ vào _ban-cu\\truoc-cap-nhat-<ngày giờ>\\, không đụng settings.json / dự án / bản quyền.
package.json đổi → npm install. Xong thì xoá thư mục cap-nhat\\.
"""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa
        pass

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "cap-nhat"
KHONG = {"settings.json"}
if not SRC.is_dir():
    sys.exit("Không thấy thư mục cap-nhat\\ — giải nén gói VÀO thư mục tool trước (chọn ghi đè).")
if not (ROOT / "scripts").is_dir():
    sys.exit("Thư mục này không phải thư mục tool (không có scripts\\). Giải nén gói vào đúng thư mục tool.")

bk = ROOT / "_ban-cu" / ("truoc-cap-nhat-" + time.strftime("%Y.%m.%d-%H%M"))
n_moi = n_thay = 0
doi = []
for f in sorted(SRC.rglob("*")):
    if f.is_dir():
        continue
    rel = f.relative_to(SRC)
    if rel.as_posix() in KHONG or rel.parts[0] in ("_ban-quyen", "cho-edit"):
        continue
    dst = ROOT / rel
    if dst.exists():
        try:
            if dst.stat().st_size == f.stat().st_size and dst.read_bytes() == f.read_bytes():
                continue
        except OSError:
            pass
        (bk / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dst, bk / rel)
        n_thay += 1
    else:
        n_moi += 1
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(f, dst)
    doi.append(rel.as_posix())
print(f"Đã cập nhật {len(doi)} file ({n_moi} mới, {n_thay} thay — bản cũ ở {bk if n_thay else 'không có'})")

if "package.json" in doi or "package-lock.json" in doi:
    npm = ROOT / "runtime" / "node" / "npm.cmd"
    npm = str(npm) if npm.exists() else (shutil.which("npm.cmd") or shutil.which("npm") or "")
    if npm:
        print("Thư viện dựng video đổi → npm install (vài phút)…", flush=True)
        env = dict(os.environ)
        env["PATH"] = os.pathsep.join([str(ROOT / "runtime" / "node"), str(ROOT / "runtime" / "ffmpeg" / "bin"), env.get("PATH", "")])
        r = subprocess.run([npm, "install", "--no-audit", "--no-fund"], cwd=ROOT, env=env)
        print("npm install xong" if r.returncode == 0 else "[!] npm install lỗi — kiểm tra mạng rồi bấm lại CAP-NHAT.bat")
    else:
        print("[!] Không thấy npm — chạy lại cai-dat.bat để cài thư viện dựng video")

# thư viện cảnh AI (font, runtime mẫu explainer) dựng lại theo file mới
try:
    subprocess.run([sys.executable, str(ROOT / "scripts" / "canh_ai.py"), "lib"], cwd=ROOT, check=False)
except Exception as e:  # noqa
    print("[!] canh_ai.py lib:", e)

shutil.rmtree(SRC, ignore_errors=True)
print("\n==== CẬP NHẬT XONG — mở lại app Nhamoi AI edit ====")
