# Phong cách “AI TỰ SÁNG TẠO” — AI tự nghĩ phong cách riêng theo ý tưởng của người dùng
(Bản máy ảo: mọi lệnh `python scripts/X.py …` dưới đây = `./chay.sh X.py …`. Thông số khối: TAI-LIEU.md. Chữ "Claude" = bạn.)
MẶC ĐỊNH khi dự án không chọn phong cách (13/12/2026). Đọc khi `phongcach.py tron` báo “AI TỰ SÁNG TẠO” (dự án chọn ô ✨ AI tự sáng tạo, Đơn edit ghi “Phong cách: AI tự sáng tạo”,
hoặc người dùng nói “tự sáng tạo / tự do / đừng theo mẫu”). Bật cho dự án: `python scripts/phongcach.py chon "<folder>" "_sangtao"`.

Mục tiêu: KHÔNG chọn sẵn 1 bộ rồi đổ nội dung vào. Đọc ý tưởng của người dùng → tự đặt ra một ngôn ngữ hình ảnh riêng cho video
này (màu, chữ, chuyển động, nhịp, đồ hoạ), được LẤY Ý từ nhiều bộ có sẵn nếu hợp, và được tự viết cảnh đồ hoạ riêng cho chỗ quan trọng.
Mỗi video một vẻ — nhưng TRONG một video phải nhất quán (cùng 1 bảng màu, ≤ 2–3 font, cùng một kiểu chữ hiện).

⭐ ƯU TIÊN SÁNG TẠO + CHUYÊN NGHIỆP (người dùng chốt 17/12/2026): "không sợ sai, sai thì sửa". Giữa phương án AN TOÀN mà nhạt và
phương án ĐẸP mà phải thử — chọn phương án đẹp, rồi XEM và SỬA (mục 4g). Chỉ mục 5 (luật cứng) là không được phá. Đồ hoạ không được là
"hình phẳng dán lên video": mỗi video phải có (1) LỚP ÁNH SÁNG ở hook, con số chính, CTA (mục 4g); (2) ít nhất 1 đồ hoạ TƯƠNG TÁC VỚI
CẢNH — chữ sau người (`behind`), thẻ đi theo vật (`gan`), hiệu ứng theo lời nói (mục 4e), màu chữ lấy từ màu trong hình; (3) 1 khoảnh
khắc "chữ ký" (chữ VFX / VFX bám vật / cảnh tự vẽ) đúng câu đắt nhất.

## 1. Đọc ý tưởng (5 phút đầu, trước dàn ý)
- Nguồn ý tưởng, ưu tiên: dòng “Ý tưởng / cảm giác / phong cách” trong brief hoặc Đơn edit → ghi chú clip → lời thoại → hình (sheet.jpg).
  Người dùng tả cảm giác (“mộc mạc như tạp chí kiến trúc”, “vui kiểu hoạt hình”, “sang mà ấm”, “như phim Wes Anderson”) → bám sát.
- Không có ý tưởng nào → tự rút từ nội dung: sản phẩm / nơi chốn / người nói là ai, khán giả là ai, muốn họ cảm thấy gì.
- Viết 1 câu ĐỀ BÀI THIẾT KẾ: “Video này trông như <một vật có thật trong thế giới của chủ đề>” — vd căn hộ ven sông → “trang tạp chí
  du lịch in giấy mờ, màu nước sông và cát”; quán phở → “bảng hiệu sơn tay + giấy gói báo cũ”; khóa học tài chính → “sổ kế toán kẻ ô + bút
  dạ đỏ”. Ý tưởng lấy từ chính chủ đề, không lấy cái “đẹp chung chung”.

## 2. Ghép phong cách — tự đặt hoặc mượn từng mục
Phong cách có 11 mục: chu · phude · chuyencanh · hieuung · dohoa · bocuc · icon · minhhoa · amthanh · mau · nhip.
- Xem thư viện: `python scripts/phongcach.py ds` (mô tả từng bộ) · `... xem "<bộ>"` (thông số + ghi chú). Mục nào một bộ có sẵn làm
  ĐÚNG ý → MƯỢN (khai trong `"lay"`), khỏi tự viết. Mượn từ nhiều bộ khác nhau cũng được, nhưng ≤ 3 bộ cho đỡ loạn.
- Mục còn lại tự đặt trong `"style"` / `"plan"` (cùng cấu trúc phong-cach.json của các bộ — mở 1 bộ gần ý nhất làm khung rồi sửa).
- Font: chọn theo mục 4c (đã cài: `./chay.sh phongcach.py fonts`; kho 519 font: `./chay.sh font_moi.py tim`) — đừng quay về
  Noto Serif Display + Hanken Grotesk theo thói quen. 1 font tiêu đề có cá tính + 1 font thân dễ đọc.
  Font viết tay / thư pháp chỉ cho chữ ngắn, không cho số. Ghi mọi font dùng thêm vào `style.fonts`.
- Màu: 1 màu chủ đạo + 1 màu phụ + 1 màu nhấn, lấy từ chủ đề (màu sản phẩm, màu nơi chốn trong clip). `plan.theme` cho thẻ đồ hoạ,
  `style.accent`, `style.text.hlColor`. Chỉnh màu video (`plan.color`) cho hợp không khí.
- Chuyển động: chọn 1 “tính cách” rồi giữ suốt video (mềm — blur/rise/fade · nảy — pop/bounce/stagger · sắc — maskUp/wipe/cut ·
  máy — typeCursor/scramble). Nhịp cắt theo năng lượng lời nói / nhạc.

## 3. Ghi file
`<folder>/sang-tao/phong-cach.json` (font / màu trong ví dụ chỉ minh hoạ cấu trúc — KHÔNG chép, chọn theo mục 4c):
```json
{"ten": "Tạp chí ven sông", "y_tuong": "trang tạp chí du lịch in giấy mờ, màu nước sông và cát",
 "mo_ta": "1–2 câu như mô tả một bộ trong thư viện", "nhom": "bds",
 "lay": {"phude": "Editorial xanh", "amthanh": "Review căn hộ sáng"},
 "style": {"font": "Be Vietnam Pro", "heading": "Cormorant Garamond", "fonts": ["Dancing Script"], "accent": "#2F6F73",
           "text": {"look": "clean", "anim": "rise", "hlColor": "#E9C46A", "hlStyle": "marker", "upper": false},
           "layout": {"align": "left", "marginX": 80}, "icons": {"kind": "lucide"}, "effects": {"zoom": "ít"},
           "broll": {"enter": "fade", "kenburns": true}, "graphics": {"ghiChu": "khối nên dùng: phrase, note, canhAI mở đầu"}},
 "plan": {"theme": {"light": "#F4EBDD", "mid": "#2F6F73", "dark": "#173B3E", "gold1": "#E9C46A", "gold2": "#D4A373"},
          "transition": "fade", "color": {"warmth": 8, "saturation": 94}},
 "thanhPhan": {"chu": "mô tả ngắn từng mục tự đặt", "mau": "…"}}
```
`<folder>/sang-tao/ghi-chu.md`: cách dựng cụ thể (hook 3s đầu trông thế nào, mỗi loại chữ hiện ra sao, dùng khối gì cho ý nào, chỗ
nào dùng cảnh tự vẽ, nhạc tâm trạng gì). Rồi chạy lại `python scripts/phongcach.py tron "<folder>"` — render tự trộn như bộ thường.

## 4. Được tự do hơn ở đồ hoạ
- Khối có sẵn (TAI-LIEU.md, mục Bước 5 và các khối nâng cao) vẫn là nền; chọn khối theo ý tưởng, không theo thói quen.
- KHOẢNH KHẮC QUAN TRỌNG (hook, con số chính, kết) được TỰ VIẾT cảnh riêng bằng khối `canhAI` (TAI-LIEU.md, mục CẢNH AI; canh-ai/HUONG-DAN.md):
  lấy cảm hứng từ thư viện 104 mẫu (`canh_ai.py ds --tim "<từ>"`) hoặc nghĩ mới theo đề bài thiết kế; chữ trong cảnh dùng font của
  phong cách. Xem thử bằng `canh_ai.py thu` trước khi đưa vào plan. Ngoài các khoảnh khắc này, được tự vẽ hẳn KHUNG HÌNH minh hoạ ở bất kỳ
  đoạn nào cần cho dễ hiểu — xem mục 4f.
- Không cần mọi thứ đều lạ: một ý tưởng rõ + làm kỹ tốt hơn nhồi nhiều kiểu.
- FONT KHÔNG BÓ TRONG DANH SÁCH: kho 519 font Google có tiếng Việt (`remotion/fonts-kho.json`). Ghi tên font nào trong kho vào plan /
  phong cách → `render.py` TỰ CÀI lúc xuất (cần mạng tới registry.npmjs.org). Tìm: `./chay.sh font_moi.py tim [từ] --loai serif|sans|display|script`;
  xem dáng chữ trước: `./chay.sh font_moi.py mau "<Tên>"` → `_cache/font-mau.jpg` (XEM ẢNH: có font đủ dấu nhưng đặt dấu lệch).
  CẤM (đặt dấu tiếng Việt sai, tool tự chặn — `font_moi.LOAI`): Francois One, Tektur, Vina Sans, Unica One, Ballet,
  Bricolage Grotesque, Unbounded, League Spartan, Plus Jakarta Sans, Pinyon Script. Không dùng font ngoài Google Fonts.

## 4c. CHỮ & NHÃN — đừng để "nhìn là biết AI dựng", và ĐỪNG GIỐNG VIDEO TRƯỚC
⚠ Lỗi đã gặp (16/12): nhiều video tự sáng tạo liền nhau cùng Noto Serif Display + Hanken Grotesk, cùng kiểu chữ bật từng ký tự
(chu-tap-chi mặc định) → nhìn như 1 bộ mẫu. "Tự sáng tạo" mà lặp lại là SAI. Luật:
- ⚠ KHUNG BO TRÒN KIỂU VIÊN THUỐC = dấu hiệu "AI dựng" (người dùng nhắc 17/12): chip kính mờ bo tròn, nút bo tròn, hộp chữ bo tròn
  đặt khắp video. HẠN CHẾ: đặt `style.goc` = "vuong" (góc vuông) hoặc "nhe" (≤ 6px) cho mọi phong cách tự sáng tạo (trừ phong cách cố ý
  mềm: trẻ em, dễ thương, mẹ & bé). Ưu tiên nhãn KHÔNG khung: chữ trần có bóng / viền, gạch chân, vạch dọc bên trái, số to + chú thích
  nhỏ, chữ tạp chí, bút dạ quang (`hlStyle: marker`), dải băng chéo (`look: skew`/`tape`), góc khung chữ L. Chip / CTA chỉ khi thật cần
  (≤ 2 mỗi video), và dùng góc vuông. Không dùng `look: pill2` / `chat` trừ khi ý tưởng đòi (bong bóng tin nhắn thật).
- TRƯỚC KHI CHỌN FONT: đọc dòng "GỢI Ý NGẪU NHIÊN" (và "ĐÃ DÙNG GẦN ĐÂY" nếu có) mà `./chay.sh phongcach.py tron` in ra. Máy ảo mỗi
  lần là máy mới nên không nhớ video trước → KHÔNG dùng Noto Serif Display / Hanken Grotesk / Fraunces trừ khi người dùng yêu cầu
  hoặc đề bài thiết kế thật sự cần (ghi lý do vào ghi-chu.md). Gợi ý ngẫu nhiên là điểm xuất phát, đổi được nếu không hợp ý tưởng.
- Font đi từ ĐỀ BÀI THIẾT KẾ, không từ danh sách quen tay: "sổ kế toán" → mono / grotesk hẹp; "bảng hiệu sơn tay" → display dày
  hoặc viết tay; "tạp chí sang" → serif tương phản cao; "công nghệ" → grotesk hình học; "trẻ, vui" → sans tròn / display nảy.
  Tra `./chay.sh font_moi.py tim [từ] --loai display|serif|sans|hand` (519 font, tự cài khi dùng).
- Họ font để chọn (KHÔNG có "mặc định", đừng lấy tên đầu danh sách):
  · serif tương phản: Imbue, Prata, Fraunces, Yeseva One, Playfair 2, Gideon Roman, Viaoda Libre, Luxurious Roman, Noto Serif Display
  · serif đọc: Literata, Newsreader, Spectral, EB Garamond, Petrona, Source Serif 4, Alegreya, Montagu Slab, Bitter
  · grotesk / sans: Geologica, Archivo, Space Grotesk, Onest, Epilogue, Inter Tight, Lexend Exa, Mona Sans, Geist, Commissioner,
    SUSE, Afacad, Work Sans, Public Sans, Chivo, Encode Sans, Hanken Grotesk
  · hẹp / poster: Big Shoulders Display, Barlow Semi Condensed, Roboto Condensed, League Gothic, Alumni Sans, Saira, Jaro
  · display cá tính: Calistoga, Chonburi, Sigmar, Rowdies, Protest Strike, Goldman, Grandstander, Phudu
  · tròn / thân thiện: Quicksand, Comfortaa, Nunito Sans, Mulish, Kanit, Prompt, Mitr
  · viết tay (1–2 chữ, không số): Moon Dance, Birthstone, Hurricane, Imperial Script, Charm, Allura, Corinthia, Playball
  Cặp font có thể là serif + grotesk, NHƯNG cũng có thể là hẹp + mono, display + tròn, một họ nhiều độ đậm… Chênh cỡ chữ lớn / nhỏ
  ≥ 3 lần. Font mới phải XEM ẢNH dấu tiếng Việt (`./chay.sh font_moi.py mau "<Tên>"`) — chữ thử nên có “Đặng Ước Ẩm Hồ tỷ”.
  KHÔNG dùng các font trong danh sách CẤM ở mục 4 (FONT KHÔNG BÓ TRONG DANH SÁCH).
- CÁCH CHỮ HIỆN là một phần tính cách phong cách — chọn theo mục 2 (mềm / nảy / sắc / máy) và ghi `style.text.anim`.
  Hệ chữ tạp chí `chu-tap-chi` giờ TỰ THEO phong cách: font = style.heading / style.font, màu nhấn = style.text.hlColor,
  cách hiện suy từ style.text.anim (hoặc `data.hien`): `truot` (cả dòng trượt sau mặt nạ) · `bat` (ký tự bật lên) · `mo` (tan mờ →
  nét) · `go` (gõ chữ) · `lat` (lật 3D) · `phong` (từ phóng to về) · `gian` (giãn chữ + mờ). Đừng ghi `fontChinh` = Noto Serif
  Display / `fontNho` = Hanken Grotesk theo thói quen nữa.
- KHÔNG dùng nhãn hộp bo tròn có icon (`chip`) và thẻ kính mặc định ở chế độ này. Cho nhãn / tiêu đề / số liệu, chọn 1 trong:
  (a) `chu-tap-chi` (`./chay.sh canh_ai.py moi "<du-an>" chu --san chu-tap-chi`; kiểu `muc-so` · `hai-tang` · `chu-to` · `goc` ·
      `doc` · kiểu khác = chỉ dòng chữ nhỏ (`chinh: ""`); `"chinh": "Hồ bơi *vô cực*"` = phần nghiêng màu nhấn). Khối mẫu:
      `{"type":"canhAI","canh":"canh/chu","start":…,"end":…,"z":32,"fadeIn":0,"fadeOut":0,"data":{"kieu":"muc-so","muc":"01",
      "tren":"Tiện ích","chinh":"Hồ bơi\n*vô cực*","phu":"tầng 30 · nhìn ra vịnh","y":300}}`
  (b) khối chữ thường (`text`, `phrase`, `note`…) với look / anim của phong cách (TAI-LIEU.md) — nhiều video hợp cách này hơn;
  (c) TỰ VIẾT 1 cảnh chữ mới theo đề bài thiết kế (canh-ai/HUONG-DAN.md) — vd tem đóng dấu, nhãn băng keo, chữ phấn bảng, dòng
      chữ chạy như bảng giờ tàu, nhãn giá gắn dây.
- Số liệu: font có số hiện đại. Cormorant / Playfair (bản cũ) số kiểu cổ ("10" như "ıo") → số dùng font khác.
- Chữ 3D (text3dPro) theo ĐÚNG font và độ dày của phong cách (serif mảnh, màu champagne / vàng nhạt cho sang trọng); khối vàng đậm
  Montserrat chỉ hợp video mở bán sôi động.

## 4b. Có mạng / không có mạng
Xem `.mang.json` (cai-may-ao.sh ghi). Phong cách tự sáng tạo KHÔNG cần mạng: font, chữ, thẻ, cảnh AI, chữ 3D, lớp phủ, nhạc trong kho đều có sẵn.
Mạng "co" → được thêm ảnh địa danh / ảnh dự án / bản đồ nếu hợp ý tưởng. Mạng "khong" → dựng hoàn toàn bằng clip + đồ hoạ tự vẽ (cảnh AI
vẽ minh hoạ thay ảnh stock, nhãn chữ thay bản đồ); không dừng hỏi, ghi vào báo cáo những gì đã thay.

## 4d. CHUYỂN CẢNH ĐỒ HOẠ (cảnh dựng sẵn `chuyen-canh`)
Điểm nối lớn (đổi bối cảnh, đổi clip, sang phần mới) không chỉ mờ chồng: chép `./chay.sh canh_ai.py moi "<folder>" cc --san chuyen-canh`,
đặt khối GIỮA điểm nối (start = điểm nối − 0,4; end = điểm nối + 0,4; z 40; fadeIn 0, fadeOut 0) — giữa khối che kín 100%:
`{"type":"canhAI","canh":"canh/cc","start":10.06,"end":10.86,"z":40,"fadeIn":0,"fadeOut":0,"sfx":"whoosh-manh","data":{"kieu":"xe-cheo","mau":["<màu chính>","<phụ>","<nhấn>"]}}`
Kiểu: `xe-cheo` (3 dải chéo quét qua — năng động) · `mo-tron` (đốm nở thành vòng tròn che rồi khoét lỗ mở cảnh — "x","y" = tâm, đặt ở chỗ
tay bấm / vật chính) · `rem` (rèm dọc sập rồi rút). Màu theo bảng màu phong cách. Tối đa 2–3 lần / video, chỉ ở điểm nối quan trọng;
chỗ cắt nhanh liền nhau thì `"cutFx": "bump"` (zoom giật). Chuyển cảnh đã có tiếng → bỏ sfx của khối hiện cùng lúc (soat báo "sát nhau").
CHUYỂN CẢNH BẰNG CHÍNH HÌNH giữa 2 ảnh/video trám (broll) liền nhau — không màn che, 2 cảnh tự chuyển động / bị mặt nạ / chia dải /
chớp để nối vào nhau. Mỗi kiểu là 1 FILE MÔ TẢ JSON. **AI PHẢI TỰ SÁNG TẠO 1–3 kiểu riêng cho mỗi video** trong `<dự án>/noi/<tên>.json`,
nghĩ từ nội dung + phong cách (biển → sóng / chân trời, kiến trúc → cửa sổ / rèm, sang → lỗ tròn chậm + chớp vàng, sale → dải nhanh…),
cộng thêm mẫu ở `noi-mau/` (zoom-xuyen, lia, xoay, day-len, cua-so, mo-tron, rem-sap, dai-truot, chop-sang, thoi-xoay).
Đọc `noi-mau/HUONG-DAN.md` TRƯỚC khi viết. Ghi ở broll ĐẾN `"noi": "<tên>"` (`"noiDur"` giây; broll trước kết thúc đúng lúc broll này
bắt đầu, cùng z). Kiểm tra mỗi kiểu mới bằng `./chay.sh render.py "<folder>" --check` ở t−0,2 / t / t+0,2 (dựng thử nhanh không cần Chrome: `./chay.sh hoc_noi.py ve <tên> a.png b.png thu.mp4`). Kèm sfx hợp chuyển động ở broll đến.
Video montage cảnh trám (kiểu Vịnh Ngọc): 3–5 điểm nối dùng kiểu này, còn lại cắt thẳng theo nhịp — đừng dùng cùng 1 kiểu liên tục.

## 4f. KHUNG HÌNH TỰ VẼ — không nhất thiết 100% dùng clip / ảnh người dùng gửi
Người dùng cho phép (16/12): khi cần, AI ĐƯỢC tự vẽ hẳn khung hình riêng bằng tool — miễn sinh động, trực quan, dễ hiểu.
Clip / ảnh người dùng gửi vẫn là chính, nhưng không phải chỗ nào cũng phải là source.
- NÊN tự vẽ khi hình minh hoạ giúp hiểu nhanh hơn clip:
  · ý trừu tượng / khó quay: lãi suất, dòng tiền, pháp lý, quy trình nhiều bước, "vì sao", so sánh A với B, trước / sau;
  · số liệu: giá, %, diện tích, tiến độ, khoảng cách, thời gian → biểu đồ, thước đo, đồng hồ đếm, thanh tiến độ, bản đồ sơ đồ;
  · vị trí / kết nối: sơ đồ đường đi, vòng bán kính, mặt bằng đơn giản, tuyến tiện ích (`tuyen-tien-ich`);
  · khi source thiếu, mờ, rung, lặp lại hoặc đoạn lời dài mà clip không đổi gì (> 8s nhàm);
  · mở đầu (hook) và kết (kêu gọi) để video có "khung" riêng.
- Cách làm: khối `canhAI` (TAI-LIEU.md mục CẢNH AI, canh-ai/HUONG-DAN.md).
  · Kín khung: `./chay.sh canh_ai.py moi "<du-an>" <ten> --nen mau` (cảnh tự vẽ nền theo bảng màu phong cách), z như broll, 3–8 giây.
  · Nửa khung / đè clip: `--nen trong`, đặt ở vùng trống, không đè mặt người nói và vùng phụ đề.
  · Lấy ý từ thư viện (`./chay.sh canh_ai.py ds --tim "<từ>"`, cảnh dựng sẵn: bieu-do-vay, tuyen-tien-ich, du-lich, mau-nuoc,
    the-tin-rao, tin-nhan, terminal, art-deco, bauhaus…) hoặc TỰ VIẾT cảnh mới theo đề bài thiết kế.
  · Màu, font, cách chữ hiện theo phong cách của video (mục 2, 4c). Hình phải CHUYỂN ĐỘNG suốt cảnh (vẽ dần, đếm số, mũi tên chạy,
    camera trôi nhẹ) — không làm slide đứng yên. Mỗi cảnh 1 ý, chữ ngắn, đọc kịp trong 2 giây.
  · Đỉnh của cảnh (số hiện đủ, mũi tên tới đích) trùng đúng chữ khoá trong lời (bảng nhịp 4a); có tiếng đi kèm (whoosh / pop / tick).
  · XEM `./chay.sh canh_ai.py thu` (_thu.jpg) trước khi đưa vào plan.
- Giới hạn:
  · KHÔNG vẽ giả ẢNH THẬT của sản phẩm / dự án (nội thất, mặt tiền, view) để người xem tưởng là thật — hình tự vẽ phải nhìn rõ là đồ hoạ
    minh hoạ. Có ảnh thật của dự án thì vẫn dùng ảnh thật cho phần "trông như thế nào".
  · Số liệu, tên, giá trong hình tự vẽ phải đúng brief / lời nói.
  · Video có người nói: cảnh tự vẽ kín khung tối đa ~40% thời lượng; câu cảm xúc / lời hứa quan trọng giữ mặt người nói.
    Không có source hoặc source rất ít → được dựng phần lớn bằng hình tự vẽ (ghi rõ trong bao-cao.md).
- Ghi vào bảng nhịp (ghi-chu.md) đoạn nào dùng hình tự vẽ và VÌ SAO; bao-cao.md liệt kê các cảnh tự vẽ.

## 4a. Đạo diễn theo kịch bản — BẢNG NHỊP trước khi viết plan
CHẠY TRƯỚC: `./chay.sh dao_dien.py "<du-an>"` → `_work/dao-dien.md`: tách câu, đoán vai trò từng câu (hook / liệt kê / số liệu / cao trào /
kêu gọi…), TỪ ĐƯỢC NHẤN GIỌNG (to + cao + kéo dài, có mốc giây), chỗ ngắt để cắt. Bản nháp — sửa theo ý tưởng, chép bảng vào ghi-chu.md.
Video có người nói: `./chay.sh dao_dien.py "<du-an>" --zoom` tự thêm zoom giật / êm (theo phong cách) ở các từ nhấn mạnh nhất (cách ≥ 4s,
tối đa 6), cùng `canh_co.py` (đổi cỡ cảnh toàn–trung–cận ở chỗ ngắt câu).
Luật nhịp: đỉnh hiệu ứng đúng chữ khoá (không ở đầu câu); sau khoảnh khắc mạnh 2–4s "thở"; mỗi kỹ thuật mạnh (nổ hạt, 3D bay, zoom giật) ≤ 1–2 lần
/ video; hiệu ứng mạnh nào cũng có tiếng đi kèm (thư viện tiếng thật CC0, mỗi tên có biến thể `~2`, `~3` — render tự xoay vòng; tên mới:
vo-kinh, bass-drop, reverse, thud, coin).

## 4e. VFX CHỦ ĐỘNG — hiệu ứng bám theo vật + CHỮ VFX, AI tự tìm chỗ và tự nghĩ hiệu ứng (kiểu "AI edit VFX")
Video có NGƯỜI NÓI → LUÔN chạy `./chay.sh san_vfx.py "<du-an>"` (sau prepare, trước bảng nhịp) và XEM `_work/san-vfx.jpg` +
`_work/san-vfx.md`: nó tự tìm lúc người nói CẦM VẬT, TUNG VẬT, VIẾT / CHỈ TAY trên không, áo sáng trơn (đổi áo được), cận mặt —
kèm lời nói lúc đó + lệnh dựng in sẵn. Không ai phải chỉ chỗ; người dùng KHÔNG cần dặn.
1. HIỆU ỨNG THEO NỘI DUNG — nói gì làm nấy. Đọc mục A "THEO LỜI NÓI" của san-vfx.md TRƯỚC: lời nhắc "quả cầu" thì hiệu ứng ở
   quả cầu, "cái cốc" thì ở cái cốc, "cái áo" thì đổi áo, "khuôn mặt / cảm xúc" thì lưới mặt, "giá …" thì con số đó thành chữ VFX
   đi theo món đồ — ĐÚNG vật được nói, ĐÚNG lúc nói (hiệu ứng bắt đầu ~0,3 giây trước chữ đó, đỉnh trùng chữ đó, giữ tới hết câu).
   Bộ từ của san_vfx chỉ là trợ giúp: TỰ ĐỌC transcript để bắt cả cách nói khác ("cái này", "nó", "món này", "em này", tên riêng của
   sản phẩm) và xem khung hình lúc đó vật nào đang được cầm / chỉ. Không làm hiệu ứng cho vật KHÔNG được nhắc (trừ khi đó là
   hành động nổi bật — tung bóng — và câu đang ở cao trào). Hành động mà lời không nhắc → để yên hoặc chỉ hiệu ứng rất nhẹ.
   Lời nhắc vật mà trong hình KHÔNG có vật: dùng chữ VFX cho cụm từ đó, hoặc gắn hiệu ứng vào bàn tay (`do --tay` + `lua` /
   `nangluong` = quả cầu năng lượng trong tay) nếu người nói đang giơ tay như cầm, hoặc cảnh AI minh hoạ.
   Mỗi video 1–3 khoảnh khắc mạnh nhất (đưa vào BẢNG NHỊP, có tiếng đi kèm). Không ép khi không khớp.
2. Chọn kiểu hiệu ứng theo NGHĨA của vật / câu: đồ nóng → `hoi`; đồ lạnh → `bang`; quả cầu / năng lượng / cao trào → `nangluong`
   khi cầm, `lua` đúng đoạn bay; công nghệ / AI → `set`, `holo`; giới thiệu món / giá → `ngam` + thẻ hoặc chữ VFX đi theo vật
   (`chu_vfx.py --bam`, `bam_vat.py gan`); tên / chữ ký → `muc` (chép ra vùng trống, `--lat`) rồi chữ in; cảm xúc / "AI đọc khuôn
   mặt" → `do --mat` + `luoi-mat`; áo, "thử đồ", Noel, Tết, đổi phong cách → `doi_ao.py` (kiểu áo theo lời: "áo len" → len-noel,
   "áo đen" → mau:#1e1d1f…). HIEU-UNG-MOI.md mục 5–7.
3. KHÔNG có hiệu ứng hợp ý? TỰ VIẾT kiểu mới `bam-fx/<kiểu>.py` (bam-fx/HUONG-DAN.md: hàm `ve(c)` vẽ lên 3 lớp sáng theo hộp vật,
   chuyển động là hàm của thời gian) — ví dụ vật hút hạt vào như nam châm, vòng sóng âm khi gõ, cánh hoa bay quanh bó hoa, đồng
   xu bắn ra khi nói "tiết kiệm". `bam_vat.py thu …` xem 4 khung → sửa tới đẹp → `ve`. Kiểu hay giữ lại cho video sau.
4. Kết hợp lớp: hiệu ứng bám vật (blenderFx z 36) + chữ / thẻ tiếng Việt bằng khối thường gắn theo vật (`gan`) + tiếng (whoosh khi
   tung, pop khi thẻ hiện, sparkle khi quét). Chữ to "đè" đúng từ khoá như phần còn lại của bảng nhịp.
5. Luôn XEM ảnh soát của bước dò (`_work/bam/<tên>.jpg`) và ảnh thử (`thu-<tên>-<kiểu>.jpg`) trước khi đưa vào plan. Dò lệch → đổi
   cách dò (ô `--hop` sát vật / `--mau` + `--vung`), không đưa hiệu ứng lệch vào video.
6. CHỮ VFX (`scripts/chu_vfx.py`, kiểu ở `chu-fx/`) cho 1–3 câu / từ khoá ĐẮT NHẤT trong bảng nhịp (hook 3 giây đầu, con số chính,
   cao trào, câu kết) — phần chữ còn lại vẫn là khối text thường cho đồng bộ. Chọn kiểu theo nghĩa: hé lộ / mở đầu → `hat-vao`;
   giá, tên dự án, thương hiệu → `quet`; "hot", sale, bùng nổ → `lua`; công nghệ, AI, sốc → `dien`; sự thật, bất ngờ, tin nóng →
   `glitch`; đêm, quán, trẻ trung → `neon`; kết, "biến mất", "không còn" → `hat-ra`. Font = font tiêu đề của phong cách (`--font`),
   màu theo bảng màu phong cách (`--mau`, `--mau2`). Chữ nói về MÓN ĐỒ đang cầm → `--bam <tên vật>` cho chữ đi theo vật.
   Chưa có kiểu hợp → tự viết `chu-fx/<kiểu>.py` (chu-fx/HUONG-DAN.md). XEM `_work/chu-vfx/<tên>.jpg` (`--nen <giây>`) trước khi dùng.
   Đỉnh hiệu ứng chữ trùng đúng từ nhấn giọng (dao_dien.py); không đặt 2 chữ VFX liền nhau < 4 giây.
Ghi vào bao-cao.md: khoảnh khắc nào, hiệu ứng gì, kiểu nào tự viết.

## 4g. LỚP ÁNH SÁNG + VÒNG XEM LẠI — để đồ hoạ thường cũng "xịn"
LỚP ÁNH SÁNG (`light` trên khối, LopSang.tsx) — không cần cảnh riêng, thêm 1 dòng vào khối là có:
- Chữ (`text`): `"light": "sweep"` vệt sáng chéo lướt qua đúng nét chữ lúc vừa hiện (+ loé quanh nét) · `"glow"` quầng màu nhấn thở nhẹ ·
  `"sparkle"` 3–5 ngôi sao lấp lánh quanh chữ · `"burst"` chùm hạt bung ra lúc chữ bật · `"auto"` = sweep + sparkle + glow · `"max"` = tất cả ·
  ghép `"sweep+burst"`. `"lightColor"` = màu quầng / sao (mặc định hlColor của phong cách). Khối chữ dài > 4 giây: vệt sáng chạy lại lần 2.
- MỌI khối khác (chip, cta, thẻ, bảng giá, theNha, logo, sticker…): `"light": "sweep" | "glow" | "sweep+glow"` — vệt sáng cắt đúng hình khối.
- Dùng: hook (`max` hoặc `auto`), con số / giá (`auto`, lightColor vàng), CTA (`sweep+glow`), tên thương hiệu / dự án (`sweep`). Chữ thường
  ở giữa video: KHÔNG bật (sáng hết = không gì nổi). Phong cách sang / tối giản: chỉ `sweep` hoặc `glow`, màu ánh kim nhạt.
- Cả phong cách: `style.text.light` (ít dùng — chỉ khi phong cách là neon / lễ hội).
VÒNG XEM LẠI (bắt buộc ở chế độ sáng tạo, như cách làm VFX):
1. Dựng xong plan → `render.py --check` tại hook (1–3 s), con số chính, cao trào, CTA (giây đỉnh hiệu ứng, không phải giây đầu khối).
2. XEM từng ảnh và tự chấm: có chỗ nào "phẳng / nhạt / như template" không? chữ có hoà vào cảnh (màu, bóng, vị trí theo bố cục hình)
   không? khoảnh khắc chữ ký có đủ mạnh không? có gì lặp video trước không?
3. Sửa ít nhất 1 lượt (đổi bố cục, thêm lớp sáng / behind / chữ VFX, đổi kiểu hiện, bỏ bớt thứ thừa) rồi check lại. Ghi điều đã sửa vào
   bao-cao.md. Sai thì sửa — không dừng ở bản đầu tiên "đúng luật".

## 5. Luật cứng vẫn giữ nguyên (không được “sáng tạo” phá)
Chữ nổi rõ trên nền (tuong_phan.py) · không đè mặt người nói (tranh_mat.py) · không đè phụ đề / logo / vùng TikTok che (y > 1550) ·
chính tả & số liệu đúng brief · che biển số / QR · hook 3s đầu + kêu gọi cuối · âm thanh không dồn dập · soat.py và kiem_tra_xong.py sạch.
soat.py vẫn soát “lệch phong cách” — so với CHÍNH phong cách tự đặt (font ngoài `style.fonts` là lỗi) để video nhất quán.

## 6. Báo cáo & lưu lại
- bao-cao.md: ghi đề bài thiết kế, mục nào mượn bộ nào, mục nào tự đặt, cảnh nào tự vẽ.
- Báo người dùng 1 dòng: “Phong cách tự sáng tạo: <tên> — <đề bài thiết kế>”. Nếu họ thích, lưu thành bộ dùng lại:
  `python scripts/phongcach.py luu-ketqua "<folder>" "<tên>"` (máy tính có giao diện: nút ⭐ Lưu phong cách).
