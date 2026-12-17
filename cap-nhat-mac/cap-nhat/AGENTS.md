# Hướng dẫn cho Codex, Google Antigravity (và trợ lý AI khác) — Nhamoi AI edit

Hướng dẫn CHÍNH của tool nằm trong **CLAUDE.md** (cùng thư mục này) và các file trong **huong-dan/**.
ĐỌC TOÀN BỘ CLAUDE.md TRƯỚC KHI LÀM và làm đúng theo đó — mọi chỗ ghi "Claude" là nói về bạn.
**ĐỌC HẾT `huong-dan/chat-luong.md` (chuẩn chất lượng chung) TRƯỚC KHI viết plan.json** — video của bạn phải đạt đúng chuẩn đó,
ngang bản Claude dựng. Mục 7 của file đó (tự kiểm tra) làm đủ trước khi báo xong.
Lệnh người dùng dán vào (vd "Đọc AGENTS.md (rồi CLAUDE.md…) rồi EDIT TỰ ĐỘNG TRỌN folder …" — tool soạn khi ⚙ Cài đặt chọn ChatGPT / Codex) làm y như CLAUDE.md mô tả: chạy liền các bước,
báo tiến độ bằng `tiendo.py`, tự soát, xuất video, ghi bao-cao.md.
**MỨC CHỦ ĐỘNG 1–5** (`python scripts/muc.py xem "<folder>"`, chi tiết `huong-dan/muc-chu-dong.md`): làm ĐỦ các bước của mức đó (mức 4–5: xem hết cảnh quay, viết ý đồ trước, tự chế thứ tool chưa có, nhiều vòng xem lại) — không tự hạ mức để làm nhanh.

## Khác biệt khi bạn là Codex (chạy thẳng trên máy người dùng, không có máy ảo)
- **Python của tool** (python hệ thống thiếu thư viện — đừng dùng). Chạy mọi lệnh từ thư mục gốc của tool:
  - Mac, bản cài: `runtime/python/bin/python3` · Mac máy phát triển (không có runtime/): `.venv/bin/python`
  - Windows: `runtime\python\python.exe`
  Chỗ nào CLAUDE.md viết `python scripts/...` = dùng lệnh python ở trên.
- **Việc nặng** vẫn gọi qua `scripts/nho_may.py` như CLAUDE.md (gửi việc cho giao diện qua thư mục `_cache/nho-may`, không cần
  mạng; giao diện chưa mở thì tự chạy tại chỗ — trên máy thật nên vẫn nhanh). In "Vẫn đang chạy… cho <mã>" thì gọi
  `nho_may.py cho <mã> "<folder>"` cho tới khi XONG. Bỏ qua các đoạn CLAUDE.md nói về máy ảo / chép sang môi trường khác để render.
- **Mạng:** hộp cát (sandbox) của Codex có thể chặn mạng. Tìm / tải ảnh stock, bản đồ: dùng `nho_may.py stocksearch`,
  `nho_may.py stock`, `nho_may.py bando` (giao diện đi mạng hộ). Lệnh nào vẫn cần mạng mà bị chặn → nói người dùng cho phép
  mạng / Full access cho thư mục này rồi chạy lại. Không tự tìm cách vượt hộp cát.
- **Xem ảnh** (sheet.jpg, check.jpg, _pick_*.jpg, ảnh phân tích video mẫu…): mở file ảnh bằng công cụ xem ảnh của bạn.
  Không xem được ảnh thì nói rõ với người dùng và dựa vào `soat.py`, `tranh_mat.py`, `tuong_phan.py` để tự kiểm tra.
- **Giới hạn:** chỉ ghi trong thư mục dự án (`cho-edit/<dự án>/`, hoặc thư mục dự án người dùng chỉ định) và `phong-cach/`.
  KHÔNG sửa mã nguồn của tool (scripts/, remotion/, gui/, editor/), CLAUDE.md, AGENTS.md, settings.json — trừ khi người dùng nhờ
  sửa tool. KHÔNG đọc / in key trong settings.json, kich-hoat.json, thư mục _ban-quyen/.
- Không dùng git (không commit / tạo nhánh) trong thư mục này. Không xoá video gốc của người dùng.
- **Trước khi báo xong** một dự án: chạy `scripts/kiem_tra_xong.py "<folder>"` (bằng python của tool) — "CHƯA ĐẠT" thì làm nốt
  từng mục rồi chạy lại tới khi "ĐẠT".
- Trả lời người dùng bằng tiếng Việt, ngắn gọn: xong mỗi dự án báo 1–2 dòng (đã thêm gì, chữ nào đã sửa, còn thiếu gì).
  Nhắc người dùng có thể tự chỉnh tiếp bằng nút ✂ Chỉnh sửa trong giao diện.

## Video dài ngang 16:9 (lệnh "VIDEO DÀI NGANG")
- Làm đúng `huong-dan/video-dai.md` (ghép MC + giọng → DE-BAI.md → bảng dựng → nhap → soát → render). Mọi lệnh `nho_may.py dai …`
  dùng python của tool như mục trên. Phải XEM các ảnh sheet / vua-thay / ungvien trước khi chọn cảnh; không xem được ảnh thì báo người dùng.

## Khi bạn là Antigravity (Google, agent Gemini — mở thư mục tool làm workspace)
Antigravity tự nạp file AGENTS.md này (luật workspace). Mọi mục "Khác biệt khi bạn là Codex" ở trên áp dụng y nguyên, thêm:
- Bạn chạy THẲNG trên máy người dùng: dùng terminal của Antigravity, chạy từ thư mục gốc tool, python của tool như mục trên
  (Mac máy phát triển: `.venv/bin/python`). Việc nặng vẫn qua `scripts/nho_may.py` (giao diện đang mở thì nó nhận việc; chưa mở
  thì chạy tại chỗ — trên máy thật vẫn nhanh).
- Để chế độ chạy lệnh terminal tự động (không hỏi từng lệnh) cho thư mục này; lệnh xoá file / ngoài thư mục tool thì vẫn hỏi.
- KHÔNG dùng trình duyệt của Antigravity để tìm ảnh / nhạc: dùng `nho_may.py stocksearch | stock | nhac | bando` của tool.
- Xem ảnh kiểm tra (`_work/check.jpg`, `sheet.jpg`, `fx/*/_thu.jpg`, `canh/*/_thu.jpg`, `_cache/font-mau.jpg`) bằng cách mở file ảnh
  — Gemini xem được ảnh; mỗi lần dựng thử PHẢI mở ảnh ra xem rồi mới làm tiếp.
- Không tạo "Artifact" kế hoạch dài chờ duyệt: lệnh "EDIT TỰ ĐỘNG TRỌN" = làm liền một mạch tới final.mp4 như CLAUDE.md.
- Phong cách mặc định là ✨ AI tự sáng tạo (huong-dan/sang-tao.md): chạy `scripts/dao_dien.py` lấy bảng nhịp, chữ tạp chí
  (`canh-ai/san/chu-tap-chi`), hiệu ứng Blender (`blender-fx/HUONG-DAN.md`) cho 1–3 khoảnh khắc, font trong kho 519 font
  (`scripts/font_moi.py`) — xem ảnh mẫu font trước khi dùng.

## Quy tắc cứng thêm cho Codex / ChatGPT (từ lần so sánh 27/11)
- **Làm bằng công cụ của tool, không tự viết đường dựng riêng.** KHÔNG tự viết script ffmpeg / PIL để ghép clip, ghép giọng đọc, cắt,
  dựng khung ảnh hay sinh plan.json hàng loạt. Ghép clip + giọng đọc: `thu-tu.txt` + `prepare` (xem huong-dan/voice.md, nhieu-clip.md).
  Viết plan.json bằng tay theo huong-dan/khoi.md. Script phụ trong `_work/` chỉ dùng để ĐO / KIỂM TRA, không để tạo hình.
- **Ảnh ngang phải phủ kín khung**: broll `fit: "cover"` + lia ngang `panFrom` / `panTo`. KHÔNG thu nhỏ ảnh đặt giữa nền màu.
- **Nguồn ảnh**: ảnh phối cảnh của dự án → không ghi nguồn trên hình (ghi trong bao-cao.md). Ảnh Creative Commons → để tool tự
  chèn dòng nhỏ ở góc (`stockurl --nguon` / Openverse), không tự đặt khối chữ ghi nguồn giữa màn hình.
- **Có nhạc nền** theo phong cách (`nho_may.py nhac`), trừ khi người dùng / nhac.json nói không.
- Chữ ở MỌI phong cách: để trống font / look / màu cho phong cách tự áp (chat-luong.md mục 4). soat.py còn dòng "CHUẨN: …" thì
  chưa được báo xong.
- Ảnh dự án tải không được (mạng chặn): tự tìm nguồn khác, không hỏi người dùng giữa chừng.
- Chi tiết các luật trên: huong-dan/chat-luong.md (mục 1–7).

