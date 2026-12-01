# Phong cách “AI TỰ SÁNG TẠO” — AI tự nghĩ phong cách riêng theo ý tưởng của người dùng
(Bản máy ảo: mọi lệnh `python scripts/X.py …` dưới đây = `./chay.sh X.py …`. Thông số khối: TAI-LIEU.md. Chữ "Claude" = bạn.)
Đọc khi `phongcach.py tron` báo “AI TỰ SÁNG TẠO” (dự án chọn ô ✨ AI tự sáng tạo, Đơn edit ghi “Phong cách: AI tự sáng tạo”,
hoặc người dùng nói “tự sáng tạo / tự do / đừng theo mẫu”). Bật cho dự án: `python scripts/phongcach.py chon "<folder>" "_sangtao"`.

Mục tiêu: KHÔNG chọn sẵn 1 bộ rồi đổ nội dung vào. Đọc ý tưởng của người dùng → tự đặt ra một ngôn ngữ hình ảnh riêng cho video
này (màu, chữ, chuyển động, nhịp, đồ hoạ), được LẤY Ý từ nhiều bộ có sẵn nếu hợp, và được tự viết cảnh đồ hoạ riêng cho chỗ quan trọng.
Mỗi video một vẻ — nhưng TRONG một video phải nhất quán (cùng 1 bảng màu, ≤ 2–3 font, cùng một kiểu chữ hiện).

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
- Font: CHỈ chọn trong `python scripts/phongcach.py fonts` (có đủ dấu tiếng Việt). 1 font tiêu đề có cá tính + 1 font thân dễ đọc.
  Font viết tay / thư pháp chỉ cho chữ ngắn, không cho số. Ghi mọi font dùng thêm vào `style.fonts`.
- Màu: 1 màu chủ đạo + 1 màu phụ + 1 màu nhấn, lấy từ chủ đề (màu sản phẩm, màu nơi chốn trong clip). `plan.theme` cho thẻ đồ hoạ,
  `style.accent`, `style.text.hlColor`. Chỉnh màu video (`plan.color`) cho hợp không khí.
- Chuyển động: chọn 1 “tính cách” rồi giữ suốt video (mềm — blur/rise/fade · nảy — pop/bounce/stagger · sắc — maskUp/wipe/cut ·
  máy — typeCursor/scramble). Nhịp cắt theo năng lượng lời nói / nhạc.

## 3. Ghi file
`<folder>/sang-tao/phong-cach.json`:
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
- 1–3 KHOẢNH KHẮC QUAN TRỌNG (hook, con số chính, kết) được TỰ VIẾT cảnh riêng bằng khối `canhAI` (TAI-LIEU.md, mục CẢNH AI; canh-ai/HUONG-DAN.md):
  lấy cảm hứng từ thư viện 104 mẫu (`canh_ai.py ds --tim "<từ>"`) hoặc nghĩ mới theo đề bài thiết kế; chữ trong cảnh dùng font của
  phong cách. Xem thử bằng `canh_ai.py thu` trước khi đưa vào plan. Cảnh ≤ 6s, không thay ảnh thật của dự án.
- Không cần mọi thứ đều lạ: một ý tưởng rõ + làm kỹ tốt hơn nhồi nhiều kiểu.

## 4b. Có mạng / không có mạng
Xem `.mang.json` (cai-may-ao.sh ghi). Phong cách tự sáng tạo KHÔNG cần mạng: font, chữ, thẻ, cảnh AI, chữ 3D, lớp phủ, nhạc trong kho đều có sẵn.
Mạng "co" → được thêm ảnh địa danh / ảnh dự án / bản đồ nếu hợp ý tưởng. Mạng "khong" → dựng hoàn toàn bằng clip + đồ hoạ tự vẽ (cảnh AI
vẽ minh hoạ thay ảnh stock, nhãn chữ thay bản đồ); không dừng hỏi, ghi vào báo cáo những gì đã thay.

## 5. Luật cứng vẫn giữ nguyên (không được “sáng tạo” phá)
Chữ nổi rõ trên nền (tuong_phan.py) · không đè mặt người nói (tranh_mat.py) · không đè phụ đề / logo / vùng TikTok che (y > 1550) ·
chính tả & số liệu đúng brief · che biển số / QR · hook 3s đầu + kêu gọi cuối · âm thanh không dồn dập · soat.py và kiem_tra_xong.py sạch.
soat.py vẫn soát “lệch phong cách” — so với CHÍNH phong cách tự đặt (font ngoài `style.fonts` là lỗi) để video nhất quán.

## 6. Báo cáo & lưu lại
- bao-cao.md: ghi đề bài thiết kế, mục nào mượn bộ nào, mục nào tự đặt, cảnh nào tự vẽ.
- Báo người dùng 1 dòng: “Phong cách tự sáng tạo: <tên> — <đề bài thiết kế>”. Nếu họ thích, lưu thành bộ dùng lại:
  `python scripts/phongcach.py luu-ketqua "<folder>" "<tên>"` (máy tính có giao diện: nút ⭐ Lưu phong cách).
