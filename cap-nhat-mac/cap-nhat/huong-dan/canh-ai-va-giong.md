# Cảnh AI, video không clip, giọng Việt VieNeu, bộ dựng HyperFrames (cập nhật 29/11/2026)

Việc nặng vẫn chạy qua `python scripts/nho_may.py <việc> "<folder>" …` (máy thật):
`canhai thu|moi|kiem`, `videoai`, `tts` — ví dụ bên dưới ghi lệnh gốc, gọi qua nho_may nếu giao diện đang mở.

## Giọng đọc AI tiếng Việt chạy trên máy — VieNeu (25 giọng)
- `python scripts/nho_may.py tts "<folder>" "câu cần đọc" --giong "vn:Hải Đăng"` (= `tts.py "<folder>" "câu" --giong vn:<tên>`).
  Danh sách: `python scripts/tts.py ds`. Nam: Hải Đăng, Thiện Minh (kể chuyện), Quốc Tuấn; nữ: Trúc Ly, Ngọc Huyền, Mai Anh (tin tức);
  miền Nam: Thùy Dung, Minh Triết… Tự nhiên hơn `nu1`/`nu2`; vẫn dùng được giọng API (tts_api.py) như cũ.
- Lần đầu cài ~250MB vào `_cache/vieneu-lib` + tải mô hình ~600MB (huggingface.co → bản sao GitHub nhánh `vieneu-model` →
  hf-mirror.com). Có mô hình rồi thì chạy không cần mạng. Lỗi hết → tự đọc `nu1`, báo cáo ghi rõ giọng thực tế.
- GIỌNG CỦA CHÍNH NGƯỜI DÙNG: file ghi âm mẫu 10–20 giây nói rõ, không nhạc → chép thành `<du-an>/giong-mau.<đuôi>` →
  `--giong "mau:giong-mau.<đuôi>"`. CHỈ giọng của chính người dùng hoặc người đã đồng ý; không bắt chước người khác.

## VIDEO KHÔNG CẦN CLIP GỐC — `scripts/video_ai.py`
1. `python scripts/nho_may.py videoai "<du-an>" --kich-ban "<file .txt hoặc chữ>" --giong "vn:Hải Đăng"` (mỗi dòng = 1 câu;
   `--giong khong --giay 20` = không lời; `--nen "#0B0B0D"` màu nền; `--khung 1:1`). Tự đọc từng câu → `voice.wav` → prepare
   (CHỈ TIẾNG) → `cau.json` (mốc từng câu), phụ đề đúng chữ kịch bản.
2. Mỗi câu = 1 cảnh: cảnh AI kín khung cho mở / kết, thẻ ở giữa đặt trên NỀN (ảnh dự án thật phủ kín + lia, cảnh `mau-nuoc`
   `"chu": false`, hoặc stock video). Không để nền trơn.
3. `captions: true`; nền sáng → `"style": {"captions": {"stroke": 7, "strokeColor": "#2B2620"}}`. Mẫu đầy đủ: `samples/khong-clip-plan.json`.

## CẢNH AI — khối `canhAI` (đồ hoạ tự viết bằng code, cách làm của LumReels)
Khi khối có sẵn không làm được (mở đầu thương hiệu, bảng giá / tiến độ thanh toán động, tranh màu nước tự vẽ, infographic, kết bài
có nút gọi…): viết 1 cảnh HTML/SVG/Canvas/Three.js rồi chèn như mọi khối. ĐỌC HẾT `canh-ai/HUONG-DAN.md` trước khi viết.
- 104 MẪU (bản mô tả: màu, font, bố cục, nhịp, cách dựng): `python scripts/canh_ai.py ds [--nhom bds|ads|faceless] [--tim "<từ>"]`,
  `canh_ai.py xem <id>`. Đơn edit nội bộ có dòng "Mẫu cảnh AI: 014 …" → dựng đúng các mẫu đó (`--mau <số>`), điền nội dung dự án.
- CẢNH DỰNG SẴN (chỉ đổi `data`, ưu tiên dùng trước): `canh_ai.py san`; tạo `canh_ai.py moi "<du-an>" <tên> --san <cảnh>`:
  `mau-nuoc` (mở/kết BĐS cao cấp), `art-deco`, `du-lich`, `bauhaus` (khoe 1–3 con số), `the-tin-rao` (giá + nút gọi),
  `bieu-do-vay` (tiến độ thanh toán), `tuyen-tien-ich` (vị trí → tiện ích), `tin-nhan` (câu hỏi khách), `terminal` (tăng giá theo năm).
- Tự viết: `canh_ai.py moi "<du-an>" <ten> [--mau <id>] [--giay 6] [--nen trong|mau]` → `canh/<ten>/index.html`.
- Xem thử: `python scripts/nho_may.py canhai "<du-an>" thu <ten>` → `canh/<ten>/_thu.jpg` — MỞ RA XEM.
- Soát: `canh_ai.py kiem "<du-an>"` (soat.py tự gọi).
- Khối: `{"type": "canhAI", "start", "end", "canh": "canh/<ten>", "data": {…}, "from"?, "speed"?, "fit": "cover"|"contain",
  "fadeIn"?: 0.25, "fadeOut"?: 0.25, "opacity"?, "z"?, "sfx"?}`. Nền trong suốt = lớp phủ trên video; nền màu = chèn kín khung.
- BỘ PHONG CÁCH CÓ CẢNH AI ĐI KÈM: Sang trọng màu nước · Art Deco vàng kim · Du lịch cổ điển · Bauhaus số liệu
  (`phongcach.py xem "<bộ>"` in cảnh nào cho mở / kết / giá / tiến độ / vị trí).

## THƯ VIỆN 129 MẪU EXPLAINER (17/12/2026) — `canh-ai/ev/`
- Cảnh kín khung vẽ bằng code theo phong cách các kênh explainer lớn (Vox, Kurzgesagt, Fern, LEMMiNO, OverSimplified, 3Blue1Brown…),
  8 nhóm: sản phẩm · video ngắn viral · AI/công nghệ · điều tra/vụ án · kinh doanh/tiền/bản đồ · cách mọi thứ vận hành (3D) · tâm lý/sách · tiểu luận.
- Dùng cho mọi chủ đề, khung 16:9 và 9:16; một video dùng được nhiều mẫu. `canh_ai.py ev ds [--nhom NN] [--tim …]` → `ev thu <id>` →
  `ev moi "<dự án>" <tên> <id>` → viết lại chữ / số / thời lượng → `canh_ai.py thu` → khối `canhAI` `"canh": "canh/<tên>"`.
- Font tiếng Việt: tự đổi Georgia / Arial / Impact / Menlo / Comic Sans… sang font có dấu. Chi tiết: `canh-ai/ev/HUONG-DAN.md`.

## Âm thanh tự động khi xuất
- NHẠC NHƯỜNG LỜI: nhạc nền (`"bgm": true`) giữ volume khi có người nói, tự to ×1,8 ở khoảng lặng ≥ 0,8s. Tắt `"musicDuck": false`.
- ĐỘ TO CHUẨN −14 LUFS cho bản xuất cuối. Tắt `"loudness": false`.

## Bộ dựng HyperFrames (mặc định) — không cần giấy phép công ty của Remotion
- Mọi khối trong `remotion/src` giữ nguyên, dựng bằng HyperFrames qua `scripts/hf_engine.py` (nhanh hơn Remotion 1,3–3 lần).
- Quay lại Remotion: settings `"renderEngine": "remotion"`. Số luồng: settings `"renderConcurrency"` hoặc biến `HF_WORKERS`.
- Lỗi trong khối báo rõ "Lỗi khi dựng khung N: …". Trình chỉnh sửa (xem trước trong giao diện) vẫn dùng Remotion Player.
