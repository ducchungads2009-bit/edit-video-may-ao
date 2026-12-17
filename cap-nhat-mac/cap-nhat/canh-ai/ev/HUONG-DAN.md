# Thư viện mẫu explainer — 129 cảnh vẽ bằng code (canh-ai/ev/)

Nguồn: github.com/doorlessai/explainer-video (MIT, `LICENSE-explainer-video.txt`), đưa vào tool ngày 17/12/2026.
Mỗi mẫu là một cảnh khoảng 24 giây vẽ bằng Canvas / SVG / Three.js theo phong cách của một kênh lớn (Vox, Kurzgesagt, Fern,
LEMMiNO, OverSimplified, 3Blue1Brown, Johnny Harris…). Dùng cho **mọi chủ đề**: kiến thức, tài chính, công nghệ, lịch sử,
địa lý, tâm lý, sản phẩm, vụ án, video ngắn… **Một video được dùng nhiều mẫu khác nhau**, mỗi khoảnh khắc chọn mẫu hợp nhất.

Danh sách đọc nhanh: `DANH-SACH.md` (8 nhóm) · dữ liệu: `catalog.json` · cách đạo diễn của repo gốc: `tham-khao/`.

## 1. Lệnh

```
canh_ai.py ev ds [--nhom 01..08] [--tim "map"]     # tìm mẫu
canh_ai.py ev xem <id>                              # STYLE.md: màu, nhịp, cách dựng, chỗ nên sửa
canh_ai.py ev thu <id> [--moc 3,10,20] [--doc]      # chụp mẫu gốc ra _cache/ev-thu/<id>/_thu.jpg (--doc: khung 9:16)
canh_ai.py ev moi "<dự án>" <tên> <id>              # chép vào <dự án>/canh/<tên>/ (+ MAU.md) để viết lại
canh_ai.py thu "<dự án>" <tên> [--moc …]            # xem thử bản đã viết lại
canh_ai.py kiem "<dự án>" <tên>                     # soát luật + font
```

Nhóm: 01 giới thiệu sản phẩm · 02 video ngắn viral, đếm ngược · 03 AI, công nghệ · 04 điều tra, vụ án · 05 kinh doanh, tiền,
bản đồ thế giới · 06 cách mọi thứ vận hành, mặt cắt 3D · 07 tư duy, tâm lý, sách · 08 tiểu luận điện ảnh.

## 2. Cách dùng trong video

1. Đọc kịch bản → chọn 1 mẫu cho từng khoảnh khắc cần đồ hoạ (số liệu → kinetic-data-poster / stat-chart-race; bản đồ →
   geohistory-map-chronicle / rise-fall-map-essay; hiện trường → fern-3d-crime-room; hồ sơ nhân vật → lemmino-noir-dossier;
   cơ chế máy móc → machine-cutaway-3d…). Xem `ev thu` trước khi chọn.
2. `ev moi` rồi **VIẾT LẠI** `index.html`: chữ gốc là tiếng Anh của bản demo, KHÔNG để nguyên. Đổi chữ, số, tên, mốc thời gian,
   hình vẽ theo nội dung video; bỏ các phần thừa. Giữ phong cách (màu, chuyển động máy, chất liệu, nhịp cắt) của mẫu.
3. **Thời lượng**: sửa `duration` trong `new ExplainerStage({ … duration: N })`, mảng `cuts` / `chapters` và `data-duration` của
   `<div id="root">` cho khớp độ dài khối (cảnh ngắn hơn khối thì cuối khối đứng hình). Thường 6–15 giây / cảnh.
4. Đặt vào video:
   - Video dài ngang (bảng dựng): `t|dur|canhai|{"canh":"canh/<tên>"}`. Mẫu explainer **phủ kín khung** (không trong suốt) →
     KHÔNG cần dòng `canh` nền bên dưới; đặt trong đoạn giọng đọc (tool tự cắt phần trùng MC).
   - Video thường / ngắn (plan.json): khối `{"type":"canhAI","canh":"canh/<tên>","start":…,"end":…}`. Khung 9:16 tự đổi theo
     w/h của khối (mọi mẫu đã có sẵn bố cục dọc theo `st.isPortrait`, `st.safe`).
   - `data` của khối đọc được trong cảnh: `stage.data` (vd. `stage.data.so ?? "1,8 triệu"`). Màu / font của phong cách:
     `stage.phongCach`.
5. `canh_ai.py thu` → mở `_thu.jpg` xem bằng mắt: chữ tiếng Việt dài hơn tiếng Anh ~20–40% → hay tràn khung / đè nhau.
   Dùng `maxWidth` của `stage.drawText`, giảm cỡ chữ hoặc xuống dòng (`stage.drawParagraph`).

## 3. Font tiếng Việt

Mẫu gốc gọi font hệ thống (Georgia, Arial, Inter, Impact, Menlo, Comic Sans, Rockwell…). `runtime/fonts-vi.js` (stage.js tự nạp)
đổi chúng sang font có đủ dấu trong thư viện của tool, và chờ font tải xong mới dựng cảnh:

| tên trong mẫu | font thật |
|---|---|
| Inter, Arial, Helvetica, SF Pro, system-ui, sans-serif | Inter |
| Georgia, serif, Iowan | Literata |
| Times New Roman | Crimson Pro · Palatino / Garamond → EB Garamond · Didot / Bodoni → Playfair Display |
| Impact | Anton · Arial Narrow → Roboto Condensed · DIN Condensed → Barlow Condensed |
| Menlo, Consolas, monospace | JetBrains Mono |
| Comic Sans, Chalkboard, cursive | Mali · Marker Felt / Chalkduster → Patrick Hand · Brush Script → Dancing Script |
| Rockwell, American Typewriter | Bitter · Arial Rounded → Nunito · Century Gothic → Lexend · Optima → Raleway |

Muốn hợp phong cách của video thì viết thẳng tên font trong thư viện (canh-ai/HUONG-DAN.md mục 4), ví dụ
`family: '"Be Vietnam Pro"'`, `ctx.font = '800 96px "Barlow Condensed"'`. Chữ vẽ lên canvas sau khi cảnh chạy luôn có dấu.

### Ảnh thường → tranh khắc nét mực (khac-anh.js)
Chân dung kiểu hồ sơ / báo cũ (mẫu lemmino-noir-dossier): đặt ảnh của dự án cạnh index.html của cảnh rồi
`import { napAnh, khacAnh } from "./lib/ev/runtime/khac-anh.js"; const tranh = khacAnh(await napAnh("chan-dung.jpg"), {cat:[x,y,rộng,cao], w:544, h:672});`
(`cat` theo tỉ lệ ảnh 0–1; `buoc` khoảng cách nét; `tuong`, `sang`; `mo:false` bỏ nền nhạt dần). Dùng được cho nhân vật, đồ vật, căn nhà.
Mẫu đã làm: cho-edit/_demo-ho-so/canh/ho-so (khối có `"data": {"anh": "chan-dung.jpg", "cat": [...]}`). Chỉ dùng ảnh của người đã đồng ý,
ảnh có giấy phép, hoặc nhân vật hư cấu — không gán ảnh người thật vào chuyện xấu / vụ án họ không liên quan.

### Mẫu vẽ chữ bằng đường tự vẽ (không dùng font)
Các mẫu sau có bảng chữ cái tự vẽ, chỉ có A–Z: wealth-compounding, rich-vs-broke-cashflow, pareto-80-20-lever, macro-cycle-clock,
satire-punch-explainer, sports-telestrator, sunnyv2-rise-fall, dayone-docu-essay, domain-knowledge-poster, mindset-minimal-ink,
branch-hardware-3d, naval-convoy-chart. Viết chữ Việt vào là thiếu dấu hoặc lỗi. Cách sửa:
- Bảng chữ TÔ ĐẶC (`[bề rộng, "M… Z"]`, tô bằng fill): `import { boSungViet } from "./lib/ev/runtime/chu-duong.js";` rồi gọi
  `boSungViet(<tên bảng>, {kieu: "cat"})` NGAY SAU khi khai báo bảng (kieu: "cat" chữ cắt đậm · "sach" Be Vietnam Pro · "tay" viết tay).
  Đã làm mẫu: cho-edit/_demo-explainer/canh/lai-kep.
- Chữ NÉT ĐƠN (vẽ bằng stroke, vd. rich-vs-broke-cashflow): thay hàm vẽ chữ bằng `ctx.font` + `fillText` font có dấu
  (mẫu: cho-edit/_demo-explainer/canh/hai-con-duong, hàm `word`).

## 4. Luật

- Giữ hàm thuần theo t: không `Math.random()`, `Date.now()`, `requestAnimationFrame`; dùng `createRng(seed)`, `noise2D` (motion.js).
- `new THREE.WebGLRenderer({ preserveDrawingBuffer: true, … })` (bộ chuyển đã thêm sẵn — giữ khi viết lại).
- Tiếng: `events` (sfx) và `bgm` trong mẫu bị bỏ qua — tiếng hiệu ứng đặt bằng khối / dòng bảng dựng như mọi cảnh AI (`sfx`, `sfx2`).
- Mẫu đánh dấu [3D] (Three.js, đổ bóng) dựng chậm hơn nhiều so với mẫu 2D → video dài dùng 2–5 cảnh 3D, phần còn lại 2D.
- Không đưa tên / logo kênh gốc (Vox, Kurzgesagt…) vào video — chỉ mượn phong cách.
- Không sửa `canh-ai/ev/mau/*` (bản gốc); chỉ sửa bản đã chép trong dự án. Runtime: `canh-ai/ev/runtime` → `canh_ai.py lib`
  chép sang `canh-ai/lib/ev/runtime` (mọi cảnh nạp `./lib/ev/runtime/stage.js`).

## 5. Đã bỏ
- 3 mẫu dựng video giới thiệu repo GitHub (cli-terminal-launch, github-3d-skyline, macbook-3d-showcase) — cần dữ liệu repo.
- Lệnh render / giọng đọc edge-tts / nhạc nền / mix của repo gốc (tool đã có giọng thật, kho nhạc, bộ dựng riêng).
- Phần quảng cáo dịch vụ ngoài trong SKILL.md gốc.
