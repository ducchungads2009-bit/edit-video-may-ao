# Khối NÂNG CAO: người nói thu nhỏ, đồ họa biên tập, bản đồ, vòng quay, mẫu có sẵn, kiểu After Effects
(Tách từ CLAUDE.md, Bước 5. Đọc khi phong cách / ghi chú của bộ / người dùng nhắc tới các khối này, khi lời nói nhắc VỊ TRÍ /
khoảng cách (khối map), hoặc cần thông số mẫu chữ có sẵn.)

### Người nói thu nhỏ & đồ họa biên tập (remotion/src/Graphics2.tsx)
- `{"type": "presenter", "mode": card|split|corner|window|full, start, end, "bg": paper|ocean|dark|color, "bgColor", "s", "x", "y",
  "inDur"}` — video chính (kể cả lớp người tách nền) THU NHỎ để nhường chỗ cho đồ họa: card = thẻ bo góc viền trắng (s 0.5, tâm
  y 1290), split = người ở nửa dưới (vạch đen ở y 900, đồ họa ở nửa trên; tự canh mặt vào nửa dưới), corner = khung nhỏ góc phải,
  window = cửa sổ có 3 chấm. Nền mặc định giấy be nét đứt đen. Các khối presenter liền nhau (end = start kế) chuyển thẳng kiểu này
  sang kiểu kia; hết khối thì người nói phóng về toàn khung. Chữ đặt trong lúc người nói thu nhỏ trên nền sáng TỰ đổi sang màu mực
  đậm (khối chữ trắng vẫn dùng được). Dùng khi: khoe bảng giá / so sánh / liệt kê / số liệu dài 3–6s; KHÔNG dùng cho câu chào,
  câu nói trực tiếp với người xem (để toàn khung). Tối đa ~1 lần đổi kiểu mỗi 6s; mỗi lần ≥ 3s.
- `phrase` (cụm chữ 3 tầng): `sm` dòng dẫn nhỏ → `big` chữ lớn có chân in nghiêng (Playfair; `**bôi vàng**`, `__ô đen__`) →
  `tag` hộp IN HOA (tagStyle box|pill); `atBig`/`atTag` = giây (tính từ lúc khối hiện) cho từng tầng — đặt trùng lúc nói từ khóa.
- `counter` (số đếm lên): `to` ("2,55"), `from`, `prefix`, `suffix` ("tỷ", "m²"), `label`, `note`, `count` (giây đếm, 1.1).
- `stamp` (dấu ✕ / ✓ đập xuống): `icon` x|check, `text`, `x`, `y`, `size` — đúng âm "không"/"có".
- `tabs` (tab so sánh, nền trắng trượt sang tab đang nói): `title`, `items: [{text, at, note}]`.
- `tiles` (ô số 1·2·3, ô đang nói tô đậm): `items: [{text, at}]`, `cols`.
- `note` (thẻ giấy vở, kẹp + băng dính, từng dòng tích): `title` (chữ viết tay), `items: [{text, at}]`.
- `chart` (biểu đồ động): `kind` bar | hbar | donut | line | progress, `title`, `data` ("Quận 1: 120, Quận 2: 95" hoặc
  [{label, value}]), `unit`, `highlight` (nhãn tô nổi), `max` (progress), `source` (nguồn số liệu — LUÔN ghi khi số liệu từ ngoài),
  `height`, `card: false` (không nền), `colors` (màu từng cột / từng phần donut, hoặc `color` trong từng mục data), cột bar có giá trị ÂM tự vẽ
  trục 0 ở giữa, cột âm đi xuống màu đỏ (`negColor`), nhãn cột có kèm `unit`. Số liệu chỉ lấy từ lời nói / brief / nguồn kiểm chứng — KHÔNG bịa.
- `bubble` (bong bóng câu hỏi tu từ): `text` (`**bôi**`), `side` l|r, `x`, `y`.   `spark` (sao lấp lánh điểm xuyết): `x`, `y`, `size`.
- Chữ `text` thêm `hlStyle`: color (đổi màu từ khóa, mặc định) | marker (bôi vàng bút dạ quang + 2 thanh đen + chấm tay cầm) |
  box (ô đen chữ trắng). Đặt chung cho phong cách ở `style.text.hlStyle`.

- BẢN ĐỒ (khối `map` — bản đồ thật, camera bay, vẽ đường đi tới từng tiện ích, ghim bật kèm nhãn "5 phút"):
  `{"type": "map", start, end, "places": [{name, lng, lat, label?}] (điểm đầu = dự án), "paths": [[[lng, lat]...] cho từng tiện ích],
  "lineMode": road|arc|line, "camera": zoomin|fly|static, "theme": toi|sang|goc, "style": positron|liberty|bright|dark|fiord|tron,
  "frame": full|card, "hideLabels": true, "color"}`. Phong cách có `style.map` thì không cần ghi style/theme/camera.
  BẢN ĐỒ 3D: thêm `"d3": true` (+ `"camera": "orbit"` xoay quanh dự án) → toà nhà dựng khối 3D, nghiêng 60°, khối dự án vàng mọc
  lên (`towerH` m, `tower: false` để tắt), cột 3D ở từng tiện ích. Đẹp nhất khi tiện ích gần (≤ 3 km, toà nhà thấy rõ); xa hơn vẫn có
  khối dự án + cột. Phong cách "Bản đồ 3D" bật sẵn. Nền `liberty` / `dark` có dữ liệu toà nhà; `tron` thì chỉ có khối + cột.
  VỊ TRÍ NGƯỜI DÙNG CHỌN SẴN: dự án có `vi-tri.json` ({"places": [{name, lat, lng, label?}]}, điểm đầu = dự án — chọn ở trang dự án,
  toạ độ đúng) → DÙNG LUÔN: `python scripts/nho_may.py bando "<folder>"` (không ghi điểm nào = lấy từ vi-tri.json, chỉ tính thêm
  đường đi), nhãn `label` người dùng ghi thì giữ nguyên.
  KHI NÀO DÙNG (tự quyết, không cần người dùng nhắc): lời nói / kịch bản / brief nhắc VỊ TRÍ hoặc khoảng cách — "cách trung tâm 10
  phút", "gần trường, bệnh viện, siêu thị", "mặt đường X", "ngay cạnh hồ Y", tên khu / quận cụ thể. Mỗi video tối đa 1–2 khối.
  CÁCH LÀM — máy ảo của Claude không gọi được dịch vụ bản đồ, phải nhờ máy thật:
  `python scripts/nho_may.py bando "<folder>" "<dự án>" "<tiện ích 1>" "<tiện ích 2>" …` (tên đầy đủ kèm quận / tỉnh cho chắc;
  "Tên hiện|câu tìm" để hiện tên ngắn; "Tên@lat,lng" hoặc "Tên@<link Google Maps>" khi đã có toạ độ — brief có link thì dùng link).
  → in toạ độ, địa chỉ tìm được, phút / km đi ô tô; ghi `_work/ban-do.json` + `_work/ban-do-khoi.json` (khối map dựng sẵn đủ
  places + paths + nhãn phút) → copy vào plan.json, sửa start/end cho khớp câu đang nói. ĐỌC dòng "tìm được:" — sai chỗ (trùng tên
  tỉnh khác) thì tìm lại bằng tên đầy đủ hơn; không tìm thấy thì bỏ điểm đó, ghi bao-cao.md. Số phút trong lời nói / brief khác số
  máy tính → nhãn theo lời nói / brief. Khối 5–8 giây (1,2s zoom đầu + ~1,8s mỗi tiện ích), không đè phụ đề. Cần mạng khi xuất.
  Người dùng cũng tự tạo được trong trình chỉnh sửa (Đồ hoạ → Bản đồ: gõ tên tìm, chọn điểm, tự vẽ đường).
- BẢN ĐỒ VỆ TINH KỂ CHUYỆN (khối `mapTour` — phong cách "Bản đồ vệ tinh kể chuyện"; cho nội dung địa lý / lịch sử / phân vùng /
  quy hoạch tỉnh, nước — KHÔNG phải tiện ích quanh dự án, cái đó dùng `map`): nền ảnh vệ tinh thật, viền phát sáng neon tự vẽ, từng
  vùng viền trắng tự vẽ → tô màu → tên vùng to, camera tự bay/zoom tới từng vùng đúng mốc, nhãn tỉnh bật, ảnh chân dung tròn.
  `{"type": "mapTour", start, end, "basemap": "sat", "dim": 0.15, "glow": {"name": "Việt Nam", "color": "#d7ff3a", "at": 0.3},
   "regions": [{"name": "Quân khu 1", "parts": ["Cao Bằng", "Lạng Sơn", …] (gộp nhiều tỉnh; bỏ = tìm theo name), "color": "#1e3a8a",
     "at": <giây trong KHỐI lúc nhắc tới>, "opacity": 0.55, "labelRotate": -8, "labelSize": 56, "glow": false, "focus": true,
     "radiusKm": 35 (chỉ có 1 điểm → khung bát giác, vd quần đảo), "tags": [{"name": "Cao Bằng"}] (hộp trắng tên tỉnh),
     "badges": [{"img": "assets/x.jpg", "name": "Trung tướng A"}] (ảnh tròn + bảng tên cam; không toạ độ = giữa vùng)}],
   "lines": [{"coords": [[lng, lat]…], "at", "dur": 1.2, "color": "#ffd400"}] (đường tự vẽ), "shots": [] (bỏ trống = tự động:
   toàn cảnh → bay vào → từng vùng → toàn cảnh), "frame": full|card}`.
  Viết plan xong (geo còn thiếu) → `python scripts/nho_may.py bando "<folder>" --vung` (mạng máy thật, điền ranh giới + toạ độ nhãn
  vào plan.json; ĐỌC dòng tìm được xem đúng tỉnh chưa). Tên QUỐC GIA (Việt Nam, Lào, Trung Quốc…) lấy viền đất liền Natural Earth (không
  dính vùng biển); tỉnh / huyện lấy từ OpenStreetMap — đã theo địa giới SAU sáp nhập 2025, tỉnh cũ thường vẫn tìm được ("Tỉnh Bắc Ninh (cũ)"). Hoặc dựng sẵn khối: `bando "<folder>" --vung "*Việt Nam" "Quân khu 1=Cao Bằng+Lạng Sơn"
  "Hà Nội"` → `_work/ban-do-vung-khoi.json`. Mỗi vùng 3–6 giây theo lời kể. Ảnh vệ tinh Sentinel-2 2016 (CC BY 4.0, tự ghi nguồn ở góc),
  nét tới cấp tỉnh/huyện — cấp phường/khu đô thị thì dùng `map`. Cần mạng khi xuất. Trình chỉnh sửa: Đồ hoạ → Bản đồ vệ tinh.
- HIỆU ỨNG BẢN ĐỒ KIỂU GEOLAYERS (cho cả `map` và `mapTour`): `"terrain": true | 1.5` (ĐỊA HÌNH 3D núi đồi, số = độ nổi; kèm
  đổ bóng, `"hillshade": false` để tắt) · `"colors": {"land", "water", "park", "road", "building", "label", "boundary"}` (màu bản đồ
  theo thương hiệu; nền vệ tinh không đổi được). Riêng `map`: `"camera": "globe"` (zoom từ QUẢ ĐỊA CẦU xuống dự án rồi nghiêng 3D),
  `"routeStyle": "dash" | "glow"`, `"arrow": true` (mũi tên đầu tuyến), `"mover": "car" | "moto" | "bus" | "walk" | "plane" | "ship"
  | "train" | emoji` (xe chạy dọc tuyến lúc vẽ). Riêng `mapTour`: `"globe": true` (mở đầu từ quả địa cầu), `"pitch"` / `"bearing"`,
  vùng `"extrude": true | mét` (VÙNG NỔI KHỐI 3D), BẢN ĐỒ SỐ LIỆU: vùng `"value": số` (+ `"valueLabel"`), `"scale": {"from", "to"}`
  (màu theo số cho vùng không ghi màu), `"legend": {"title", "unit"}` (chú giải), `"extrudeBy": "value"` (khối cao theo số).
  Từ bảng số liệu: `python scripts/nho_may.py bando "<folder>" --vung --csv "assets/x.csv" ["*Việt Nam"]` (dòng "tên vùng, số[, #màu]";
  số thập phân dùng dấu chấm hoặc tách cột bằng ;) → `_work/ban-do-vung-khoi.json`. Địa hình: Terrain Tiles (AWS Open Data), cần mạng.
- VÒNG QUAY QUANH NGƯỜI (khối `orbit` — phong cách "Vòng quay quanh người"): ảnh/video minh họa xếp vòng elip quay quanh ngực người
  nói, nửa sau tự nằm SAU người (render tự tách người, chỉ khung 9:16), nửa trước đè lên. Hợp: mở đầu khoe nhiều kết quả / sản phẩm /
  video đã làm, đoạn liệt kê. `{"type": "orbit", start, end, "items": ["assets/a.jpg", {"src": "assets/b.mp4", "from": 2}],
  "period": 9 (giây/vòng), "dir": 1|-1, "rx": 430, "ry": 80, "cardW": 230, "cardH": 330, "look": glass|clean|white, "tilt": 0,
  "backDim": 0.45, "behind": false (= cả vòng trước người)}` — `cx` (0–1) / `cy` (px) bỏ trống = tự theo mặt (mat.json), ngang ngực.
  5–8 ảnh/video, 4–8 giây; tránh đặt phụ đề / chữ trùng vùng vòng (dời captionTop hoặc chữ lên trên). Trình chỉnh sửa: Đồ hoạ → Vòng quay quanh người.

### Thư viện mẫu có sẵn (trình chỉnh sửa → Mẫu chữ / Mẫu đồ hoạ / Mẫu hiệu ứng) — `editor/presets.ts`
~50 mẫu chữ (hook, giá, nhấn từ khoá, trích dẫn, kêu gọi, tin tức, sang trọng, năng động, chill, neon, chú thích), ~24 mẫu đồ hoạ ghép,
18 mẫu PHỐI NHIỀU FONT (nhóm 2–4 dòng chữ, mỗi dòng 1 font: chữ ký + chữ đậm, serif + chữ mảnh, giá nhỏ–TO–nhỏ… — khi cần
một cụm chữ nổi bật nhiều tầng, ghép nhiều khối text cùng `group`, y xếp chồng, hiện lệch nhau ~0,15s như các mẫu này),
13 mẫu hiệu ứng, 12 bộ chuyển cảnh trám (TRANS_PRESETS), 8 chuyển động nhanh (MOTION_PRESETS). Khi viết plan.json mà không có phong
cách riêng cho chữ → lấy thông số từ các mẫu này (look, font, màu, anim, ease, mblur…) cho đồng bộ, đừng tự chế lung tung.
KIỂU CHỮ DÙNG THÊM: dự án có `kieu-chu.json` ({"ids": [mã mẫu chữ]}) = người dùng chọn vài kiểu chữ cùng với phong cách →
`phongcach.py tron` in thông số từng kiểu; dùng ĐÚNG các kiểu đó cho chữ, tự phân vai (hook / giá / từ khoá / kêu gọi…).
Chữ mới: `curve` (uốn cong -100..100), `grad` [màu1, màu2] (chuyển sắc), `fillSrc` (lồng ảnh vào chữ), `count` (số chạy),
`autofit` + `width` (+ `maxLines`) tự co cho vừa khung, `hlColors` {"từ": "#màu"} (màu riêng từng từ khoá), look mới skew | tape |
pill2 (dùng strokeColor làm màu đầu) | dashed | chat; anim `spoken` + `wt` [giây từng từ] = từng từ hiện đúng lúc đọc.
Mẫu người dùng tự lưu: `mau-cua-toi.json` (gốc tool) — nếu có, ưu tiên dùng đúng kiểu đó khi người dùng nhờ.

### Khối kiểu After Effects (AE.tsx — vẽ bằng CSS/SVG, chữ tiếng Việt đầy đủ, không cần cài thêm)
- CHỮ ĐỘNG (kinetic typography) — `anim` của khối `text`: stagger (bật từng ký tự) | wave (sóng lượn liên tục) | flip3d (lật 3D
  từng chữ) | maskUp (từng từ trồi lên từ khe — kiểu trailer) | rise (từng từ nổi lên mờ→nét, êm) | typeCursor (gõ + con trỏ nháy)
  | glitch (nhiễu tách màu) | scramble (xáo ký tự rồi giải mã). `ease` (mọi khối có hiệu ứng vào/ra): spring | smooth | snappy |
  bouncy | elastic | linear; `mblur: true` = nhòe chuyển động khi bay nhanh. Toàn video: `style.motion: {ease, mblur}`.
- `overlay` — lớp hiệu ứng phủ, tự hoà trộn (screen…): `kind` lightleak (rò sáng) | flare (lóa ống kính, x/y = tâm) | rays (tia
  sáng) | bokeh | particles (hạt sáng bay) | sparkle (lấp lánh) | filmburn (cháy phim — đặt 0,8–1,5s quanh điểm nối) | dust
  (bụi xước phim) | grain (hạt nhiễu) | snow | confetti (pháo giấy); `amount` 0–150 (70), `color`, `density`, `speed`, `seed`,
  `blend`. Lớp mặc định z 18 (dưới phụ đề). Chỗ hợp: hook 3s đầu (lightleak/flare), điểm nối khác cảnh (filmburn/lightleak),
  con số lớn (flare), kêu gọi cuối (sparkle; quà/ưu đãi → confetti). Video chill/thơ: bokeh/particles nhẹ (amount 40–55).
  Tự đặt: `python scripts/ae.py tu-gan "<folder>" [--it|--nhieu] [--ghi-de]` (khối tự đặt có "auto": "ae", chạy lại sẽ thay).
- `shape` — hình TỰ VẼ RA (nét chạy, `draw` giây, mặc định 0.6): `kind` arrow | line (x,y → x2,y2, `bend` độ cong -0.6..0.6) |
  circle | box | bracket (tâm x,y + w,h — khoanh tay hơi méo, `rough: false` = tròn đều) | underline (x,y bắt đầu, w dài, `wave`,
  `marker` bút dạ) | check | cross (tâm x,y, w cỡ) | callout (chấm nháy ở x,y + đường gấp khúc tới x2,y2 + nhãn `text`).
  `color` (mặc định vàng theme), `width` nét, `glow`. x/y ≤ 1 = tỉ lệ khung. Dùng để CHỈ vào thứ đang nói (tay nắm cửa, ban công,
  con số trên màn hình) — xem sheet.jpg / check.jpg để lấy toạ độ. Khối chỉ vào vật đang chuyển động → BÁM VẬT THỂ (dưới).
- `text3d` — chữ khối 3D xoay trong không gian: `text`, `size` (140), `depth` (26), `face` solid|gold|chrome, `color`, `side`
  (màu thành), `motion` swing|spin|rise|tilt|float|zoom, `glow`, `x`, `y`. Dùng cho con số/từ chốt quan trọng (giá, "SIÊU PHẨM").
- `card3d` — ảnh/video trên mặt phẳng 3D, camera chuyển động: `src`, `move` orbit|flyIn|tiltIn|float|flip|dolly|swing, `w` (760),
  `ratio` (1.25 cao/rộng), `y` (tâm), `label`, `reflect`, `radius`. Hợp ảnh phối cảnh / mặt bằng / ảnh chụp màn hình thay cho pip.
- `scene` — CẢNH DỰNG SẴN theo tham số (điền nội dung từ brief, KHÔNG bịa số): `kind`
  intro (`title`, `kicker`, `sub`, `hl`: từ tô màu) | outro (`title`, `sub`, `handle`, rows = nút [{icon, text}]) |
  pricetable (`title`, rows "Nhãn: giá | …" hoặc [{label, value, note, icon, hl}] — số tự đếm lên, `count: false` để tắt) |
  compare (`a`/`b`: {name, value?, items: ["ưu điểm", "- nhược điểm"]}, `win`: "a"|"b"; hoặc dạng bảng rows [{label, a, b}]) |
  amenities (rows [{icon, text, dist}]) | stats (rows "Nhãn: số | …", 2 cột). `y`, `step` (giây giữa các dòng) hoặc `at`
  ([giây từ lúc khối hiện cho từng dòng] — canh đúng lúc nói), `bg` none|dim|dark|brand (mặc định intro/outro: dim), `light`
  (thẻ sáng), `accent`. Khối 4–8 giây, dòng thứ k hiện đúng lúc lời nói nhắc tới.
- BÁM VẬT THỂ (motion tracking): `python scripts/track.py "<folder>" <số thứ tự khối> [--x px --y px] [--r 60]` → ghi
  `trackPts` [[giây gốc, x, y]] vào khối; khối dời theo vật (mũi tên bám đầu mũi tên x2,y2; callout bám chấm x,y; khối khác bám
  tâm). Đặt khối lên đúng vật ở lúc khối bắt đầu rồi chạy. Chỉ bám trong 1 đoạn liền (qua điểm nối giữ vị trí cuối). Trình edit:
  nút "Bám vật thể" (tab Cơ bản của khối). Bỏ: `--xoa`.
- BÁM VẬT NÂNG CAO (cả hộp vật: ly, bóng, quả cam, đầu ngón tay; tự dò lại khi mất dấu) + hiệu ứng theo vật / ĐỔI ÁO →
  `huong-dan/hieu-ung-moi.md` mục 5–6 (`nho_may.py bamvat …`, `nho_may.py doiao …`). `bamvat gan` thay track.py khi vật xoay / bị che.
- ẢNH → VIDEO 2.5D (parallax): `python scripts/parallax.py "<folder>" "<ảnh>" [--move dolly|orbit|pan|rise|zoomout] [--dur 4]`
  → `assets/_xu-ly/<tên>_parallax_<move>.mp4` (độ sâu bằng mô hình Depth Anything V2 — tự tải lần đầu; không tải được thì ước lượng
  bằng tách người). Dùng làm `src` của broll/card3d thay cho ảnh tĩnh phối cảnh / nội thất (sống động hơn Ken Burns).
  Chạy nặng → gọi qua giao diện (trình edit: chọn ảnh trám → "Ảnh tĩnh → video 2.5D") hoặc chạy tại chỗ nếu giao diện đóng.
- Hiệu ứng khung `fx` thêm: glow (toả sáng — vùng sáng loé hào quang) | dreamy (mơ màng: glow + ấm nhẹ).
- BẮT NHỊP: `python scripts/ae.py bat-nhip "<folder>" [--sai 0.15]` — dời điểm hiện của zoom / overlay / shape / fx / chữ /
  3D / cảnh tới nhịp nhạc gần nhất (giữ độ dài; nhịp lấy từ plan.beats, chưa có thì dò từ plan.music). Khối không muốn dời: `"locked": true`.
- Phong cách có sẵn dùng các khối này: "Điện ảnh AE", "Năng động AE" (style.effects.overlay = danh sách kiểu lớp phủ ưa dùng,
  style.graphics.ghiChu = cách dùng shape / text3d / scene).
- Tool KHÔNG có: Lottie (cần file thiết kế), thay trời (sky replacement) — dùng gần nhất: overlay. 3D THẬT: xem mục dưới.

### 3D THẬT — Three.js (remotion/src/Three3D.tsx) — khối, ánh sáng, phản chiếu, bóng đổ thật
Khác `text3d` / `card3d` / `orbit` (vẽ bằng CSS, giả 3D): các khối dưới dựng cảnh 3D thật trên nền trong suốt đè lên video. Nặng hơn khối
thường → mỗi video 1–3 khối, mỗi khối 3–8 giây, cho Ý QUAN TRỌNG (hook giá, khoe căn, chốt vị trí). Xuất cần card đồ hoạ (render tự bật).
- `text3dPro` — CHỮ KHỐI KIM LOẠI: `{"type": "text3dPro", start, end, "text": "CĂN HỘ\nVIEW SÔNG" ("\n" xuống dòng), "sub": "Chỉ từ 2,9 tỷ"
  (dòng phụ nhỏ, trắng), "mat": gold|silver|chrome|copper|rose|white|black|color (+ "color"), "font": be-vietnam-pro|montserrat|playfair,
  "anim": drop (từng chữ lật rơi, mặc định)|rise|flip|spin|zoom, "size": 190 (px cỡ chữ), "depth": 0.28 (× cỡ chữ), "width": 920 (px tối
  đa — dòng dài tự co), "x": 540, "y": 650 (px tâm khối), "stagger": 0.06, "noGlint"/"noShadow"/"noSway": true để tắt vệt sáng / bóng /
  lắc}`. Mỗi dòng ≤ ~12 ký tự; IN HOA ngắn 1–3 từ như nhãn. Dùng thay `text3d` khi cần chữ chốt sang trọng (giá, tên dự án, "SIÊU PHẨM").
  Tránh mặt người nói (tranh_mat.py tính cả khối này). Riêng màu chữ trên nền: kim loại vàng/bạc tự có viền tối ở cạnh vát, nền rất sáng
  thì chọn `black` hoặc `color` đậm.
- `photo3d` — ẢNH BAY 3D QUANH NGƯỜI (thay `orbit` khi muốn chất 3D thật): `{"type": "photo3d", start, end, "items": [{"src": "assets/a.jpg",
  "caption": "Phòng khách"}, …] (4–6 ẢNH, không nhận video), "look": polaroid (khung trắng + chú thích, mặc định)|clean|glass,
  "hero": [{"i": 2, "at": 3.2, "hold": 1.5}] (ảnh số i — đếm từ 0 — rời vòng bay ra phóng to cạnh mặt lúc `at` giây tính từ lúc khối hiện,
  giữ `hold` giây rồi quay về; đặt `at` đúng lúc lời nói nhắc tới phòng / căn đó — tra words.json), "period": 7 (giây/vòng), "rx": 380
  (px bán kính), "tilt": 18 (độ nghiêng vòng), "cardW": 250, "dir": 1|-1, "heroX"/"heroY" (px, bỏ trống = phía đối diện người nói),
  "heroScale": 1.7, "flyIn": false (bỏ bay vào), "exit": false (bỏ bay ra), "behind": false (cả vòng trước người)}`. `cx` (0–1) / `cy` (px)
  bỏ trống = tự theo mặt (mat.json), ngang ngực. Nửa sau tự nằm SAU người (render tự tách người, chỉ khung 9:16). Khối 5–8 giây.
  Phụ đề / chữ khác không đặt trùng vùng vòng ảnh trong lúc khối chạy.
- `object3d` — VẬT THỂ 3D TRÊN MẶT ĐẤT CỦA CẢNH: `{"type": "object3d", start, end, "items": [{"kind": pin|house|tag|model, "x": 540, "y": 1150
  (px điểm vật CHẠM ĐẤT trên khung), "size": 260 (px cao), "at": 0.15 (giây trễ sau lúc khối hiện), "color", "lift" (px nhấc khỏi đất —
  ghim lơ lửng trên mái nhà: lift = cỡ nhà), "spin", "turn" (độ), "text"/"sub" (bảng giá: "3,2 TỶ" / "85m² · 2PN"), "mat" (chữ bảng giá),
  "src": "assets/x.glb" (kind model)}], "pitch": 24 (độ nhìn xuống đất), "noShadow"}`. Hợp: cảnh flycam / toàn cảnh khu đất (ghim + bảng giá
  lên đúng lô đất), cảnh mặt tiền (ngôi nhà mọc lên), chốt giá. Lấy x, y từ sheet.jpg / check.jpg (điểm trên mặt đất). Máy quay di
  chuyển → BÁM VẬT THỂ (`track.py`, như khối thường) để vật dính vào cảnh. Không bịa giá — chỉ lấy từ lời nói / brief.
  KIỂU XẾP `"layout"`: ring (vòng quay quanh người, mặc định) | fan (xoè quạt, `spread` độ, 70) | stack (xấp ảnh — ảnh trên cùng lần lượt
  lật ra sau, mỗi ảnh period/số ảnh giây) | wall (tường ảnh nghiêng, `cols`, `wallTurn` độ) | helix (xoắn ốc quay). Kiểu khác ring nên
  `"behind": false` và đặt `cx`/`cy` sang bên cạnh người nói (vd cx 0.32, cy 950). `hero` (phóng ảnh ra) dùng được với mọi kiểu.
- `screen3d` — MÀN HÌNH 3D cạnh / trước người nói: `{"type": "screen3d", start, end, "look": holo (kính hologram xanh, viền phát sáng, mở
  bung) | glass (kính mờ trắng) | device (máy tính bảng) | phone (điện thoại có tai thỏ, ratio 2.05, w 380) | curved (màn hình cong, w 900)
  | neon (bảng neon 2 ống hồng–xanh, chữ phát sáng) | tv (TV có chân đế) | billboard (bảng LED điểm sáng, chữ vàng) | card (thẻ trắng nổi,
  bóng đổ) | custom (tự thiết kế từ đầu), "frame": {…} (THIẾT KẾ KHUNG — xem dưới), "pageStyle": {…} (kiểu trang chữ), "pages": [{"src": "assets/a.mp4", "from": 3, "volume": 0} (VIDEO chạy
  khớp từng khung) | {"src": "assets/b.jpg"} | {"title": "Căn 2PN · 72 m²", "text": "View sông\nBan công Đông Nam", "sub": "…"} (trang chữ)],
  "x": 330, "y": 820 (px tâm), "w": 620 (px rộng), "ratio" (cao/rộng; 1.4 = dọc như điện thoại), "tiltY"/"tiltX" (độ nghiêng; mặc định
  quay vào phía giữa khung), "enter": unfold|fly|flip, "color" (màu hologram), "at": [giây trong khối — chuyển trang] (không ghi + không
  dò tay = tự chia đều)}`. Đặt ở khoảng trống cạnh người nói (xem mat.json), không đè mặt. Hợp: chiếu video căn / clip flycam cạnh người
  đang giới thiệu (device / glass + 1 trang video), thông tin căn dạng hologram.
  TỰ THIẾT KẾ KHUNG THEO Ý TƯỞNG (ưu tiên khi brief / phong cách có ý riêng — đừng chỉ chọn kiểu có sẵn): lấy kiểu gần nhất làm `look`
  (hoặc `custom`) rồi ghi `frame` (chỉ các thông số muốn đổi): `curve` (độ cong ngang, 0 phẳng, 40–90 cong), `corner` (bo góc 0–0.5),
  `bezel` {w px viền (0 = không khung), depth px dày, color, metal 0–1, rough 0–1}, `plate` {color, opacity} (tấm nền kính), `inset` (vùng
  nội dung 0.8–1), `glow` {color, width px, halo 0–1, pulse}, `neon` {color, color2, width, flicker}, `corners` bracket|dot|none,
  `scan` lines|led|grid|none (+ scanColor, scanOpacity), `reflection` 0–1, `shadow` 0–1, `notch`, `buttons`, `stand`, `transition`
  slide|fade|flip. `pageStyle` {bg "#màu" | ["#màu1","#màu2"] | "none", ink, accent, align left|center, font (font có trong tool — xem
  remotion/fonts.json), glow (chữ neon), titleSize}; từng trang ghi đè được bằng `style`. `enter` unfold|fly|flip|rise|fade, `color` = màu
  chủ đạo (viền / neon). Ví dụ ý tưởng → thiết kế:
  · "sang trọng, vàng kim" → look custom, frame {corner 0.08, bezel {w 10, depth 14, color "#c9a24a", metal 1, rough 0.2}, glow {color
    "#ffd27a", width 3, halo 0.8, pulse true}, reflection 0.4, shadow 0.4, corners "dot"}, pageStyle {bg ["#1a1206","#3a2a0c"], ink "#fff6dd",
    accent "#ffd27a", align "center", font "Playfair Display"}.
  · "công nghệ, tương lai" → look holo + frame {corners "bracket", scan "grid", glow {color "#7cf9ff", pulse true}}, enter unfold.
  · "trẻ trung, mạng xã hội" → look phone + pageStyle {bg ["#ff7a59","#ffb36b"], ink "#fff"}.
  · "điện ảnh, rộng" → look curved + frame {curve 90}, ratio 0.42.  · "quán bar / sự kiện đêm" → look neon, đổi color / neon.color2.
  · "tối giản, nhẹ nhàng" → look card + frame {corner 0.12, shadow 0.3}, pageStyle {accent màu thương hiệu}.
  Màu theo thương hiệu (brand.json) khi brief không nói gì. Ghi thiết kế vào bao-cao.md (để lần sau dùng lại cùng kiểu).
  THEO CỬ CHỈ TAY (người nói chỉ / vuốt trong clip): `python scripts/nho_may.py tay "<folder>" --khoi <số thứ tự khối>` → ghi `handPts`
  (đầu ngón trỏ + tâm, cỡ bàn tay theo thời gian) và `swipes` (mỗi lần vuốt ngang = lật trang; vuốt sang trái = trang sau) vào khối:
  màn hình nghiêng theo tay (`handFollow` 0–1), loé sáng chỗ ngón tay chạm, vòng sóng khi lật trang, bàn tay nằm ĐÈ LÊN kính
  (`handOver: false` để tắt; render tự tách người). Có swipes thì bỏ `at`. Số trang nên = số lần vuốt + 1 (dò được bao nhiêu lần vuốt
  thì in ra — thiếu trang thì thêm, thừa thì ghép). Đặt màn hình ở chỗ tay hay giơ lên (xem x, y trong handPts). Trình chỉnh sửa: nút
  "Dò cử chỉ tay" trong khối Màn hình 3D. Mô hình dò tay MediaPipe (tự tải lần đầu, chạy offline).
- Thêm font cho chữ 3D thật (máy phát triển): `python scripts/font3d.py <tên @fontsource> 800` → `remotion/src/fonts3d/`, khai báo trong
  FONTS3D (Three3D.tsx).
- Tốc độ video: `"speed": 1.2` (cả video), `"segSpeed": {"12.5": 2}` (riêng đoạn, khoá = giây bắt đầu đoạn trong video gốc). render.py áp lên bản xuất cuối (scripts/render.py `speed_ranges` / `apply_speed`). Tốc độ 0,1–16×; `"segCurve"` đường cong (hero | bullet | montage | jump | flashin | flashout); `"segAudio": {"<giây>": "keep|mute"}` (mặc định tự tắt tiếng gốc khi < 0,75× hoặc > 2,5×), `"segSmooth": {"<giây>": "mci|blend|off"}` (slow-motion tự trộn khung; mci = mượt nhất, xuất lâu).

