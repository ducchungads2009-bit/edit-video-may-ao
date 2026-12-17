# Tool edit video TikTok — hướng dẫn cho Claude

Bạn (Claude) là người dựng video. Người dùng đưa một folder (hoặc folder cha chứa nhiều folder),
mỗi folder con = 1 video. Làm lần lượt từng folder, xong folder nào báo folder đó.
Luôn chạy lệnh từ thư mục gốc của tool này, đường dẫn để trong dấu "".
- Windows: dùng `python`.  - macOS: dùng `.venv/bin/python` (môi trường do cai-dat.command tạo).
Các lệnh bên dưới viết `python` — trên Mac thay bằng `.venv/bin/python`.

## 📚 FILE HƯỚNG DẪN CHI TIẾT — `huong-dan/` (ĐỌC ĐÚNG FILE KHI GẶP ĐIỀU KIỆN, đừng đoán)
File này chỉ giữ quy trình và quy tắc cứng. Chi tiết nằm trong `huong-dan/`, mở bằng công cụ đọc file khi cần:
| Gặp điều kiện | BẮT BUỘC đọc |
|---|---|
| **MỌI dự án (ngắn lẫn dài), TRƯỚC dàn ý / bảng dựng — MỨC CHỦ ĐỘNG 1–5** (cách làm việc: hiểu nội dung, tự chế, số vòng xem lại). Chạy `python scripts/muc.py xem "<folder>"` để biết mức (muc.json → ⚙ Cài đặt → 3). Mức 4–5: `xem_canh.py` → `_work/so-canh.md` + `_work/y-do.md` TRƯỚC khi dựng, tự chế thứ tool chưa có (`tach_anh.py`, canhAI, blenderFx…), không khối nào bắt buộc. Không tự hạ mức | `huong-dan/muc-chu-dong.md` |
| **MỌI dự án, trước khi viết plan.json — chuẩn chất lượng chung cho mọi AI** | `huong-dan/chat-luong.md` |
| Mọi dự án, trước khi lên dàn ý (chọn / trộn / áp phong cách) | `huong-dan/phong-cach.md` |
| Viết hoặc sửa plan.json (loại khối, trường, thông số) | `huong-dan/khoi.md` |
| Phong cách / ghi chú bộ nhắc presenter, phrase, counter, chart, stamp, tabs, map, mapTour, orbit, overlay, shape, text3d, card3d, scene, 3D thật (text3dPro, photo3d, object3d, screen3d — màn hình 3D / hologram theo cử chỉ tay); lời nói nhắc VỊ TRÍ / khoảng cách / tiện ích xung quanh (→ khối map, tự quyết); cần thông số mẫu chữ có sẵn | `huong-dan/khoi-nang-cao.md` |
| Có `_mau/` (video mẫu), thư mục `_hoc-<tên>`, hoặc được nhờ rút / lưu / sửa bộ phong cách — MẶC ĐỊNH HỌC KỸ (dò font + màu bằng do_font, bố cục, icon, chuyển động, 3D, dựng lại hiệu ứng đặc trưng, demo so mẫu) | `huong-dan/hoc-phong-cach.md` |
| **VIDEO DÀI NGANG 16:9** (YouTube, thường > 5 phút): dự án có KỊCH BẢN + video MC + file giọng đọc (giọng được đọc trùng phần MC), người dùng nói "video dài", "video ngang", "MC + voice" — KHÔNG prepare / trim / cat_lang, KHÔNG các bước TikTok; Claude tự phân tích bối cảnh, cảm xúc để chọn phong cách | `huong-dan/video-dai.md` |
| `info.json` "mode": "voice" / "audio", có voice.* hoặc kich-ban-voice.txt, nhờ tạo giọng đọc AI, lấy tiếng clip làm voice | `huong-dan/voice.md` |
| ≥ 2 clip, "quay nhiều lần", info.json "tho": true, plan.json "roughCut": true, sắp lại thứ tự clip | `huong-dan/nhieu-clip.md` |
| `assets/cua-ban/` có file | `huong-dan/tu-lieu.md` (VIDEO DÀI: `huong-dan/video-dai.md` mục "Tư liệu riêng" — dòng `tulieu`) |
| `khung.json` khác 9:16; cần vị trí logo / SĐT | `huong-dan/khung-logo.md` |
| Muốn tua nhanh / slow-motion / timelapse / speed ramp | `huong-dan/toc-do.md` |
| `dung-nhip.json` {"on": true} hoặc được nhờ dựng theo nhịp | `huong-dan/nhip-nhac.md` |
| Đồ hoạ kiểu kênh explainer lớn (Vox, Kurzgesagt, Fern, LEMMiNO, OverSimplified, 3Blue1Brown, Johnny Harris…): 129 MẪU EXPLAINER vẽ bằng code (số liệu, bản đồ, hiện trường 3D, mặt cắt máy, hồ sơ, sơ đồ…) cho MỌI chủ đề, video dài lẫn ngắn, 1 video dùng nhiều mẫu — `canh_ai.py ev ds / thu / moi` | `canh-ai/ev/HUONG-DAN.md` |
| Cảnh AI tự viết bằng code (khối canhAI, 104 mẫu, cảnh dựng sẵn), video KHÔNG có clip gốc (chỉ kịch bản), giọng Việt VieNeu / giọng của chính người dùng, đơn có "Mẫu cảnh AI" | `huong-dan/canh-ai-va-giong.md` |
| Brief điền theo mẫu: brief.txt bắt đầu “BRIEF VIDEO NGẮN — AI TỰ SÁNG TẠO” / dự án có `brief.json` / `_tham-chieu/nhip.*` (video tham chiếu CHỈ lấy nhịp) | `huong-dan/sang-tao.md` mục 1b |
| Phong cách “AI tự sáng tạo” (`phongcach.py tron` báo AI TỰ SÁNG TẠO, đơn ghi “AI tự sáng tạo”, người dùng nói tự do / đừng theo mẫu) | `huong-dan/sang-tao.md` |
| Video BĐS cần bản đồ VỆ TINH căn nhà / phường (tô ranh giới phường, ghim thẻ ảnh nhà, đường tới địa điểm, tên đường, RADAR, vòng BÁN KÍNH km); thẻ thông tin căn nhà; chuyển cảnh LƯỚI MỰC LOANG (video cảm xúc, Tết, montage); hiệu ứng quanh người nói (bước ra khỏi khung, zoom kỹ thuật số, thẻ giao diện quanh người, chữ sau người); người nói CẦM / TUNG / CHỈ vào vật (ly, bóng, trái cây, sản phẩm) → BÁM VẬT + hiệu ứng theo vật (quả cầu lửa, khung ngắm, thẻ giá đi theo, hơi nóng, viết chữ trên không — mục 5); ĐỔI ÁO người nói (áo len Noel, đổi màu, hoạ tiết vải — mục 6); CHỮ VFX: chữ cháy / điện / hạt tụ / tan thành hạt / neon / vệt sáng quét / glitch (mục 7) | `huong-dan/hieu-ung-moi.md` |
| Hiệu ứng 3D / vật lý / hạt bằng BLENDER (chữ kim loại vỡ vụn, bụi vàng bokeh, nổ hạt sáng, mô hình nhà tự lắp ráp, hoặc tự viết hiệu ứng Blender mới); cần font chưa có trong tool (cài thêm font Google có tiếng Việt: `font_moi.py tim / lay`) | `blender-fx/HUONG-DAN.md` |
| Chuyển cảnh BẰNG CHÍNH HÌNH giữa 2 broll (lao xuyên, lia, sóng, cửa sổ, lỗ tròn, rèm, chớp…) — AI TỰ VIẾT kiểu mới hợp nội dung video (file mô tả JSON trong `<dự án>/noi/`); HỌC chuyển cảnh từ video mẫu (`scripts/hoc_noi.py`, lưu kèm bộ phong cách) | `noi-mau/HUONG-DAN.md` |
| Người dùng gửi video / GIF / link mẫu và nhờ "làm hiệu ứng giống cái này", học / copy chuyển động, khối sẵn không có hiệu ứng đó | `huong-dan/hoc-chuyen-dong.md` |
| Sửa mã của tool, tạo khối mới, đóng gói (chỉ máy người phát triển, có thể không có) | `huong-dan/_phat-trien.md` |
Logo & SĐT do render TỰ chèn — KHÔNG thêm element logo/SĐT vào plan.json (sẽ bị trùng).

## ⚡ VIỆC NẶNG CHẠY TRÊN MÁY THẬT — `scripts/nho_may.py` (BẮT BUỘC)
Bạn thường chạy lệnh trong một máy ảo nhỏ (ít nhân, ít RAM, không có chip/card đồ họa) → ffmpeg / bộ dựng HyperFrames / tách người
chạy ở đó chậm gấp nhiều lần. Giao diện của tool (giao-dien.command / .bat) chạy thẳng trên máy người dùng. Vì vậy MỌI
việc nặng chạy qua: `python scripts/nho_may.py <việc> "<folder>" [tham số]` — việc: `prepare`, `check <mốc,mốc>`,
`render`, `trim`, `assemble`, `style`, `tachnguoi`, `mat`, `stock <tham số stock.py get>`, `tay --khoi <số>` (dò bàn tay cho màn hình 3D), `tts "câu" --giong vn:<tên>`, `videoai --kich-ban … --giong …`, `canhai thu|moi|kiem …`, `blender cai|thu|dung …` (hiệu ứng Blender), `fontmoi lay "<Tên>"` (cài font), `sanvfx` (tự săn khoảnh khắc VFX — chế độ sáng tạo LUÔN chạy với video có người nói, huong-dan/sang-tao.md 4e), `bamvat do|thu|ve|gan …` (bám vật + hiệu ứng theo vật; kiểu tự viết ở bam-fx/), `doiao <tên> --tu --den --chuoi …` (đổi áo), `chuvfx <tên> --chu "…" --kieu …` (CHỮ VFX cho 1–3 câu đắt nhất — huong-dan/hieu-ung-moi.md mục 7), `bando "<dự án>" "<tiện ích>"…` (toạ độ cho khối bản đồ; `bando --vung` = ranh giới vùng cho mapTour). Lệnh tự gửi cho giao diện và chờ;
in "Vẫn đang chạy… cho <mã>" thì gọi `python scripts/nho_may.py cho <mã> "<folder>"` để chờ tiếp (lặp tới khi XONG).
- Đầu phiên chạy `python scripts/nho_may.py may`: báo "CHƯA mở" → nhờ người dùng mở giao-dien (cửa sổ Terminal của tool)
  rồi tiếp tục; người dùng không mở được thì mới chạy tại chỗ (lệnh tự làm, chậm).
- TUYỆT ĐỐI KHÔNG chép / cắt nhỏ / nén video hay thư mục tool để chuyển sang máy khác (container cloud...) để chạy —
  vừa chậm vừa tốn. Muốn xem khung hình: `nho_may.py check` rồi xem `_work/check.jpg`.
- Lệnh nhẹ (tiendo, soat, snap, sfx, phongcach, đọc/ghi json) chạy tại chỗ bình thường.
Các lệnh `python scripts/prepare.py|render.py|trim.py|assemble.py|style.py|stock.py get` bên dưới = gọi qua nho_may như trên.

Mỗi folder = 1 DỰ ÁN = 1 video thành phẩm. Gồm: 1 hoặc nhiều clip (thư mục gốc hoặc raw/), `brief.txt`
(không bắt buộc), `assets/` (ảnh/video minh họa, không bắt buộc), `thu-tu.txt` (thứ tự ghép, không bắt buộc),
`voice.*` (giọng đọc riêng, không bắt buộc — xem huong-dan/voice.md), `nhac.*` (nhạc nền, không bắt buộc).
Nhiều clip → prepare.py tự chuẩn hóa (1080x1920, clip ngang thì nền mờ) và ghép theo thứ tự thành
`_work/ghep.mp4`; mốc từng clip trong `_work/clips.json`. Thứ tự ghép không hợp lý theo nội dung
(vd phần kêu gọi nằm giữa) → sửa thu-tu.txt (mỗi dòng 1 tên file) và chạy lại prepare.

**NHẠC NỀN — `nhac.json`** (người dùng chọn lúc tạo dự án / ở ⚙ Thiết lập dựng): `{"mode": "khong"}` = không thêm nhạc;
`{"mode": "chon", "src": "assets/nhac/…"}` = DÙNG ĐÚNG bài đó; `{"mode": "ai"}` = TỰ CHỌN nhạc. Không có file → theo brief
(brief nhờ chọn nhạc = như "ai"). Tự chọn: `python scripts/nho_may.py nhac "<folder>" tim "<từ khoá EN>"` (tâm trạng theo
brief / phong cách: calm piano, acoustic peaceful, lofi chill, upbeat corporate, cinematic…) → chọn bài không lời, dài ≥ video
nếu được → `… nhac "<folder>" lay <số>` (tải về assets/nhac, tự cập nhật nhac.json). Có bài → thêm khối
`{"type": "audio", "src": …, "start": 0, "end": <hết video>, "volume": 0.12, "bgm": true, "loop": true, "fadeIn": 0.5, "fadeOut": 2}`
(có lời nói 0.08–0.15; không lời 0.5–0.8). Bài CC BY → ghi nguồn vào bao-cao.md. Dựng theo nhịp: nhạc đã có sẵn trong dung-nhip.json.

Ảnh thả vào chỗ clip quay được tự đổi thành clip 5 giây `<tên ảnh>.mp4` (gui.py img_to_clip) — dùng như clip thường.
CHE MỜ (`blurs`): mỗi vùng {mode: blur|mosaic|den|icon, grow (phóng hộp), strength, round (bo góc 0–0.5), color, icon (emoji / tên lucide),
track [[giây gốc, x, y, w, h]...]}; che_mo.py --fps 3|6|10 = độ bám khi dò.

Người dùng có TRÌNH CHỈNH SỬA TIMELINE trong giao diện (nút ✂ Chỉnh sửa): họ tự sửa plan.json bằng tay
(kéo khối, sửa chữ, cắt đoạn, màu, âm thanh, phụ đề...). Khi được nhờ sửa tiếp, LUÔN đọc lại plan.json hiện tại
và giữ nguyên những gì họ đã chỉnh, chỉ đổi phần được yêu cầu.
`plan.markers` = [{t (giây video xuất), label?}] — MỐC người dùng đánh dấu trên timeline (phím M); label là ghi chú cho Claude
(vd "chèn ảnh mặt bằng", "cắt bớt chỗ này") → đọc và làm theo khi được nhờ sửa, xong việc ở mốc nào thì có thể bỏ mốc đó.
Khối có `"locked": true` = người dùng đã khoá (🔒) — KHÔNG dời / sửa khối đó trừ khi được nhờ đích danh.
Trình chỉnh sửa đang mở sẽ TỰ NẠP bản plan.json / video mới sau mỗi lần Claude sửa hoặc dựng lại (lần 2, 3…) — nếu người
dùng đang có chỗ chưa lưu, nó hỏi nạp bản mới hay giữ bản của họ, và không ghi đè bản của Claude khi chưa hỏi. Nhắc người dùng
bấm Lưu trong trình chỉnh sửa TRƯỚC khi nhờ Claude sửa tiếp (để Claude đọc được những gì họ vừa chỉnh tay).

## ⛔ Người dùng bấm DỪNG
Giao diện có nút "■ Dừng" khi Claude đang làm. Lệnh nào (tiendo buoc, nho_may, soat, stock, sfx…) in "⛔ NGƯỜI DÙNG ĐÃ BẤM DỪNG"
(thoát mã 9) → DỪNG NGAY: không chạy thêm lệnh, không sửa file của dự án đó, không "thử lại"; chỉ báo ngắn đã dừng ở bước nào.

## Báo tiến độ (giao diện hiện thanh % + "còn khoảng N phút") — LUÔN làm, mọi chế độ
Ở ĐẦU mỗi bước, chạy 1 lệnh ngắn (không cần đọc kết quả):
`python scripts/tiendo.py buoc "<folder>" <k>` với k: 1 Đọc nội dung & tư liệu (bước 1–2b) · 2 Lên dàn ý (bước 3) ·
3 Tìm minh họa/stock (bước 4) · 4 Viết kịch bản dựng (bước 5) · 5 Tự kiểm tra (bước 6) · 6 Xuất video (bước 7).
Xong dự án (kể cả khi dừng ở dàn ý chờ duyệt, hoặc lỗi bỏ qua): `python scripts/tiendo.py xong "<folder>"`.
Chỉ lên dàn ý thì chạy buoc 1, buoc 2, rồi xong. Edit tiếp từ dàn ý đã duyệt thì bắt đầu từ buoc 3.
Chế độ tự động nhiều dự án: trước mỗi dự án `python scripts/tiendo.py dot <thứ tự> <tổng số> "<tên folder>"`,
hết đợt `python scripts/tiendo.py het x`. Các script máy (prepare/render/style/assemble/trim) tự báo tiến độ, không cần làm gì.

## EDIT TỰ ĐỘNG TRỌN 1 DỰ ÁN (lệnh "EDIT TỰ ĐỘNG TRỌN folder …" — nút ⚡ của dự án trên giao diện)
Người dùng chỉ gửi 1 lệnh và KHÔNG chat thêm cho video đó. Làm đúng như Chế độ TỰ ĐỘNG bên dưới nhưng chỉ cho folder được chỉ:
bước 1 → 7 liền mạch (đã chuẩn bị rồi thì bỏ qua bước 1), có video mẫu / phong cách thì theo, không có thì MẶC ĐỊNH ✨ AI tự
sáng tạo (huong-dan/sang-tao.md: bảng nhịp, chữ tạp chí, cảnh AI / Blender tự viết); KHÔNG hỏi, KHÔNG dừng ở dàn ý, KHÔNG chờ người dùng thả ảnh; nho_may báo
"Vẫn đang chạy" thì tự gọi `cho` tiếp tới khi xong. Chỗ chưa rõ (thiếu giá, thiếu ảnh…) → chọn cách an toàn, ghi vào bao-cao.md.
Chỉ dừng khi lỗi không tự khắc phục được (ghi lý do vào bao-cao.md). Xong: báo 2–3 dòng + nhắc có thể sửa bằng ✂ Chỉnh sửa.

## Chế độ TỰ ĐỘNG (người dùng nói "edit tự động", "edit hết", "xử lý hết"...)
Mục tiêu: người dùng chỉ tải video + điền brief; Claude làm trọn từng dự án, tự kiểm tra, trả final.mp4, rồi sang dự án kế.
- Danh sách việc: mọi folder con của thư mục được chỉ định (mặc định `cho-edit`) CHƯA có `final.mp4`, bỏ qua folder
  bắt đầu bằng `_` hoặc có file `_bo-qua`. Làm theo thứ tự tên. Tạo task list để người dùng theo dõi.
- Mỗi dự án chạy liền bước 1 → 7, KHÔNG dừng hỏi. Vẫn viết outline.md và can-tim.md (để người dùng xem/sửa sau).
- `CẦN NGƯỜI DÙNG`: file đã có trong assets/ thì dùng; chưa có thì thay bằng stock nếu là cảnh chung chung,
  nếu không thì BỎ element đó khỏi plan.json (không để element trỏ tới file thiếu). Ghi lại trong can-tim.md.
- Thông tin brief không có (giá, diện tích, SĐT...) → KHÔNG bịa; bỏ đồ họa cần thông tin đó và ghi vào báo cáo.
- **CHE MỜ BIỂN SỐ / MÃ QR / MÃ VẠCH** (chính sách TikTok): `python scripts/nho_may.py chemo "<folder>"` (máy thật, ~0,5 giây xử lý /
  1 giây video) dò biển số (YOLOv9 open-image-models, MIT), mã QR, mã vạch → ghi `"blurs"` vào plan.json (làm mờ, bám theo khi vật
  di chuyển, đi theo cả zoom / cắt đoạn). Chế độ tự động: chạy sau bước 1 (prepare) để người dùng thấy ngay trong trình chỉnh sửa;
  quên thì render tự dò khi plan chưa có "blurs" (`"cheMo": false` = tắt hẳn). Mỗi vùng: {"id", "kind": bien-so|qr|ma-vach|tay,
  "mode": blur|mosaic|den, "off": true (tắt), "track": [[giây video gốc, x, y, w, h], ...]}. Thấy vật nhạy cảm khác (số điện thoại
  người khác, giấy tờ, màn hình có thông tin cá nhân) → thêm vùng "tay" (2+ mốc). Biển số 2 hàng (xe máy VN), biển nhỏ / mờ / nghiêng
  có thể sót — xem sheet.jpg; sót thì thêm vùng "tay" và ghi vào bao-cao.md.
- **CHỮ PHẢI NỔI HẲN TRÊN NỀN** (quy tắc cứng): màu chữ tách biệt rõ với nền video NGAY TẠI CHỖ chữ hiện (nền sáng / màn hình
  trắng / tường sáng → chữ tối hoặc chữ sáng có viền tối dày / nền khối; nền tối → chữ sáng). Không để chữ hoà vào nền dù phong cách
  quy định màu (vd chữ neon xanh trên màn hình trắng). Viết plan xong chạy `python scripts/tuong_phan.py "<folder>"` (đo tương phản
  trên khung thật, cả ảnh trám) → `--sua` tự thêm viền tối (hơi khó đọc) hoặc đặt chữ lên nền khối mờ (rất khó đọc), giữ màu chữ;
  muốn đổi màu chữ cho hợp hơn thì sửa tay. soat.py cũng báo lỗi này. Bộ phong cách chữ TRƠN (không hộp): KHÔNG dùng `--sua`
  (nó đặt chữ lên hộp = lệch phong cách) — thêm lớp che sáng (huong-dan/chat-luong.md mục 4) hoặc dời chữ.
- **CỔNG CHẤT LƯỢNG**: soat.py in các dòng "CHUẨN: …" (scripts/chat_luong.py — lệch phong cách, ảnh không phủ kín / tĩnh lâu /
  mờ, chữ ghi nguồn giữa màn hình, thiếu nhạc, brief cần ảnh dự án mà toàn stock…). Sửa cho hết dòng CHUẨN rồi mới xuất.
- **CHỮ SANG TRỌNG** (dự án cao cấp, nghỉ dưỡng, biệt thự, brief nói "sang", phong cách Sang trọng BĐS): tiêu đề `Cormorant Garamond`
  (600, in hoa giãn chữ spacing 4–8; dòng phụ cùng font `italic` 500), dòng nhỏ phía trên kiểu Montserrat 600 cỡ 30–34 in hoa giãn 10–12
  màu vàng nhạt, CHỮ NHẤN (tên dự án, từ khoá đắt giá, tên người dẫn) bằng `Imperial Script` (thư pháp chữ hoa uốn lượn, Hoa Đầu Mỗi
  Chữ, cỡ 100–150, 1–4 chữ); tô chuyển sắc `grad` vàng champagne (bảng ở huong-dan/chat-luong.md mục 4b). Chữ trơn `look: "clean"` + `shadow: "soft"`,
  KHÔNG đặt trong hộp màu. Nền sáng (trời, ảnh phối cảnh) → chép `assets-chung/lop/che-sang.png` vào `<folder>/assets/lop/` và thêm
  1 khối `{"type":"broll","src":"assets/lop/che-sang.png","start":0,"end":<hết>,"z":12,"kb":false,"transition":"fade","exit":"fade"}`
  (tối dần mép trên & dưới, chữ + phụ đề nổi mà vẫn sang) thay cho `tuong_phan.py --sua` (cách đó đặt chữ lên hộp, mất vẻ sang).
- **CHỮ TRÁNH MẶT NHÂN VẬT CHÍNH** (quy tắc cứng): chữ / thẻ / nhãn / khung nổi KHÔNG đè lên mặt người nói. Vùng mặt theo
  thời gian ở `_work/mat.json` (prepare tự dò; thiếu thì `python scripts/nho_may.py mat "<folder>"`). `"big"` = tỉ lệ thời
  gian nhân vật chiếm phần lớn khung → càng cao càng phải dồn chữ lên TRÊN CÙNG (y ≈ 150–400, dưới nhãn ngày nếu có) hoặc
  XUỐNG HẲN dưới mặt (trên vùng phụ đề), không đặt giữa khung. Khi đặt y, xem hộp mặt ở mốc đó (faces: [giây gốc, x, y, w, h]).
  Viết plan xong chạy `python scripts/tranh_mat.py "<folder>"` (báo khối đè mặt) → `--sua` để tự dời lên trên / xuống dưới
  (tránh cả khối khác & nhãn ngày, khung nổi quá to thì tự thu nhỏ). soat.py cũng báo lỗi này.
- TỰ KIỂM TRA trước khi render bản cuối — NHANH, KHÔNG chụp khung (người dùng còn xem lại & sửa trong trình chỉnh sửa, xem
  trước giống hệt bản xuất): chạy `python scripts/soat.py "<folder>"` (< 1 giây) rồi đọc báo cáo + plan.json, sửa 1 vòng.
  Chỉ dùng `render.py --check` (2–3 mốc) khi vừa tạo kiểu đồ họa lạ chưa chắc bố cục, hoặc người dùng nhờ kiểm tra hình. Duyệt theo danh sách:
  1. Chính tả, dấu tiếng Việt, tên riêng; số liệu khớp brief/lời nói.
  2. Không đè phụ đề, mặt người, logo, chữ cháy sẵn; không tràn khung; chip ≤ 3 cùng lúc; chữ nổi rõ trên nền (tuong_phan.py).
  3. Mỗi đồ họa xuất hiện đúng lúc nói (±0.2s); cách nhau 3–6s, không có khoảng > 10s trống minh họa (trừ khi đang
     thấy cảnh quan trọng); broll ≤ 30% thời lượng; stock đúng bối cảnh.
  4. Có hook rõ trong 3s đầu và CTA ở cuối (theo brief, mặc định kêu gọi follow/inbox).
  5. captions đúng (tắt nếu đã có phụ đề cháy sẵn), fixes đủ các chữ nhận sai.
  6. Âm thanh: tiếng gốc rè/ồn → `"audio": {"denoise": 1–2}`; tiếng nhỏ/không đều → `"normalize": true`.
  7. Đoạn người nói dài > 8s không có gì thay đổi → thêm zoom nhấn mạnh hoặc minh họa. Nhiều lần quay → đã chọn đúng
     lần đọc tốt nhất cho từng câu, điểm nối không cụt chữ.
  8. Chuyển cảnh mượt: đã chạy snap.py; không có đoạn < 1,2s vô lý; không đặt zoom punch / chữ mới hiện đúng khung điểm
     nối (lệch ra ≥ 0,2s); không lạm dụng flash. Xem check.jpg ở mốc ngay trước & sau 1–2 điểm nối.
  9. Âm thanh hiệu ứng: đã chạy `python scripts/sfx.py tu-gan "<folder>"` (mật độ theo phong cách), không dồn dập — ≈ 1 tiếng / 5s,
     chuông 1 lần; soat.py không còn báo "dày quá" / "sát nhau".
  10. Hiệu ứng kiểu AE (huong-dan/khoi-nang-cao.md, mục "Khối kiểu After Effects"): đã chạy `python scripts/ae.py tu-gan "<folder>"` TRƯỚC sfx tu-gan (lớp phủ theo phong
     cách, tự tắt nếu style.effects.overlay = "không"); có nhạc nền → `python scripts/ae.py bat-nhip "<folder>"`. Không lạm dụng:
     overlay ≤ 20% thời lượng, mỗi 4–8s tối đa 1 hình vẽ ra (shape), chữ 3D / cảnh dựng sẵn chỉ cho ý quan trọng.
  Sửa và kiểm tra lại, tối đa 2 vòng.
- Sau khi render: kiểm tra final.mp4 — thời lượng khớp, có tiếng, xem 3 khung (đầu/giữa/cuối) bằng ffmpeg.
- Ghi `<folder>/bao-cao.md` (ngắn): đã thêm gì; chữ đã sửa; giả định đã chọn; ảnh/thông tin nên bổ sung để bản sau tốt hơn.
- **CUỐI CÙNG (bắt buộc) chạy `python scripts/kiem_tra_xong.py "<folder>"`**: kiểm final.mp4 mới hơn plan, có bao-cao.md, soat.py
  sạch, ĐỦ CHỮ theo lời nói (≥ 1 khối chữ / ~8s nói, không trống chữ > 12s lúc đang nói, hook 3s đầu, kêu gọi cuối). In "CHƯA ĐẠT"
  → làm nốt từng mục, xuất lại nếu đã sửa plan, chạy lại tới khi "ĐẠT" rồi mới báo xong. Cảnh cắt theo nhịp / ảnh trám KHÔNG thay
  được chữ: mỗi ý / cảnh quan trọng trong lời nói cần nhãn hoặc từ khóa đúng lúc nói.
  Nhắc người dùng có thể tự chỉnh tiếp bằng nút ✂ Chỉnh sửa.
- Báo người dùng 1–2 dòng mỗi dự án xong, rồi sang dự án kế. Dự án nào lỗi không tự khắc phục được → ghi lý do vào
  bao-cao.md, bỏ qua, làm tiếp dự án khác. Cuối đợt: tóm tắt bảng (dự án · thời lượng · trạng thái · cần bổ sung).
- Sửa sau đợt: người dùng nhắn "sửa <tên dự án>: ..." → chỉ sửa outline/plan/canh của dự án đó, kiểm tra, render lại,
  cập nhật bao-cao.md.
- Nếu môi trường không render được (vd máy Linux không có trình biên dịch của Remotion), chép tool + dự án sang môi
  trường render được, render ở đó rồi chép final.mp4 về đúng folder.

## PHONG CÁCH — mọi dự án
LUÔN chạy `python scripts/phongcach.py tron "<folder>"` trước khi lên dàn ý (xem từng thành phần lấy từ bộ nào + ghi chú cách dựng).
Dự án chọn ✨ AI tự sáng tạo (`_sangtao`) → KHÔNG chọn bộ, tự nghĩ phong cách riêng theo ý tưởng, được mượn từng mục từ nhiều bộ: huong-dan/sang-tao.md.
Chưa chọn bộ và không có video mẫu → MẶC ĐỊNH ✨ AI TỰ SÁNG TẠO (`phongcach.py tron` báo AI TỰ SÁNG TẠO) — làm theo
huong-dan/sang-tao.md. Chỉ khi ⚙ Cài đặt chọn "Claude chọn 1 bộ có sẵn" (settings "defaultStyle": "_tuchon") mới tự chọn 1 bộ hợp nội
dung (bảng chủ đề huong-dan/phong-cach.md, ưu tiên ⭐), `phongcach.py chon`, ghi lý do vào bao-cao.md; "_goc" / tên bộ → theo cài đặt.
Cách áp style.layout / style.icons khi viết plan, lưu / gửi bộ: huong-dan/phong-cach.md. Video mẫu `_mau/`: huong-dan/hoc-phong-cach.md.

## Bước 1 — Chuẩn bị (máy tự chạy)
```
python scripts/nho_may.py prepare "<folder>"
```
Bỏ qua nếu `<folder>/_work/words.json` đã có (trừ khi folder có voice mà info.json chưa có `"mode": "voice"`). Kết quả trong `<folder>/_work/`.

## Bước 2 — Đọc nội dung
Đọc: `_work/transcript.txt` (mốc giây ở đầu dòng), `_work/info.json`, `brief.txt` nếu có,
và XEM `_work/sheet.jpg` (16 khung hình) để biết video có sẵn phụ đề / logo / chữ ở đâu.
Mốc chính xác từng chữ nằm trong `_work/words.json`.
**Ghi chú từng clip — `ghi-chu-clip.json`** ({tên clip: ghi chú}, người dùng gõ lúc tải video lên / ở danh sách clip): ưu tiên
CAO HƠN brief cho clip đó. Vị trí clip trong video ghép: `_work/clips.json` (start/end của từng file). Làm theo đúng ghi chú:
- "lấy đoạn …", "bỏ … giây đầu", "chỉ lấy câu …" → đưa vào cut.json / segments (bước 2a — huong-dan/nhieu-clip.md / 2b);
- "lấy hình, bỏ tiếng" / "chỉ lấy tiếng" → videoVolume / voice cho đoạn đó (huong-dan/nhieu-clip.md, huong-dan/voice.md), hoặc che hình bằng broll;
- "hiện …", "chèn chữ / thẻ giá / ảnh … khi nói tới …" → thêm element đúng lúc trong khoảng của clip đó;
- ghi chú chỉ mô tả nội dung clip ("cảnh phòng ngủ", "flycam") → dùng để sắp thứ tự và đặt chữ/nhãn hợp.
Không làm được điều gì trong ghi chú (thiếu file, mâu thuẫn) → ghi vào báo cáo cuối cho người dùng.
Nhận giọng hay nghe sai tên riêng/tiếng Anh (vd "OSION PAC" = Ocean Park, "PHIÊN LIKE" = phiên live,
"FORLO" = follow) và số viết bằng chữ. Brief là nguồn đúng cho giá, diện tích, tên dự án.
Footage thô (lời nói chỉ là chỉ đạo người quay, nhiều đoạn im lặng) mà KHÔNG có voice → báo người dùng nên thêm
voice (tab Tổng quan → Giọng đọc) hoặc dựng không lời: tắt tiếng gốc (`"videoVolume": 0`), thêm nhạc nền, chữ.

## Bước 2b — Cắt đoạn thừa (khi có nhiều clip hoặc clip chưa edit)
Bắt đầu bằng `python scripts/cat_lang.py "<folder>"` (tự ghi cut.json cho từ đệm à/ừ/ờ đứng riêng + lặng > 0,6s, không tốn lượt),
tiếp theo `python scripts/bo_lap.py "<folder>" --full --ap` (tự tìm chỗ ĐỌC LẠI / lặp cụm từ, giữ lần nói sau, gộp vào cut.json —
xem danh sách nó in, thấy chỗ nào cắt mất ý thì gỡ khỏi cut.json), rồi chỉ thêm tay các đoạn đọc lỗi / lạc đề còn sót.
Đã có plan.json (đã trim) mà vẫn còn lặp: `python scripts/bo_lap.py "<folder>" --ap` (ghi segments, khối tự dời) rồi snap.py.
Đọc `_work/transcript_full.txt`, tìm: câu đọc lỗi rồi đọc lại (giữ lần đọc sau), khoảng lặng > 1.2s,
đoạn lạc đề, phần lóng ngóng đầu/cuối mỗi clip (xem clips.json). Ghi `<folder>/cut.json`:
```json
{"cut": [[12.4, 15.0], [33.2, 36.8]]}
```
(mốc theo transcript_full, cắt sát đầu/cuối câu, chừa ~0.1s). Rồi chạy:
```
python scripts/nho_may.py trim "<folder>"
```
Sau đó transcript.txt / words.json / cuts.json là của video ĐÃ CẮT — mọi mốc ở các bước sau dùng bản này.
Video đã edit sơ bộ (1 clip, gọn gàng) thì bỏ qua bước này. Điểm nối sau khi cắt tự có hiệu ứng chuyển cảnh.
(Người dùng cũng có thể cắt nhanh trong trình chỉnh sửa — lưu thành `"segments"` trong plan.json, xem bước 5.)

## Bước 3 — Dàn ý edit (outline.md)
Viết `<folder>/outline.md` (tiếng Việt), mỗi dòng một đoạn:
`[giây bắt đầu–kết thúc] nội dung lời nói → minh họa bằng gì → nguồn`
Nguồn là một trong: `clip gốc` | `đồ họa` (thẻ giá, chip, checklist...) | `stock: <từ khóa EN>` |
`CẦN NGƯỜI DÙNG: <mô tả>`.
- Có tư liệu của người dùng (`assets/cua-ban/`) → dùng trước, nguồn ghi `tư liệu #k (tên file)` (huong-dan/tu-lieu.md).
- Dùng `stock` cho cảnh chung chung: thành phố, chìa khóa, ký hợp đồng, ngân hàng, gia đình, tiền...
- Dùng `CẦN NGƯỜI DÙNG` cho thứ chỉ người dùng có: phối cảnh dự án, mặt bằng căn, ảnh sổ, tiện ích thật,
  ảnh màn hình riêng. KHÔNG lấy ảnh người thật/người nổi tiếng/ảnh báo chí từ web.
- CÙNG LÚC viết `<folder>/can-tim.md` cho mọi thứ `CẦN NGƯỜI DÙNG` trong dàn ý (định dạng ở bước 4; ghi rõ
  "không bắt buộc" nếu bỏ qua vẫn ổn). Giao diện đọc file này để hiện ô thả ảnh ngay khi người dùng duyệt dàn ý.
  Không cần gì thì không tạo file.
- Nếu người dùng nói "lên dàn ý" / "lên dàn ý trước" / "demo": dừng sau bước này, báo ngắn gọn cho họ duyệt
  (dàn ý + ảnh nào nên thêm), nhắc họ thả ảnh trên giao diện rồi bấm "Edit tiếp".
- "Edit tiếp" (hoặc "edit tiếp theo dàn ý đã duyệt"): bắt đầu từ bước 4. ĐỌC LẠI outline.md (người dùng có thể đã sửa)
  và XEM assets/ — ảnh người dùng thả vào (đúng tên trong can-tim.md, hoặc ảnh tên khác ở assets/) được ưu tiên dùng
  trước stock; ảnh lạ không có trong dàn ý thì xem nội dung rồi chèn vào chỗ hợp nhất.

## Bước 4 — Tìm minh họa
**ẢNH THẬT TRƯỚC, STOCK SAU (quy tắc cứng).** Video nói về một DỰ ÁN / địa danh / sản phẩm cụ thể (hoặc brief nhờ "tìm hình ảnh về
dự án") → minh họa bằng ẢNH THẬT của đúng dự án đó, không dùng cảnh thiên nhiên chung chung thay thế. Cách tìm: WebSearch tên dự án
+ "phối cảnh" / "tiện ích" / "mặt bằng"; ưu tiên trang chủ đầu tư và sàn chính thức (vd market.vinhomes.vn), rồi báo lớn; mở trang
(WebFetch / trình duyệt) lấy link ảnh độ phân giải lớn nhất (link có kích thước kiểu …/900x600/… thường đổi được sang …/2025x1350/…).
Tải bằng mạng máy thật: `python scripts/nho_may.py stockurl "<folder>" <ten-ngan> "<link ảnh>"` (webp tự đổi jpg; ảnh Creative
Commons thì thêm `--nguon "Ảnh: <tác giả> · <giấy phép> · <nguồn>"`). Ảnh phối cảnh của chính dự án người dùng đang bán: không ghi
nguồn trên hình, ghi link trang vào bao-cao.md. Cảnh không có ảnh dự án (đèo, núi, địa danh) → Openverse ảnh địa danh thật (dưới),
cuối cùng mới tới Pixabay. Ý trừu tượng / số liệu / quy trình / so sánh / vị trí, hoặc khi thiếu source → được TỰ VẼ khung hình
minh hoạ bằng cảnh AI (huong-dan/sang-tao.md mục 4f), không bắt buộc 100% dùng ảnh / clip. Dùng ẢNH NGANG cho khung dọc: broll PHỦ KÍN + lia ngang chậm (`panFrom` → `panTo`, xem huong-dan/khoi.md),
đổi ảnh mỗi 3–5 giây — KHÔNG thu nhỏ ảnh đặt giữa nền màu / khung tự vẽ, KHÔNG tự viết script ffmpeg / PIL để ghép, cắt, dựng
khung thay cho tool.

Stock (Pixabay, miễn phí thương mại; video tải về tối đa Full HD):
```
python scripts/stock.py search "<folder>" <ten-ngan> "<từ khóa TIẾNG ANH>" [--video] [--n 5]
```
XEM `assets/stock/_pick_<ten>.jpg`, chọn ứng viên hợp nhất (ưu tiên ảnh dọc, đúng bối cảnh Việt Nam/châu Á
nếu có), rồi:
```
python scripts/nho_may.py stock "<folder>" <ten-ngan> <số thứ tự>
```
Không có ứng viên nào hợp: thử 1 từ khóa khác; vẫn không được thì chuyển sang danh sách cần người dùng.
Video stock (`--video`) dùng cho broll động; ảnh dùng cho pip hoặc broll có hiệu ứng zoom.
Không kết nối được pixabay.com → báo người dùng cho phép tên miền pixabay.com và cdn.pixabay.com, hoặc tự tải.

**Openverse — ảnh Creative Commons, có ẢNH ĐỊA DANH THẬT** (Hồ Gươm, cầu Rồng, Landmark 81, phố cổ Hội An, chợ Bến Thành, tên
tỉnh / quận…) — Pixabay gần như không có. Chỉ ảnh (không video), chỉ lấy ảnh dùng thương mại + chỉnh sửa được. Tìm bằng mạng máy thật:
```
python scripts/nho_may.py stocksearch "<folder>" <ten-ngan> "<tên địa danh / từ khoá tiếng Anh>" --ov --n 5
```
→ XEM `assets/stock/_pick_<ten>.jpg` rồi `python scripts/nho_may.py stock "<folder>" <ten-ngan> <số>` (như Pixabay). PHẢI GHI NGUỒN:
tool tự lưu `assets/stock/_nguon.json` và tự chèn dòng chữ nhỏ "Ảnh: <tác giả> · <giấy phép> · <nguồn>" ở góc ảnh trám / dưới khung
nổi khi xuất (đừng tắt — `"credit": false` chỉ khi người dùng tự lo bản quyền); ghi thêm danh sách nguồn vào bao-cao.md. Dùng Openverse
cho địa danh / sự vật cụ thể; cảnh chung chung vẫn ưu tiên Pixabay (không cần ghi nguồn, có video). Không lấy ảnh người thật nhận rõ mặt.

Thứ cần người dùng cung cấp → ghi/cập nhật `<folder>/can-tim.md` (đã tạo từ bước 3; bỏ dòng nào người dùng đã có file):
```
- assets/03-mat-bang.jpg — mặt bằng căn 2PN (dùng ở giây 12–15)
```
Báo người dùng danh sách này. Vẫn render được bản demo: element nào thiếu file sẽ tự bỏ qua.

## Bước 5 — Viết plan.json
`"template": "review"` dùng cho mọi loại video (review căn, thử thách, kể chuyện...).
(`"challenge"` là mẫu cũ chỉ có phụ đề vàng — chỉ dùng khi người dùng yêu cầu; trình chỉnh sửa không hỗ trợ mẫu này.)
```json
{
 "template": "review",
 "captions": true,
 "captionsFrom": 0,
 "captionTop": 1390,
 "fixes": [["OSION PAC", "OCEAN PARK"], ["BA MƯƠI NGÀY", "30 NGÀY"]],
 "elements": [
  {"type": "priceHook", "start": 0.05, "end": 5.3, "price": "2,55 TỶ", "sub": "Căn 2 ngủ · Hà Nội", "sfx": "pop"},
  {"type": "chip", "start": 5.6, "end": 8.4, "icon": "FileCheck", "text": "Pháp lý đầy đủ", "y": 240, "sfx": "tick"},
  {"type": "rangeCard", "start": 24.3, "end": 27.1, "label": "Căn rộng hơn", "value": "2,5 – 3,5 tỷ", "sfx": "pop"},
  {"type": "bigQuestion", "start": 27.15, "end": 29.2, "text": "VÌ SAO RẺ?", "sfx": "pop"},
  {"type": "checklist", "start": 29.3, "end": 41.5, "title": "Lý do giá tốt",
   "items": [{"text": "Chủ cần bán thật", "at": 30.6}, {"text": "Sổ đỏ đàng hoàng", "at": 38.95}]},
  {"type": "broll", "start": 12.0, "end": 15.0, "src": "assets/stock/thanh-pho.mp4", "label": "Hà Nội", "transition": "zoom", "sfx": "pop"},
  {"type": "pip", "start": 16.0, "end": 19.5, "src": "assets/03-mat-bang.jpg", "label": "Mặt bằng 2PN", "y": 260, "sfx": "pop"},
  {"type": "text", "start": 42.0, "end": 45.0, "text": "Chỉ còn 2 căn", "look": "box", "size": 80, "y": 700, "sfx": "pop"},
  {"type": "dayBadge", "start": 0, "end": 55.9, "day": 2, "total": 30},
  {"type": "cta", "start": 55.1, "end": 65.7, "icon": "MessageCircle", "text": "INBOX nhận danh sách căn", "sfx": "pop"}
 ]
}
```
Các loại khối & trường chung (broll, pip, text, sticker, zoom, shots, audio, sfx, captions, segments, color, audio, music,
dx/dy/kf/z/mask/mainXf/segXf…): ĐỌC `huong-dan/khoi.md`. Khối nâng cao (presenter, phrase, counter, chart, map, mapTour, orbit,
overlay, shape, text3d, card3d, scene, 3D thật text3dPro / photo3d / object3d / screen3d…): `huong-dan/khoi-nang-cao.md`.
Nếu `captions` là DANH SÁCH câu = phụ đề người dùng đã sửa tay — giữ nguyên, sửa trực tiếp, KHÔNG đổi lại thành true.

Quy tắc:
- Mỗi minh họa xuất hiện ĐÚNG lúc người nói nhắc tới (lấy `start` từ words.json, sớm ~0.1s).
- `chip`: tối đa 3 cái cùng lúc, y = 240, 360, 480; chữ ≤ 24 ký tự. Icon = tên icon lucide
  (FileCheck, Trees, Ruler, Tag, Building2, MapPin, Images, House, BedDouble, Bath, Car, Sofa, Sun, Wifi,
  ShieldCheck, Phone, MessageCircle, UserPlus, Key, Wallet, TrendingUp, TrendingDown, School, Hospital, ShoppingCart,
  Globe, Star, Heart, Clock, Calendar, CircleCheck, Gift, Flame, Zap, Eye, ThumbsUp, Users, Megaphone, Rocket, Trophy...).
- `sfx` chỉ đặt khi đồ họa hiện ra: "pop" (thẻ lớn, broll, pip), "tick" (chip); checklist tự có "ding".
- Không đặt đồ họa đè vùng phụ đề (y ≈ 1380–1520) và logo trên cùng; y > 1550 bị giao diện TikTok che.
- Không để pip/checklist/rangeCard trùng thời gian nhau. Cách 3–6 giây một minh họa, không dồn dập.
- broll không quá 30% thời lượng video — người xem cần thấy người nói/căn hộ thật.
- Chuyển cảnh ở ĐIỂM NỐI segments (tự động, tiếng luôn được vuốt ~0,07s cho khỏi "bụp"):
  `"transition"`: auto (mặc định — nối 2 đoạn CÙNG lần quay → zoom cut: đổi cỡ khung 100%↔108% che cú nhảy;
  khác lần quay/khác cảnh → fade: mờ chồng hình + tiếng 0,2s) | zoom | fade | cut | flash (chớp sáng) | whip (lia nhanh,
  nhòe ngang) | slide (đẩy ngang) | up (đẩy lên) | zoomin (zoom xuyên) | blur (nhòe chồng). Các kiểu khác auto/zoom/fade/cut
  chỉ dùng khi phong cách (thành phần chuyển cảnh) cần. Đổi riêng 1 điểm nối: `"joinFx": {"<b>><a>": "fade"}` (b = giây kết thúc đoạn trước,
  a = giây bắt đầu đoạn sau, làm tròn 2 số lẻ).
- Chỗ đổi cảnh có sẵn trong video gốc: mặc định KHÔNG thêm hiệu ứng. `"cutFx": "flash"` / `"bump"` / `"flash+bump"` để
  thêm chớp sáng / giật zoom (kiểu cũ — dễ thấy vấp, chỉ dùng khi video mẫu có kiểu đó).
- Video người nói một mạch (talking head) nên có zoom nhấn mạnh theo nhịp ở trên để đỡ đơn điệu — kiểm tra trong bước tự kiểm tra.

- QUY TẮC THIẾT KẾ (học từ bộ seecut/luancut, soat.py báo phần đo được):
  1. Neo vào lúc NÓI TỪ KHÓA (words.json), không phải đầu câu: khối/tầng chữ hiện 0–0,1s sau âm đầu của từ khóa.
  2. Nhãn / hộp chữ IN HOA, NGẮN 1–3 từ rút từ lời ("SỔ HỒNG", "HÔM NAY") — không chép nguyên cụm lời.
  3. Lúc người nói thu nhỏ: thu xong (inDur, 0,4s) rồi mới cho khối hiện (bật đúng lúc thu sẽ che mặt / trễ nhịp); nền không để
     trống quá 1,5s — mỗi nhịp thông tin nên có ≥ 2 phần tử (vd phrase + sticker, counter + stamp), không để một chip nhỏ đứng trơ.
  4. Chữ IN HOA có dấu chồng (Ư, Ễ, Ố) nhiều dòng: render tự giãn dòng 1,35 — không ép lineHeight nhỏ hơn.
  5. Sửa chỗ trống nhịp bằng cách THÊM nội dung cùng phong cách, đừng đổi phong cách giữa chừng; bản đơn giản, nhất quán thường
     tốt hơn bản nhồi nhiều kiểu.
  6. Khoảng thở giữa khối cuối và phụ đề ≥ 40px; không đặt khối chính ở đáy khung dọc (y > 1550 bị giao diện TikTok che).

## Bước 6 — Soát nhanh (không dựng hình)
```
python scripts/soat.py "<folder>"
```
Báo: thiếu file, khối ngoài video, > 3 chữ cùng lúc, chữ sát vùng phụ đề, chữ hiện đúng điểm nối, khoảng trống > 10s,
thiếu hook 3s đầu; in mọi chữ trên màn hình để soát chính tả / dấu / số liệu so với brief. Sửa plan.json 1 vòng rồi render.
Chỉ chụp khung (`python scripts/nho_may.py check "<folder>" 5,20` — 2–3 mốc) khi thật sự cần nhìn bố cục.

## Bước 7 — Render
```
python scripts/nho_may.py render "<folder>"
```
Ra `<folder>/final.mp4`. Cuối log có dòng "Đồng bộ tiếng–hình: …" (scripts/dongbo.py so bản xuất với video gốc).
Nếu "hơi lệch"/"LỆCH RÕ" → tìm nguyên nhân, sửa, render lại; không giao file lệch.
Render ở môi trường khác (máy người dùng không render được): PHẢI dùng đúng file video chính của dự án (_work/ghep.mp4 /
edit.mp4 / clip gốc) — file quá lớn thì chia nhị phân (`split -b 300m`) để chuyển rồi ghép lại (`cat`), TUYỆT ĐỐI không
nén lại / cắt lại / dựng bản nhẹ thay thế (làm lệch tiếng–hình). Sau đó chạy `python scripts/dongbo.py "<folder>"`.
Báo người dùng 2–3 dòng: đã thêm gì, chữ nào đã sửa, còn thiếu ảnh nào
(theo can-tim.md), và nhắc có thể tự chỉnh tiếp bằng nút ✂ Chỉnh sửa trong giao diện.
Khi người dùng bỏ thêm ảnh vào assets/, chỉ cần chạy lại bước 7.

## Xuất nhanh & bản nháp
- render.py mặc định DỰNG NHANH (scripts/dung_nhanh.py): chỉ những khúc có khối/chữ/ảnh trám/zoom/chuyển cảnh chồng mới dựng bằng
  Remotion (composition "partial"), phần còn lại ffmpeg lấy thẳng video gốc (giữ cắt đoạn, zoom cut 108%, màu); phụ đề vẽ bằng Python
  (scripts/phude_nhanh.py, giống kiểu phụ đề của tool); tiếng dựng riêng (composition "audio"). Video ít đồ hoạ nhanh hơn 2–3 lần, máy yếu
  (2 nhân, Mac Intel) lợi nhất. Tự dựng như cũ khi: kiểu phụ đề "box", khung người nói / nền vẽ của phong cách, logo thương hiệu, đứng hình
  cuối, đổi cỡ cảnh tự động, màu phủ (tint), hoặc đồ hoạ > 75% thời lượng. Tắt: `--cham`, plan `"fastRender": false`, settings `"renderFast": false`.
- VẼ NHANH (scripts/ve_nhanh.py + chương trình Rust scripts/nhamoi-ve, fframes + Skia GPU Metal): trong dựng nhanh, khung nào CHỈ có
  khối chữ (type text, look plain/clean/outline/shadow/solid/neon/highlight; hiện pop/fade/up/down/left/right/blur/zoomOut/spin/drop/
  type/words/rise/stagger/wave/spoken) + zoom + ảnh/video trám (broll khung đầy: vào fade/cut/slide/up/zoom/zoomout/spin/drop/blur/whip/
  wipe/split/circle/diag/flash, ra fade/cut/slide/zoom/zoomout/blur/up/down/whip/wipe/circle/flash, Ken Burns, cropX/Y/S, pan, flip, from,
  rate, freeze) + hiệu ứng Blender (blenderFx: chuỗi khung -> _cache/ve-fx/<khoá>.mov ProRes 4444 dựng 1 lần; blend normal/screen/
  multiply/overlay) thì không mở Chrome: ffmpeg cắt nền -> nhamoi-ve phóng nền + vẽ (~140 khung/giây).
  Khối CHỤP 1 TẤM (chip, cta): Chrome chụp mỗi khối 1 khung đứng yên (EditPlan prop __sprite + STILL: useInOut trả inn=1, Shine tắt; nền
  trong suốt, 1 lần mở Chrome cho mọi khối), fframes chạy chuyển động (trượt, nhấp nhô, vệt sáng CTA, fxIn/fxOut). Thêm khối khác kiểu
  này: thêm vào SPRITE_TYPES + chép chuyển động vào SpriteEl.frame.
  Vẽ nhanh chạy SONG SONG với Chrome (luồng riêng); lỗi thì khúc đó Chrome dựng lại (khúc "Q", _nhanh_part2.mp4).
  Chỉ tách khi phần Chrome còn < 0,85·(0,89 − 60/N) hoặc video vốn đã đi dựng nhanh — Chrome dựng khúc rời chậm hơn dựng 1 mạch
  (đo 14/12: Vinh Ngọc còn 71% Chrome -> hoà vốn, dựng thường; Demo-2 còn 55% -> 73s so với 78s).
  Khối khác (canhAI, priceHook, rangeCard…), broll nửa khung / label / mask / fit contain|blur, chuyển cảnh chồng, che mờ, kf/follow, curve/grad/fillSrc/count, hlStyle marker/box,
  khung khác 9:16 -> khung đó vẫn dựng Chrome như cũ (log ghi lý do). Bố cục + chuyển động chép từ Styled.tsx / style.ts / EditPlan.tsx
  (useZoomFx, FxWrap), Media.tsx (BRoll, MediaFill), BlenderFx.tsx — SỬA CÁC KHỐI ĐÓ BÊN REMOTION THÌ SỬA LUÔN ve_nhanh.py. Tắt: plan "veNhanh": false, settings "veNhanh": false
  hoặc NHM_VE=0. Cài (Mac): python scripts/fframes_thu.py cai (Rust riêng ở _cache/rust) rồi python scripts/ve_nhanh.py cai.
- `python scripts/render.py "<folder>" --nhap` = bản nháp 540p -> `_work/nhap.mp4` (không thay final.mp4); giao diện: nút "⚡ Xuất nháp 540p".

## Tiết kiệm quota
- Đọc transcript.txt; chỉ tra words.json cho mốc cần chính xác.
- Chỉ xem sheet.jpg, _pick_*.jpg, check.jpg; không trích thêm khung hình trừ khi cần.
- Mỗi video tối đa ~6 lần tìm stock.

## Đổi thương hiệu
Màu: `brand.json` (hoặc ⚙ Cài đặt trong giao diện). Sound effect: thay .wav cùng tên trong `public/sfx/`.
Key Pixabay: `settings.json`.
