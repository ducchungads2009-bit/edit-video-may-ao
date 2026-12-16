# Hiệu ứng mới (30/11/2026) — bản máy ảo (lệnh: `./chay.sh X.py …`; chữ "Claude" = bạn)
# bản đồ BĐS kể chuyện · thẻ căn nhà · lưới mực loang · hiệu ứng quanh người

Bốn khối mới, học từ các video mẫu người dùng gửi. Mẫu khối ở từng mục dưới.

## 1. `mapBds` — BẢN ĐỒ BĐS KỂ CHUYỆN (nhà phố trên bản đồ vệ tinh, radar, bán kính)

Kiểu video "nhà phố trên bản đồ": nền ẢNH VỆ TINH NÉT CAO làm tối nhẹ, camera bay từ cả thành phố xuống phường → tô ranh giới phường
+ chữ tên phường to nghiêng → ghim có THẺ ẢNH căn nhà → đường đi phát sáng tới từng địa điểm (thẻ ảnh + bảng tên xanh + nhãn phút)
→ làm sáng trục đường kèm bảng tên đường → RADAR quét quanh nhà → VÒNG BÁN KÍNH 1 / 3 / 5 km có nhãn.
Khác `map` (bản đồ vẽ, tiện ích quanh dự án) và `mapTour` (vùng tỉnh / nước): `mapBds` cho 1 căn nhà / 1 dự án trong 1 phường.

LẤY DỮ LIỆU (cần mạng: nominatim.openstreetmap.org, router.project-osrm.org — xem `.mang.json`):
```
./chay.sh ban_do.py "cho-edit/<du-an>" --bds "Nhà phố Tân Định@10.79105,106.68880" "Tân Sơn Nhất|Cảng hàng không quốc tế Tân Sơn Nhất" "Chợ Bến Thành@10.7725,106.698" --phuong "Phường Tân Định, Thành phố Hồ Chí Minh" --duong "Điện Biên Phủ|Đường Điện Biên Phủ, Thành phố Hồ Chí Minh" --duong "Hai Bà Trưng|Đường Hai Bà Trưng, Thành phố Hồ Chí Minh" --radar --anh "assets/nha.jpg"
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
- Vòng ảnh quay quanh người (Orbit) đã có sẵn: khối `orbit` / `photo3d` (TAI-LIEU.md). Màn hình giao diện 3D: `screen3d`.
- Người chiếm gần kín khung (quay sát mặt) thì thẻ / chữ phía SAU bị che nhiều — chọn `frameBreak` / `digitalZoom`, hoặc chữ ngắn.
- Mỗi hiệu ứng 2,5–4 giây, 1–2 lần mỗi video, đặt ở câu nhấn. Khung khác 9:16 → không tách người, mọi thứ nằm trước người.

## 5. BÁM VẬT + HIỆU ỨNG THEO VẬT — `scripts/bam_vat.py` (kiểu "AI edit VFX": bóng thành quả cầu lửa, ly có thẻ giá bám theo)

Người nói cầm / tung / chỉ vào một vật → hiệu ứng dính vào vật qua từng khung. Chạy offline, không cần máy mạnh
(dò ~20 giây cho 10 giây video 60 khung/giây; dựng hiệu ứng ~3 giây / giây).

**Bước 1 — dò vật** (giây = giây VIDEO GỐC, toạ độ = px khung xuất):
```
./chay.sh bam_vat.py do "<du-an>" ly   --tu 7 --den 15.8 --hop 795,555,250,280 --luc 7   # vật bất kỳ: khoanh ô quanh vật lúc --luc
./chay.sh bam_vat.py do "<du-an>" cam  --tu 51.7 --den 62 --mau cam --vung 700,0,1920,1080 # vật màu nổi: cam|kem|vang|do|xanh-la|xanh-duong|hong|trang
./chay.sh bam_vat.py do "<du-an>" tay  --tu 27 --den 40 --tay                              # đầu ngón trỏ (tay giơ cao nhất)
```
Lấy ô `--hop`: cắt 1 khung (`ffmpeg -ss <giây> -i <video> -frames:v 1 /tmp/k.png`), xem, đọc toạ độ vật. Vật tròn / màu rõ (bóng,
quả cam) → `--mau` bền hơn (bay nhanh, nhoè vẫn bắt). Màu trùng chữ / đồ vật khác → thêm `--vung`.
**BẮT BUỘC xem `_work/bam/<tên>.jpg`** (8 khung, ô xanh = bám được, ô đỏ = mất dấu đã nội suy) — ô lệch thì dò lại (ô `--hop` sát vật
hơn, đổi `--luc` sang lúc vật rõ nhất, hoặc đổi màu / vùng).

**Bước 2 — dựng hiệu ứng** → `fx/bam-<tên>-<kiểu>/` + dòng khối gợi ý (đã đổi sang giây video xuất):
```
./chay.sh bam_vat.py ve "<du-an>" bong lua --tu 21.2 --den 21.7 [--mau-lua cam|xanh|tim]  # quả cầu lửa khi bóng bay
./chay.sh bam_vat.py ve "<du-an>" bong nangluong --tu 16.9 --den 20                       # nạp năng lượng khi cầm trên tay
./chay.sh bam_vat.py ve "<du-an>" ly ngam                                                 # khung ngắm "đang bám"
./chay.sh bam_vat.py ve "<du-an>" ly hoi                                                  # hơi nóng bốc lên
./chay.sh bam_vat.py ve "<du-an>" tay muc --tu 28.9 --den 33.3 --vung 1330,150,1870,380 --lat   # viết chữ trên không, chép ra vùng trống, lật cho đọc được
```
Khối: `{"type": "blenderFx", "fx": "fx/bam-bong-lua", "start": …, "end": …, "fadeOut": 0.2, "z": 36}` (nền đen, render.py tự đặt
blend screen). Vật ra khỏi khung / bị che lâu → hiệu ứng tự tắt dần, quay lại thì hiện lại.

**Bước 3 — chữ / thẻ đi theo vật:** đặt khối chip / text / sticker / callout lên vật ở lúc khối bắt đầu, rồi
`./chay.sh bam_vat.py gan "<du-an>" ly <số khối> --diem 0.5,0` (điểm trong hộp: 0.5,0 = giữa mép trên). Giá / số liệu trên thẻ chỉ
lấy từ lời nói / brief — không bịa.

Cách dựng đẹp (đã thử trên video demo "Tuấn Võ" 16/12/2026):
- Ly / đồ uống: `ngam` lúc vừa giơ lên (chip "ĐANG BÁM · …" 1,5–2 giây) → thẻ giá bám mép trên ly (gan) + `hoi` nếu đồ nóng.
- Bóng / đồ tung: `nangluong` khi cầm (thanh "nạp năng lượng" ở góc), mỗi lần tung → `lua` đúng đoạn bay, tiếng whoosh lúc rời tay,
  tiếng nổ trầm lúc bắt.
- Viết trên không: `do --tay`, xem `_work/bam/tay.jpg` tìm đoạn đang viết (bỏ đoạn tay đưa lên / hạ xuống), `muc --vung --lat` ra
  khoảng trống cạnh người, cuối cùng chữ in đẹp (khối text / canhAI) hiện đè lên nét mực.
- Hiệu ứng cũ trong video gốc (chữ, thẻ của app khác) không xoá được trong tool — chọn clip sạch.

## Học chuyển động từ video mẫu

Muốn làm giống một hiệu ứng thấy trên mạng mà khối sẵn chưa có: `HOC-CHUYEN-DONG.md` (tách khung → đo chuyển động → dựng
lại bằng cảnh AI → so từng khung → sửa tới khi khớp).
