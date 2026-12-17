# Hiệu ứng mới (30/11/2026) (lệnh viết `python` — trên Mac dùng `.venv/bin/python`; việc nặng qua `scripts/nho_may.py`)
# bản đồ BĐS kể chuyện · thẻ căn nhà · lưới mực loang · hiệu ứng quanh người

Bốn khối mới, học từ các video mẫu người dùng gửi. Mẫu khối ở từng mục dưới.

## 1. `mapBds` — BẢN ĐỒ BĐS KỂ CHUYỆN (nhà phố trên bản đồ vệ tinh, radar, bán kính)

Kiểu video "nhà phố trên bản đồ": nền ẢNH VỆ TINH NÉT CAO làm tối nhẹ, camera bay từ cả thành phố xuống phường → tô ranh giới phường
+ chữ tên phường to nghiêng → ghim có THẺ ẢNH căn nhà → đường đi phát sáng tới từng địa điểm (thẻ ảnh + bảng tên xanh + nhãn phút)
→ làm sáng trục đường kèm bảng tên đường → RADAR quét quanh nhà → VÒNG BÁN KÍNH 1 / 3 / 5 km có nhãn.
Khác `map` (bản đồ vẽ, tiện ích quanh dự án) và `mapTour` (vùng tỉnh / nước): `mapBds` cho 1 căn nhà / 1 dự án trong 1 phường.

LẤY DỮ LIỆU (cần mạng: nominatim.openstreetmap.org, router.project-osrm.org — xem `.mang.json`):
```
python scripts/nho_may.py bando "cho-edit/<du-an>" --bds "Nhà phố Tân Định@10.79105,106.68880" "Tân Sơn Nhất|Cảng hàng không quốc tế Tân Sơn Nhất" "Chợ Bến Thành@10.7725,106.698" --phuong "Phường Tân Định, Thành phố Hồ Chí Minh" --duong "Điện Biên Phủ|Đường Điện Biên Phủ, Thành phố Hồ Chí Minh" --duong "Hai Bà Trưng|Đường Hai Bà Trưng, Thành phố Hồ Chí Minh" --radar --anh "assets/nha.jpg"
```
→ `_work/ban-do-bds-khoi.json` (khối dựng sẵn đủ toạ độ, đường đi, ranh giới phường nét mịn, hình trục đường, thời lượng tự tính).
ĐỌC dòng "tìm được:" — tên chung (vd "Chợ Bến Thành") hay ra sai chỗ → ghi toạ độ `Tên@lat,lng`. Phường theo địa giới SAU sáp nhập 2025.

KHỐI:
```json
{"type": "mapBds", "start": 0, "end": 17,
 "places": [{"name": "Nhà phố Tân Định", "lng": 106.6888, "lat": 10.79105, "img": "assets/nha.jpg"},
            {"name": "Tân Sơn Nhất", "sub": "Cảng hàng không quốc tế", "lng": 106.656, "lat": 10.818, "img": "assets/tsn.jpg", "label": "8 phút"}],
 "paths": [[[lng, lat], …]], "area": {"name": "TÂN ĐỊNH", "geo": {…}, "color": "#B9772F", "rotate": -32},
 "roads": [{"name": "Điện Biên Phủ", "geo": {…}}], "radar": true, "rings": [1, 3, 5], "centerLabel": "TÂM DỰ ÁN",
 "order": ["area", "pin", "routes", "roads", "radar", "rings"], "basemap": "esri", "dim": 0.3}
```
- Điểm đầu `places` = căn nhà (img = ảnh nhà trên ghim). Địa điểm: `img` (ảnh thẻ), `sub` (dòng nhỏ trên bảng tên), `label` (nhãn vàng "8 phút").
- `order`: thứ tự các đoạn; bỏ bớt tên = không chiếu đoạn đó (vd chỉ `["radar", "rings"]` = video #3 radar / bán kính). Thời lượng
  mỗi đoạn tự chia theo độ dài khối (~1,5s mở đầu + 2s mỗi đoạn + 2s mỗi địa điểm).
- `basemap`: `esri` (ảnh vệ tinh nét cao — Esri World Imagery, tự ghi nguồn ở góc; dùng cho video thương mại nên kiểm tra điều khoản Esri),
  `eox` (Sentinel-2, CC BY 4.0, mờ hơn ở cấp phường), `toi` (bản đồ vẽ nền tối). `dim` 0–1 làm tối nền.
- Khối kín khung (z 10, dưới chữ / phụ đề). CẦN MẠNG KHI XUẤT (server.arcgisonline.com cho esri, tiles.maps.eox.at cho eox,
  tiles.openfreemap.org cho toi). `.mang.json` "banDo"/"veTinh" = "khong" → KHÔNG dùng mapBds: thay bằng `theNha` + nhãn chữ khoảng cách
  (cảnh dựng sẵn `tuyen-tien-ich`), ghi vào báo cáo.
- Âm thanh: `"sfx": "whoosh"` lúc mở; thêm khối sfx ở mốc ghim / radar nếu muốn.

## 2. `theNha` — THẺ THÔNG TIN CĂN NHÀ

Cảnh cuối video nhà phố: ảnh căn nhà trong khung kính phát sáng bên trái, các thẻ (icon + dòng nhỏ + giá trị to) trượt vào bên phải,
thẻ giá vàng ở dưới.
```json
{"type": "theNha", "start": 17, "end": 22, "img": "assets/nha.jpg", "title": "NHÀ PHỐ TÂN ĐỊNH",
 "items": [{"label": "Mặt tiền", "value": "Ngang gần 5m"}, {"label": "Vỉa hè rộng", "value": "Ô tô 2 chiều"},
           {"label": "Kết cấu", "value": "5 tầng + thang máy"}, {"label": "Pháp lý", "value": "Sổ vuông, hết lộ giới"}],
 "price": "18,5 tỷ", "y": 420, "bg": true}
```
Icon tự chọn theo chữ (mặt tiền → thước, ô tô → xe, tầng → toà nhà, pháp lý → giấy tờ, giá → tiền…) hoặc ghi `"icon": "Ruler"` (tên icon
lucide) / emoji. `bg: false` = nền trong suốt, đè lên video người nói. 2–6 thẻ; giá trị ngắn (≤ 18 ký tự) cho khỏi xuống dòng.

## 3. `luoiLoang` — LƯỚI MỰC LOANG (chuyển cảnh kiểu video Tết)

Khung chia 2–4 ô, từng ô hiện ra bằng vệt MỰC LOANG viền lượn sóng (hoặc mờ dần / trượt), câu trích chữ vàng trong ngoặc kép ở giữa
khung đổi theo lời. Hợp: video cảm xúc, hồi tưởng, Tết, montage nhiều cảnh ngắn, đoạn mở đầu.
```json
{"type": "luoiLoang", "start": 0, "end": 7.4,
 "cells": [{"src": "assets/c1.mp4"}, {"src": "assets/c2.mp4"}, {"src": "assets/lua.mp4", "reveal": "mo"}, {"src": "assets/c3.mp4"}],
 "lines": [{"text": "Tết về rồi đi", "at": 0}, {"text": "Mỗi năm một lần", "at": 2.0}, {"text": "Nhìn lại", "sub": "Ta thấy một điều quý giá", "at": 4.5}]}
```
- `layout`: `auto` (2 ô → xếp chồng dọc trên khung 9:16; 3–4 ô → lưới 2×2) | `2x2` | `doc` | `ngang`.
- `reveal` chung hoặc từng ô: `muc` (mực loang, mặc định) | `mo` | `truot`; `dur` giây mỗi ô loang (1,5); ô hiện lần lượt trong 72% đầu khối
  (hoặc ghi `at` từng ô theo nhịp nhạc / lời).
- `lines`: tự thêm ngoặc kép “ ”, in hoa; `sub` = dòng trắng nhỏ dưới; `color` (mặc định vàng #F6C344), `textY` (px).
- `full: true` = cuối khối ô cuối phóng kín khung (nối sang cảnh toàn màn hình kế tiếp).
- Ảnh hoặc video đều được; video nên cắt sẵn đoạn đẹp (`from` = giây bắt đầu trong file).

## 4. `hieuUng` — HIỆU ỨNG QUANH NGƯỜI NÓI (kiểu "15 video effect")

Video người nói 9:16. Render TỰ TÁCH NGƯỜI (như orbit) và tự lấy vị trí mặt (`_work/mat.json`).
| kind | tên | làm gì | trường riêng |
|---|---|---|---|
| `frameBreak` | Bước ra khỏi khung | khung hình thu lại thành tấm khung (thẻ / polaroid / điện thoại) giữa nền màu, ĐẦU nhô ra khỏi mép trên, thân vẫn trong khung | `frame`: card \| polaroid \| phone · `bg`: "#hex" \| ["#a","#b"] · `tilt` (độ) · `text` (polaroid: chữ viết tay ở mép dưới) |
| `digitalZoom` | Zoom kỹ thuật số | video phóng vào mặt (tự thêm khối zoom) + khung ngắm 4 góc thu vào mặt, số ×1,8 chạy, REC, vạch quét, chớp nhiễu | `scale` (1.9) · `label` ("ZOOM") · `zoom: false` = chỉ khung ngắm |
| `uiWorld` | Thế giới giao diện | thẻ thông báo / bình luận / lượt thích / ảnh chụp màn hình lơ lửng quanh người, thẻ sau nằm SAU người | `items`: [{text, sub?, icon?: "Heart" \| emoji} \| {src: "assets/x.png"}] (≤ 6) |
| `textBehind` | Chữ sau người | chữ khổng lồ nằm sau đầu người nói, từng chữ bật lên | `text` (xuống dòng bằng \n) · `sub` · `color` · `font` ("Anton") |
```json
{"type": "hieuUng", "kind": "frameBreak", "start": 4, "end": 7.6, "frame": "polaroid", "bg": ["#F59E0B", "#B45309"], "text": "Chủ nhà nói thật"}
```
- Vòng ảnh quay quanh người (Orbit) đã có sẵn: khối `orbit` / `photo3d` (huong-dan/khoi-nang-cao.md). Màn hình giao diện 3D: `screen3d`.
- Người chiếm gần kín khung (quay sát mặt) thì thẻ / chữ phía SAU bị che nhiều — chọn `frameBreak` / `digitalZoom`, hoặc chữ ngắn.
- Mỗi hiệu ứng 2,5–4 giây, 1–2 lần mỗi video, đặt ở câu nhấn. Khung khác 9:16 → không tách người, mọi thứ nằm trước người.

## 5. BÁM VẬT + HIỆU ỨNG THEO VẬT — `scripts/bam_vat.py` (kiểu "AI edit VFX": bóng thành quả cầu lửa, ly có thẻ giá bám theo)

Người nói cầm / tung / chỉ vào một vật → hiệu ứng dính vào vật qua từng khung. Chạy offline, không cần máy mạnh
(dò ~20 giây cho 10 giây video 60 khung/giây; dựng hiệu ứng ~3 giây / giây).

**Bước 0 — chưa biết chỗ nào?** `python scripts/nho_may.py sanvfx "<du-an>"` tự săn khoảnh khắc (cầm / tung vật, viết / chỉ tay, áo đổi được,
cận mặt) + in sẵn lệnh dò → `_work/san-vfx.md`, `_work/san-vfx.jpg` (chế độ sáng tạo LUÔN chạy — huong-dan/sang-tao.md mục 4e).

**Bước 1 — dò vật** (giây = giây VIDEO GỐC, toạ độ = px khung xuất):
```
python scripts/nho_may.py bamvat "<du-an>" do ly   --tu 7 --den 15.8 --hop 795,555,250,280 --luc 7   # vật bất kỳ: khoanh ô quanh vật lúc --luc
python scripts/nho_may.py bamvat "<du-an>" do cam  --tu 51.7 --den 62 --mau cam --vung 700,0,1920,1080 # vật màu nổi: cam|kem|vang|do|xanh-la|xanh-duong|hong|trang
python scripts/nho_may.py bamvat "<du-an>" do tay  --tu 27 --den 40 --tay                              # đầu ngón trỏ (tay giơ cao nhất)
python scripts/nho_may.py bamvat "<du-an>" do mat  --tu 88 --den 92 --mat                              # khuôn mặt: hộp + 478 điểm
```
Lấy ô `--hop`: cắt 1 khung (`ffmpeg -ss <giây> -i <video> -frames:v 1 /tmp/k.png`), xem, đọc toạ độ vật. Vật tròn / màu rõ (bóng,
quả cam) → `--mau` bền hơn (bay nhanh, nhoè vẫn bắt). Màu trùng chữ / đồ vật khác → thêm `--vung`.
**BẮT BUỘC xem `_work/bam/<tên>.jpg`** (8 khung, ô xanh = bám được, ô đỏ = mất dấu đã nội suy) — ô lệch thì dò lại (ô `--hop` sát vật
hơn, đổi `--luc` sang lúc vật rõ nhất, hoặc đổi màu / vùng).

**Bước 2 — dựng hiệu ứng** → `fx/bam-<tên>-<kiểu>/` + dòng khối gợi ý (đã đổi sang giây video xuất):
```
python scripts/nho_may.py bamvat "<du-an>" ve bong lua --tu 21.2 --den 21.7 [--mau-lua cam|xanh|tim]  # quả cầu lửa khi bóng bay
python scripts/nho_may.py bamvat "<du-an>" ve bong nangluong --tu 16.9 --den 20                       # nạp năng lượng khi cầm trên tay
python scripts/nho_may.py bamvat "<du-an>" ve ly ngam                                                 # khung ngắm "đang bám"
python scripts/nho_may.py bamvat "<du-an>" ve ly hoi                                                  # hơi nóng bốc lên
python scripts/nho_may.py bamvat "<du-an>" ve tay muc --tu 28.9 --den 33.3 --vung 1330,150,1870,380 --lat   # viết chữ trên không, chép ra vùng trống, lật cho đọc được
```
Kiểu TỰ VIẾT trong `bam-fx/` (gọi y như trên): `set` (tia sét quanh vật), `holo` (hologram: vòng quay + vạch quét + số liệu,
`--chu "PHAN TICH"`), `bang` (tinh thể băng + khói lạnh), `luoi-mat` (lưới mặt quét, sau `do --mat`). Viết kiểu mới:
`bam-fx/HUONG-DAN.md`. XEM THỬ trước khi dựng: `python scripts/nho_may.py bamvat "<du-an>" thu <tên> <kiểu> [--tu --den]` → 4 khung ghép
sẵn ở `_work/bam/thu-<tên>-<kiểu>.jpg`.
Khối: `{"type": "blenderFx", "fx": "fx/bam-bong-lua", "start": …, "end": …, "fadeOut": 0.2, "z": 36}` (nền đen, render.py tự đặt
blend screen). Vật ra khỏi khung / bị che lâu → hiệu ứng tự tắt dần, quay lại thì hiện lại.

**Bước 3 — chữ / thẻ đi theo vật:** đặt khối chip / text / sticker / callout lên vật ở lúc khối bắt đầu, rồi
`python scripts/nho_may.py bamvat "<du-an>" gan ly <số khối> --diem 0.5,0` (điểm trong hộp: 0.5,0 = giữa mép trên). Giá / số liệu trên thẻ chỉ
lấy từ lời nói / brief — không bịa.

Cách dựng đẹp (đã thử trên video demo "Tuấn Võ" 16/12/2026):
- Ly / đồ uống: `ngam` lúc vừa giơ lên (chip "ĐANG BÁM · …" 1,5–2 giây) → thẻ giá bám mép trên ly (gan) + `hoi` nếu đồ nóng.
- Bóng / đồ tung: `nangluong` khi cầm (thanh "nạp năng lượng" ở góc), mỗi lần tung → `lua` đúng đoạn bay, tiếng whoosh lúc rời tay,
  tiếng nổ trầm lúc bắt.
- Viết trên không: `do --tay`, xem `_work/bam/tay.jpg` tìm đoạn đang viết (bỏ đoạn tay đưa lên / hạ xuống), `muc --vung --lat` ra
  khoảng trống cạnh người, cuối cùng chữ in đẹp (khối text / canhAI) hiện đè lên nét mực.
- Hiệu ứng cũ trong video gốc (chữ, thẻ của app khác) không xoá được trong tool — chọn clip sạch.

## 6. ĐỔI ÁO trong video — `scripts/doi_ao.py` (kiểu "AI thay đồ", chạy offline, không tốn tiền API)

Tách vùng áo từng khung (MediaPipe), tô kiểu áo mới nhưng giữ nếp vải + bóng của áo cũ; tay che áo vẫn nằm trên. Đổi qua lại
nhiều kiểu bằng vạch sáng quét từ cổ xuống. Đẹp nhất khi áo gốc SÁNG, trơn (trắng / kem / xám nhạt), người ngồi yên tương đối.
```
python scripts/nho_may.py doiao "<du-an>" thu-do --tu 24.9 --den 28.6 --chuoi "len-noel@25.55, mau:#1e1d1f@26.75, mau:#142850@27.85"
```
Kiểu: `len-noel` (áo len Noel) · `len-ke:#1f3a5f:#e8e2d0` (len kẻ ngang 2 màu) · `mau:#rrggbb` (đen #1e1d1f, navy #142850, đỏ đô
#5a1420, xanh rêu #2f4a2a, be #c8b496) · `anh:assets/cua-ban/vai.jpg` (hoạ tiết từ ảnh vải). Giây = giây VIDEO GỐC; trước lần quét
đầu là áo gốc. Lệnh in khối `blenderFx` (z 5, phủ kín đúng đoạn, fadeIn/fadeOut 0) + giây quét trên video xuất → đặt chip / text
tên kiểu áo và tiếng `whoosh` đúng lúc quét. Đoạn phải nằm trong 1 cảnh liền (không qua điểm cắt). ~9 giây máy / 1 giây video.
Hạn chế: không đổi được dáng áo (áo thun → vest), không thêm phụ kiện; muốn thay hẳn trang phục cần AI tạo sinh video (tốn phí, chưa có).

## 7. CHỮ VFX — `scripts/chu_vfx.py` (chữ tiếng Việt có hiệu ứng thật, kiểu ở `chu-fx/`)

Chữ cháy, chữ điện, hạt tụ thành chữ, chữ tan thành hạt, neon chập chờn, vệt sáng quét kim loại, glitch — dựng thành chuỗi khung
trong suốt cho khối `blenderFx` (đặt đúng giây xuất, z 40). Dùng cho 1–3 câu / từ khoá đắt nhất; chữ còn lại vẫn là khối text.
```
python scripts/nho_may.py chuvfx "<du-an>" gia --chu "GIÁ CHỈ 2,4 TỶ" --dong2 "căn góc 2PN" --kieu quet --font "Be Vietnam Pro" --dam 900 \
    --co 130 --mau "#ffffff" --mau2 "#ffd27a" --x 0.5 --y 420 --dai 2.5 --nen 12.3
python scripts/nho_may.py chuvfx "<du-an>" gia-ly --chu "23.000Đ" --kieu quet --x 920 --y 380 --bam ly --tu 8.9   # chữ đi theo vật đã dò
```
Kiểu: `hat-vao` (hé lộ, mở đầu) · `quet` (giá, tên, thương hiệu) · `lua` (hot, sale, bùng nổ) · `dien` (công nghệ, AI, sốc) · `glitch`
(sự thật, bất ngờ) · `neon` (đêm, quán, trẻ trung; `--mau` = màu ống) · `hat-ra` (kết, biến mất) · kiểu tự viết `chu-fx/<kiểu>.py`
(chu-fx/HUONG-DAN.md). Ảnh xem thử `_work/chu-vfx/<tên>.jpg` (4 khung; `--nen <giây gốc>` = nền là khung video thật). Font tự tải
.ttf (font_moi.py) lần đầu. ~12 giây máy / 1 giây chữ (máy ảo 2 nhân; Mac nhanh hơn). Khối in sẵn:
`{"type": "blenderFx", "fx": "fx/chu-gia", "start": <giây xuất>, "end": <+dai>, "fadeIn": 0, "fadeOut": 0, "z": 40}`.

## Học chuyển động từ video mẫu

Muốn làm giống một hiệu ứng thấy trên mạng mà khối sẵn chưa có: `huong-dan/hoc-chuyen-dong.md` (tách khung → đo chuyển động → dựng
lại bằng cảnh AI → so từng khung → sửa tới khi khớp).
