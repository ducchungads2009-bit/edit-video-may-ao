# MỨC CHỦ ĐỘNG 1–5 — AI làm việc như thế nào (đọc TRƯỚC khi lên dàn ý / bảng dựng)
(Trên Mac: `python` = `.venv/bin/python`. Chữ "bạn" = AI đang dựng: Claude, Codex, Antigravity…)

Mức chủ động KHÔNG phải phong cách đầu ra. Nó là CÁCH LÀM VIỆC: bỏ bao nhiêu công để hiểu nội dung, tự chế bao nhiêu, xem lại kỹ đến
đâu trước khi xuất. Người dùng chọn mức khi tạo dự án (form Dự án mới) hoặc đặt mặc định ở ⚙ Cài đặt.

## 0. Đọc mức của dự án
- `<dự án>/muc.json` → `{"muc": 1..5}`. Không có file → lấy `mucChuDong` trong settings.json (`python scripts/muc.py xem "<dự án>"`
  in ra mức đang áp dụng). Không có gì → mức 3.
- Người dùng nói thẳng trong lệnh ("làm mức 5", "làm nhanh thôi", "như editor chuyên nghiệp") → theo lời nói, ghi lại:
  `python scripts/muc.py dat "<dự án>" <n>`.
- Ghi mức đã làm vào đầu `bao-cao.md`. Mức càng cao càng tốn thời gian + lượt AI — đó là lựa chọn của người dùng, KHÔNG tự hạ mức
  để làm cho nhanh. Làm không nổi một bước (thiếu công cụ / máy yếu) → ghi rõ trong bao-cao.md, không lặng lẽ bỏ.
- Mức là SÀN, không phải trần: mức thấp vẫn được làm hơn nếu rẻ. Luật cứng của CLAUDE.md, chat-luong.md và sang-tao.md mục 5 áp dụng
  ở MỌI mức (đủ dấu tiếng Việt, vùng an toàn, đồng bộ tiếng–hình, không bịa số, ưu đãi có dấu * phải ghi chú thích…).

## 1. Bảng 5 mức (video NGẮN)
| | Hiểu nội dung | Dựng | Tự chế | Xem lại trước khi xuất | Ước lượng |
|---|---|---|---|---|---|
| **1 Nhanh** | brief + lời thoại | phong cách / khối có sẵn, 1 lượt | không | 1 lần `--check` 3–4 mốc | 5–10 phút |
| **2 Chuẩn** | + `dao_dien.py` (vai trò câu, từ nhấn) + sheet.jpg | khối chọn theo nội dung | không bắt buộc | 1 vòng sửa | 15–20 phút |
| **3 Sáng tạo** | + đề bài thiết kế (sang-tao.md mục 1) | theo sang-tao.md (lớp ánh sáng, đồ hoạ tương tác cảnh, 1 khoảnh khắc chữ ký) | 1–2 cảnh / hiệu ứng tự viết | ≥ 2 vòng (sang-tao.md 4g) | 30–45 phút |
| **4 Đạo diễn** | + xem TOÀN BỘ cảnh quay (`xem_canh.py`, ~1 khung / 2 s) → `_work/so-canh.md`; viết `_work/y-do.md` TRƯỚC khi dựng | khối có sẵn chỉ làm nền | ≥ 3 thứ tự chế gắn với CHÍNH cảnh quay | ≥ 3 vòng, mỗi vòng ghi lỗi đã sửa | 1–2 giờ |
| **5 Editor chuyên nghiệp** | + xem dày (~1 khung / 1 s, cảnh đắt xem từng khung), hiểu người xem, câu chuyện, cảm xúc | KHÔNG khối nào bắt buộc — mọi khối / mẫu / script chỉ là nguyên liệu | không giới hạn; thử 2 phương án cho mỗi khoảnh khắc chính | xem như khán giả trên toàn video + tự chấm, chưa đạt thì làm lại cả đoạn | 2–4 giờ+ |

## 2. Mức 4–5: bắt buộc từng bước
1. **Hiểu trước, dựng sau.** Đọc brief, lời thoại / kịch bản. Chạy `python scripts/xem_canh.py "<dự án>" --moi 2` (mức 5: `--moi 1`) và XEM
   hết các trang ảnh. Ghi `_work/so-canh.md`: mỗi clip / đoạn → ai, đang làm gì, cảm xúc, chất lượng hình (nét, rung, sáng), khoảnh khắc
   ĐẮT (giây), chỗ hỏng không dùng. Mức 5: cảnh đắt xem từng khung (`--tu --den --moi 0.2`).
2. **Ý đồ dựng** `_work/y-do.md` (trước plan): thông điệp 1 câu; người xem là ai, xem ở đâu (TikTok / YouTube / màn hình sự kiện);
   cấu trúc (intro · thân · cao trào · kết) với thời lượng; 3–5 KHOẢNH KHẮC CHỮ KÝ — mỗi cái: giây, ý tưởng hình ảnh, vì sao đúng chỗ
   đó, làm bằng gì; nhạc + nhịp; bảng màu + chữ. Ý tưởng hỏi "editor giỏi nhất sẽ làm gì ở đây", KHÔNG hỏi "tool có khối gì".
3. **Intro là việc riêng**: 3–5 giây đầu phải có ý đồ, cú đập đúng phách, không mở bằng chữ chip trơn.
4. **Tự chế** cái chưa có (mục 4). Ý tưởng cần thứ tool chưa hỗ trợ → tự làm từ nguyên liệu, KHÔNG đổi ý tưởng cho vừa khối có sẵn.
   Ví dụ đã làm thật (HomeTour 17/12): chữ nằm sau người ở khung ngang (tool chưa hỗ trợ → tự tách người từ ảnh tĩnh + cảnh canhAI
   nhiều lớp); số "4" khoét lộ video rồi bay xuyên qua số; bảng tạp chí số đếm trượt vào nửa khung; chữ bám theo tờ hồ sơ.
5. **Thử phương án** (mức 5): khoảnh khắc chính làm 2 cách, chụp ảnh cùng giây, chọn bằng mắt, ghi lý do.
6. **Vòng xem lại** (mục 5) — chưa đạt thì không xuất.
7. **Báo cáo** trong bao-cao.md: đã hiểu nội dung thế nào, ý đồ, những gì tự chế (file nào), cái gì đã thử rồi bỏ + vì sao, giới hạn còn lại.

## 3. Video DÀI (video_dai.py) — dồn sức đúng chỗ
Xem dày và tự chế ở MỌI đoạn của video 15–30 phút là quá sức và khán giả không cần. Mức chủ động của video dài áp dụng như sau:
| Phần | Mức áp dụng |
|---|---|
| Hiểu nội dung: đọc kỹ kịch bản → `_work/dai/ban-do.md` (chương, ý chính, cao trào, chỗ người xem dễ bỏ đi, nhân vật / địa danh / con số) + sổ tư liệu (ảnh, cảnh quay, tư liệu riêng có gì) | ĐỦ mức đã chọn |
| Intro (30–60 s đầu), mở đầu mỗi chương, 2–3 cao trào, kết + kêu gọi | ĐỦ mức đã chọn (mức 4–5: tự chế, thử phương án) |
| Phần thân còn lại | mức − 1 (mức 5 → 4, mức 4 → 3…; tối thiểu 1): mẫu explainer / kho cảnh / canhAI điền đúng nội dung |
| Xem lại | đoạn đỉnh: dày như mức đã chọn; phần thân: ~1 khung / 3 s (`render.py --check` nhiều mốc hoặc `xem_canh.py` trên bản nháp) |
Ước lượng video 15–20 phút: mức 1–2: 30–60 phút · mức 3: 1–2 giờ · mức 4: 3–4 giờ · mức 5: nửa ngày trở lên.
Mức 4–5 ghi `_work/dai/y-do.md` (như mục 2 bước 2, theo chương) trước khi viết bảng dựng.

## 4. Nguyên liệu được phép dùng để tự chế (mức 3+)
Tự chế xong PHẢI đưa về khối của tool để render.py và trình chỉnh sửa vẫn dùng được — không tự xuất video bằng pipeline ffmpeg riêng:
- **Cảnh HTML tự viết** — khối `canhAI` (canh-ai/HUONG-DAN.md): canvas 2D, Three.js, GSAP + plugin, SVG; ảnh / video tĩnh của dự án chép vào
  `canh/<tên>/`. Khung ngang: `data-width="1920" data-height="1080"` VÀ khối plan có `"w": 1920, "h": 1080` (thiếu → bị cắt như khung dọc).
- **Chuỗi khung tự vẽ** — khối `blenderFx` (thư mục `fx/<tên>/` webp / png RGBA + fx.json): vẽ bằng Python (OpenCV, numpy, Pillow, cairo),
  Blender (blender-fx/), hay bất kỳ cách nào ra được chuỗi ảnh trong suốt.
- **Kiểu hiệu ứng mới** cho công cụ có sẵn: `chu-fx/<kiểu>.py` (chữ VFX), `bam-fx/<kiểu>.py` (bám vật) — xem HUONG-DAN.md trong mỗi thư mục.
- **Mô hình có trong `models/`**: RVM tách người (`python scripts/tach_anh.py` cho 1 khung bất kỳ, mọi khung hình), MediaPipe selfie
  multiclass (tóc / da / quần áo), mặt (YuNet, FaceLandmarker), bàn tay (hand_landmarker); OpenCV dò vật (bam_vat.py).
- **Âm thanh**: public/sfx (tiếng thật), `nhip.py` (phách nhạc), `sfx.py`. **Font**: `font_moi.py` (font Google có tiếng Việt).
- Script tự viết để ở `<dự án>/_work/tu-che/` (kèm 1 dòng mô tả đầu file). Sửa lõi tool (scripts/, remotion/) chỉ khi người dùng đồng ý.

Kỹ thuật đã làm thật, dùng lại được (HomeTour 17/12 — `cho-edit/hometour-ocean-park-ngang/canh/`):
- **Dừng hình tách người**: `tach_anh.py` → nền (xám + phủ màu tối) · chữ lớn · lớp mọi người (cùng màu nền, che chữ) · viền trắng · nhân vật
  chính màu thật. Nhân vật chính = hộp quanh người + loại đầu khán giả phía trước bằng elip + mờ đáy; viền không vẽ ở mép bị che.
- **Số / chữ khoét lộ video**: canvas phủ màu, `globalCompositeOperation = 'destination-out'` vẽ chữ → video hiện trong lòng chữ; phóng ×8 = bay xuyên qua.
- **Chữ trồi theo mặt nạ**: clip từng dòng, chữ đi từ dưới lên (outExpo), lệch nhau 0,03–0,09 s.
- **Khối màu quét sau từ nhấn**: hộp màu chạy trái → phải, phần chữ trong hộp đổi màu (clip 2 lần).
- **Bảng tạp chí trượt nửa khung** + số đếm lên + chú thích "*Theo điều kiện của chương trình".

## 5. Vòng xem lại (mức 2+; mức 4–5 bắt buộc đủ số vòng)
- Chụp: `python scripts/render.py "<dự án>" --check <giây,…>` ở MỌI giây đỉnh (lúc chữ hiện đủ, lúc hiệu ứng đẹp nhất) + giữa mỗi đoạn.
  Mức 5 sau khi xuất: `python scripts/xem_canh.py "<dự án>" --video final.mp4 --moi 0.5` xem lại như khán giả.
- Tự chấm như đạo diễn khó tính, từng ảnh: chữ đủ dấu? dấu dưới (Ạ, Ẹ, Ặ) có bị người / vật che? đọc kịp không? chồng chữ? chữ chạy
  ra ngoài khung? có chỗ nào "nhạt" (chữ chip trơn, khung trống không ý đồ)? cú đập có đúng phách? màu có cùng một hệ?
- Lỗi hay gặp khi tự chế: canvas đo chữ trước khi font tải (dùng `document.fonts.load(font, '<chuỗi có cả chữ Latin lẫn có dấu>')` — chỉ
  chuỗi có dấu thì chỉ tải phần chữ Việt); runtime `VideoScene.ease` chỉ có inCubic, outCubic, inOutCubic, outBack, outExpo, linear;
  cảnh khung ngang thiếu w/h; khung ngang chưa hỗ trợ `behind` (tự chế như mục 4).
- Bị người dùng chê "nhạt / hiền / đơn giản" → đổi CÁCH (ý tưởng khác, kỹ thuật khác), không chỉ chỉnh thông số (to hơn, nhanh hơn).

## 6. Sửa lại / đổi phong cách / thêm đồ hoạ trên dự án ĐÃ phân tích — KHÔNG phân tích lại từ đầu
Phần HIỂU NỘI DUNG đã nằm trong file của dự án — đọc lại file, không xem lại toàn bộ cảnh quay:
`_work/so-canh.md` (sổ cảnh), `_work/y-do.md` (ý đồ), `bao-cao.md`, `_work/transcript.txt` / `words.json`, `_work/dao-dien.md`,
`_work/xem-canh/` (trang ảnh đã có), `_work/bam/*.json` (vật đã dò), `_work/tach/` (người đã tách), `canh/`, `fx/` (đồ tự chế dùng lại được).
- Đổi phong cách / thêm đồ hoạ: giữ phần hiểu nội dung; chỉ viết lại PHẦN Ý ĐỒ bị đổi trong y-do.md (ghi "Bản 2: …"), làm mới khối cần đổi.
- Chỉ XEM LẠI những đoạn bị đổi (render.py --check đúng các giây đó) + 1 lượt nhìn toàn video ở mức 4–5.
- Xem lại cảnh quay chỉ khi: có clip mới, đổi thứ tự / cắt khác, hoặc sổ cảnh thiếu thông tin cần cho ý tưởng mới (xem đúng đoạn đó, ghi bổ sung vào so-canh.md).
- Trước khi sửa: lưu plan cũ `_work/plan-<tên bản>.json` để người dùng quay lại được.
- Mức 1–3 chưa có so-canh.md / y-do.md: dùng transcript, sheet.jpg, bao-cao.md, plan.json cũ; ghi tóm tắt hiểu biết vào `_work/so-canh.md` để lần sửa sau dùng.
