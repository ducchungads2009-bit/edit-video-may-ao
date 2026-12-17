# Cập nhật từ máy Mac → máy Windows (17/12/2026)

Nhánh này KHÔNG dùng cho máy ảo (đừng gộp vào main). Thư mục `cap-nhat/` = mọi file của tool trên Mac (`~/Movies/video-tool`) đã đổi
sau gói đầy đủ Windows 2026.12.15, giữ đúng đường dẫn trong thư mục tool. Danh sách: `DANH-SACH.txt`.

## Có gì mới (Mac 16–17/12)
- **Mức chủ động 1–5** (`huong-dan/muc-chu-dong.md`, `scripts/muc.py`, `xem_canh.py`, `tach_anh.py`, ô chọn trong form Dự án mới / trang dự án / ⚙ Cài đặt, `muc.json`).
- **129 mẫu explainer** (`canh-ai/ev/`, lệnh `canh_ai.py ev …`), font tiếng Việt cho mẫu, tranh khắc (`khac-anh.js`).
- **Form brief** "🧩 Điền theo mẫu brief" (gui/index.html, gui.py lưu brief.json).
- VFX bám vật / chữ VFX / đổi áo / săn khoảnh khắc (`bam_vat.py`, `chu_vfx.py`, `doi_ao.py`, `san_vfx.py`, `bam-fx/`, `chu-fx/`).
- Video dài: nhạc nền theo chương (`kho-nhac/` — chỉ có danh sách, **file nhạc KHÔNG đưa lên GitHub** vì bản quyền YouTube Audio Library;
  lấy từ gói `NhamoiAI-Windows-cap-nhat-2026.12.17.zip` đã gửi), tiếng đời thường `public/sfx/khong-khi/`, `video_dai.py`, `mo_ta.py`.
- Lớp ánh sáng, hạn chế khung bo tròn, khung hình tự vẽ, sáng tạo hết lặp font, trình chỉnh sửa build lại (`gui/editor/`).

## Cách cài trên Windows — GỘP, KHÔNG CHÉP ĐÈ MÙ
Máy Windows có sửa riêng 16–17/12 (chat "video giá vàng"): vẽ nhanh trên Windows (Vulkan), giới hạn bộ giải mã (hết RAM), hàng chờ
mới, nhớ đồ hoạ, xuất nhiều video, ô "Tự xuất video khi xong", mã hoá NVENC cho khúc đồ hoạ, ưu tiên thấp, `dohoa.js`, lệnh chẩn đoán,
`hieu_suat.py`, cảnh báo dựng chậm. Các file đó Mac KHÔNG có trong gói này: `hf_engine.py`, `dung_nhanh.py`, `fframes_thu.py`,
`render.py`, `canh-ai/runtime/*` → giữ nguyên bản Windows.

File CÓ trong gói mà Windows cũng đã sửa → phải GỘP từng chỗ (giữ phần Windows + thêm phần Mac), không chép đè:
- `scripts/gui.py`, `scripts/nho_may.py` (hàng chờ, xuất nhiều video, relay mới của Windows ↔ relay `muc`/`ev`/VFX của Mac)
- `gui/index.html` (ô Tự xuất, nút 📦 Xuất nhiều video ↔ form brief, ô Mức chủ động, mucCmd)
- `scripts/ve_nhanh.py` (đường Windows/Vulkan ↔ bản Mac có lớp ánh sáng đi Chrome)
- `scripts/canh_ai.py` (lệnh chẩn đoán Windows ↔ `ev`, sửa lint, build_lib copytree)
- `huong-dan/video-dai.md`, `CLAUDE.md` (dòng hướng dẫn Windows ↔ dòng Mức chủ động / explainer)
- `scripts/video_dai.py` (nếu Windows đã sửa)
Cách làm: sao lưu `_ban-cu\truoc-gop-mac-2026.12.17\`, với mỗi file trên so 3 chiều (bản gói 15/12 làm gốc ↔ bản Windows ↔ bản Mac),
gộp tay; các file còn lại chép thẳng. Sau đó: `npm install` nếu package.json đổi, `python scripts/canh_ai.py lib`, `py_compile`
mọi .py đã đổi, `node --check` phần script của gui/index.html, tắt/mở lại giao diện, chạy thử 1 lần xuất.
`cap_nhat.py` / `CAP-NHAT.bat` ở đây là bộ cài chép đè — CHỈ dùng nếu máy Windows chưa có sửa riêng nào.
