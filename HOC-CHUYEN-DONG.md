# HỌC CHUYỂN ĐỘNG — làm lại một hiệu ứng thấy trên mạng, so từng khung tới khi khớp
(Bản máy ảo: `python scripts/X.py …` = `./chay.sh X.py …`.)

Công cụ: `scripts/hoc_chuyen_dong.py` (+ `scripts/hoc_chup.mjs`). Cách làm theo skill Reanimate (github.com/NiazMorshed2007/reanimate,
MIT): GHI LẠI bản gốc → VIẾT BẢNG thông số → DỰNG lại bằng code → GHI bản làm lại y hệt cách ghi bản gốc → SO, sửa chỗ lệch nhất,
lặp 2–5 vòng. Viết lại bằng Python + Chrome / Node có sẵn của tool nên chạy trên Windows (Reanimate gốc cần Bun, chưa hỗ trợ Windows;
trên Mac có thể cài thêm Reanimate gốc cho Claude Code — `cong-cu-ngoai/reanimate/HUONG-DAN-CAI-MAC.md`).

Khi nào dùng: người dùng gửi video / GIF / link trang web và nói "làm hiệu ứng giống cái này", "copy chuyển động này", "học theo video
mẫu này"; hoặc khối có sẵn của tool (TAI-LIEU.md, HIEU-UNG-MOI.md) không làm được hiệu ứng đó.
Trước hết xem khối có sẵn — giống ≥ 80% thì dùng khối, chỉnh thông số, không tự viết.
CHUYỂN CẢNH giữa 2 cảnh (cả khung đổi sang cảnh khác) → KHÔNG dựng bằng cảnh AI mà học thành file mô tả chuyển cảnh:
`./chay.sh hoc_noi.py` (noi-mau/HUONG-DAN.md mục "Học từ video mẫu") — cùng vòng tách / dựng lại / so, mỗi vòng vài giây.

## Quy trình (Claude làm, mỗi bước chạy lệnh rồi ĐỌC kết quả)

0. **Phạm vi** — hỏi / tự xác định: hiệu ứng nào, ở GIÂY nào của video mẫu ("0:03 tới 0:05"), vùng nào của khung (cắt bỏ chữ / logo /
   người không cần), mức giống: **chuyển động giống** (mặc định: thứ tự, nhịp, thời lượng lệch ≤ 80 ms, cùng kiểu easing, quãng đường)
   hay **hình giống hệt** (thêm font, màu, cỡ, ≤ 2% điểm ảnh khác). Nội dung (chữ, ảnh, màu thương hiệu) lấy của người dùng, không chép
   logo / ảnh / chữ của người khác.
1. **Ghi bản gốc**
   - Video / GIF: `python scripts/hoc_chuyen_dong.py tach "<file>" "_hoc/<ten>/goc" --tu 0:03 --den 0:05 [--cat x,y,w,h]`
   - Trang web: `python scripts/hoc_chuyen_dong.py web "<link>" "_hoc/<ten>/goc" --selector "<vùng>" --trigger load|scroll|hover|click --giay 3`
     → có thêm `hoat-anh.json`: thời lượng / trễ / easing / keyframes ĐỌC THẲNG từ trang (CSS, Web Animations) — chính xác, dùng luôn.
     Trang cần đăng nhập, YouTube, TikTok: không ghi được → nhờ người dùng quay màn hình rồi dùng `tach`.
   - Ra: `khung/*.png`, `bang-khung.jpg` (khung đánh số + giây), `hoat-dong.png` (đường cong chuyển động), `phan-tich.md` / `.json`.
2. **Viết bảng thông số** (`_hoc/<ten>/bang.md`) — MỞ `bang-khung.jpg` xem bằng mắt + đọc `phan-tich.md`. Mỗi dòng = 1 vật × 1 thuộc tính:
   `vật | thuộc tính (x, y, scale, xoay, mờ, cắt…) | bắt đầu (s) | dài (ms) | từ → tới | easing | so le (stagger)`.
   - Số đo được (đoạn chuyển động, easing gần nhất, cubic-bezier, chu kỳ lặp, cắt cảnh) lấy từ phan-tich.md; chỗ máy không đo được ghi `?`
     rồi đọc khung để điền (đếm khung: 30 khung = 1 giây). Không bỏ trống dòng nào.
   - Vật nhỏ / nhiều vật cùng lúc: cắt vùng (`--cat`) quanh từng vật rồi `tach` riêng để đo từng cái.
   - Muốn đo 1 thuộc tính kỹ hơn: `hoc_chuyen_dong.py easing "_hoc/<ten>/goc" --thuoc x|y|w|h|sang`.
3. **Dựng lại** bằng CẢNH AI (`canh_ai.py moi "<du-an>" <ten>` — luật canh-ai/HUONG-DAN.md: mọi khung là hàm của t, tua được):
   dùng đúng thời lượng / easing của bảng (`VideoScene.ease`, hoặc cubic-bezier tự viết, hoặc GSAP timeline `paused` + `seek(t)`).
   Hiệu ứng trên video người nói / bản đồ / chữ: ghép khối có sẵn trước, chỉ phần thiếu mới viết cảnh AI.
4. **Ghi bản làm lại y hệt cách ghi bản gốc** (cùng fps, cùng vùng cắt, cùng độ dài):
   `python scripts/hoc_chuyen_dong.py chup "<du-an>/canh/<ten>" "_hoc/<ten>/lai-1" --fps 30 --giay 2 [--cat …]`
   (bản làm lại là video đã xuất → `tach` với cùng --tu/--den/--cat).
5. **So**: `python scripts/hoc_chuyen_dong.py so "_hoc/<ten>/goc" "_hoc/<ten>/lai-1" "_hoc/<ten>/so-1"`
   → `so-sanh.md`: lệch thời gian chung, lệch từng mốc (ms), easing hai bên, % điểm ảnh khác, ĐẠT / CHƯA, **Việc cần sửa** (lớn nhất trước)
   + `so-sanh-*.jpg` (gốc | làm lại | chỗ khác tô đỏ). MỞ ảnh xem.
6. **Sửa chỗ lệch lớn nhất**, ghi lại (`lai-2`, `so-2`…), lặp. Thường 2–5 vòng. Sau 5 vòng còn lệch → dừng, ghi vào báo cáo cái gì còn khác
   và vì sao (vd hạt ngẫu nhiên, video mẫu bị nén mờ, font không có).
7. **Báo cáo** ngắn cho người dùng: đã giống tới đâu (số ms, %), ảnh so sánh cuối, cảnh nằm ở đâu, dùng lại thế nào (khối canhAI + data).
   Hiệu ứng dùng nhiều lần → đề xuất lưu thành cảnh dựng sẵn (`canh-ai/san/<tên>/`).

## Mẹo đo
- Video mẫu có chữ / phụ đề chạy, người nói cử động → cắt vùng (`--cat`) chỉ lấy vật cần học, nếu không đường cong chuyển động bị nhiễu.
- Video nén (TikTok) có nhiễu: tăng `--nguong 0.15` khi `so`, đừng sửa theo nhiễu.
- Chuyển động lặp đều (radar quét, xoay, nhấp nháy): phan-tich.md báo "chu kỳ ~X s" → dùng làm tốc độ quay.
- Lò xo (vượt đích rồi về): phan-tich.md ghi "(lò xo 12%)" → `VideoScene.ease.outBack` hoặc tự viết lò xo với độ vượt đó.
- `hoat-anh.json` (từ `web`) có số thật → ưu tiên hơn số đo từ khung.

## Trên máy ảo / máy thật
Chạy thẳng (`python scripts/…`; máy ảo: `./chay.sh hoc_chuyen_dong.py …`). Cần Chrome của tool (bộ dựng tự có) và Node (`runtime/node`
trên Windows). Chụp cảnh ~4 khung/giây máy → cảnh 2 giây (60 khung) ~15 giây.
