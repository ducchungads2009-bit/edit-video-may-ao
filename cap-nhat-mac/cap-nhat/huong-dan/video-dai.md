# VIDEO DÀI NGANG 16:9 (YouTube 20–60 phút) — MC quay + giọng đọc + kịch bản
(Chép luồng của TrueCrime Studio sang Nhamoi. Kết quả vẫn là plan.json khung 16:9 → sửa bằng ✂ Chỉnh sửa, xuất bằng render.py.)

🎚 MỨC CHỦ ĐỘNG (`python scripts/muc.py xem "<dự án>"`, huong-dan/muc-chu-dong.md mục 3): hiểu nội dung + intro, mở chương, cao trào, kết làm ĐỦ mức đã chọn; phần thân thấp hơn 1 mức. Mức 4–5: `_work/dai/ban-do.md` + `_work/dai/y-do.md` trước bảng dựng.

## Khi nào dùng
Dự án có KỊCH BẢN (kich-ban.txt / .docx / .md) + video MC (1 hay nhiều file, quay liền hay rời) + giọng đọc (1 hay nhiều file .mp3/.wav/.m4a…),
tổng dài (thường > 5 phút), hoặc người dùng nói "video dài", "video ngang", "YouTube", "MC + voice". Giọng đọc được phép đọc TRÙNG phần MC
đã nói trên hình (tool ưu tiên MC). Người dùng thường KHÔNG nói vấp → KHÔNG chạy cat_lang / bo_lap / trim, KHÔNG prepare.py.
KHÔNG lọc màu. Không dò biển số (`cheMo: false`), không đổi cỡ cảnh, không tranh_mat / tuong_phan / sfx tu-gan / ae.py / kiem_tra_xong.py
(các bước đó dành cho video TikTok dọc).

## Đầu vào (thẻ 🎬 "Video dài ngang" trong trang dự án — 3 ô thả file, hoặc bỏ thẳng vào thư mục dự án)
- 📝 Kịch bản → lưu `kich-ban.txt|.docx|.md`. 🎙 Giọng đọc (1 hay nhiều file) + `.srt` CÙNG TÊN (`voice.mp3` + `voice.srt`) → tool lấy mốc
  từ .srt, KHÔNG nhận giọng (nhanh, đúng chữ); không có .srt thì tự nhận giọng. 🎥 Video MC (cũng nhận .srt cùng tên).
- Nút "📋 Copy lệnh cho Claude" → lệnh `VIDEO DÀI NGANG — dự án "<tên>" …` → làm trọn quy trình dưới.

## Tư liệu riêng của người dùng (15/12 tối) — ƯU TIÊN SỐ 1, dùng TRƯỚC mọi nguồn khác
Người dùng tự tải ảnh / video cho TỪNG video rồi thả vào thẻ "🖼 Tư liệu minh họa của bạn" của dự án đó (`<dự án>/assets/cua-ban/`, ghi chú
từng file trong `_ghi-chu.json`). Mỗi dự án một thư mục riêng. Muốn dùng thẳng 1 thư mục ngoài (không chép vào tool):
`python scripts/video_dai.py tulieu "<dự án>" "<thư mục>"` (lưu `_work/dai/tu-lieu-goc.json`; `… tulieu "<dự án>" bo` = bỏ). Đọc cả thư mục con.
- `de` tự chạy `tulieu` khi có tư liệu → mục T trong DE-BAI.md + bảng xem `_work/dai/tu-lieu/xem-NN.jpg` (#số, ảnh / video, ngang / dọc,
  TRÁM, ghi chú). XEM HẾT, mở riêng file chưa rõ, ghi "mo_ta" vào `_work/dai/tu-lieu.json`.
- Dòng bảng dựng: `t|dur|tulieu|{"file":"<tên | #số>"}` (+ `lia` cho ảnh; `tu`, `toc` cho video; `chu` như dòng anh). Đặt ĐÚNG câu nhắc tới
  thứ trong tư liệu: t = mốc câu − 0,3, dur tới hết câu. ✍ Ghi chú người dùng = yêu cầu. Mỗi file 1 lần (trừ khi truyện nhắc lại).
- Xử lý (`nhap`, cache `assets/dai/tl/`): giữ màu thật, KHÔNG che mặt, không tranh hoá; video tự tắt tiếng, cắt đúng đoạn; ảnh / video lệch
  16:9 (dọc, vuông) đặt giữa khung, hai bên là chính nó làm mờ + tối. Không chồng canhai lên tư liệu.
- ẢNH TRÁM = thư mục con `tram/`, tên file bắt đầu "tram", hoặc ghi chú có chữ "trám" → không cần dòng: `nhap` tự lấp khe trống trong đoạn
  giọng đọc (mỗi ảnh ≤ 6s, xoay vòng) TRƯỚC khi phải đặt thẻ chữ; có thể chủ động đặt dòng tulieu ở đoạn nói chung chung.
- Soát: ô có nhãn `TL #số tên` / `[trám]`. Đổi 1 chỗ bất kỳ sang tư liệu: thay.txt `g012|tl:<tên | #số>`; dòng tư liệu chỉ nhận `tl:` / `bo`.
  `kiem` báo "Tư liệu riêng CHƯA dùng" → đặt thêm hoặc ghi lý do bỏ vào bao-cao.md. Tỉ lệ bộ minh hoạ tính tư liệu vào phần ảnh.

## Nhạc nền & tiếng chuyển chương (16/12 — người dùng chốt: nhạc VỪA PHẢI, sound effect CHỈ ở chỗ chuyển chương)
- Bảng dựng có dòng `t|0|chuong|{"ten":…,"cam_xuc":…}` ở đầu MỖI chương (chương 1 ở 0). `nhap` tự làm 1 file nhạc nền dài đúng video
  (`assets/dai/nhac/nen-*.m4a`): mỗi đoạn cảm xúc 1 bài, chương liền nhau cùng cảm xúc = chạy liền 1 bài, đổi cảm xúc = mờ chồng 3s; bài ngắn
  tự nối vòng (mờ chồng 2s); mọi bài chuẩn −16 LUFS, cắt bớt dải 3 kHz (chỗ giọng nói), vuốt đầu 3s / cuối 4s. plan "music" volume = PHONG_CACH
  `nhac_vol` (giới hạn 0,03–0,06, mặc định 0,04 — người dùng chốt 16/12: nhạc NHỎ như dự án "ke khieng quan tai") + nhạc nhường lời (khoảng lặng chỉ to lên ×1,4).
- Tiếng chuyển chương: "whoosh-nhe" 35% ngay trước mốc mỗi chương (trừ chương mở đầu). KHÔNG rải sfx chỗ khác. `"sfx": false` / tên khác.
  `"nhac": "tat"` = chương im nhạc; `"nhac": "<tên bài>"` = chọn bài cụ thể; PHONG_CACH `"nhac": "khong"` = cả video không nhạc.
- Nguồn: KHO NHẠC (`<tool>/kho-nhac/`, settings `khoNhac`; tạo / xem: `video_dai.py khonhac "<dự án>"`) — bài người dùng tải từ YouTube Studio →
  Audio Library, 10 thư mục cảm xúc: nhe_nhang · buon · cang_thang · bi_an · u_toi · hoi_tuong · am_ap · hy_vong · trang_trong · tuoi_sang.
  Bài CC BY kèm `<tên bài>.txt` (dòng ghi công copy từ Studio). Bài dùng trong 30 ngày xếp sau (`_cache/nhac-da-dung.json`), 1 video không lặp bài
  nếu còn bài khác. Thiếu cảm xúc nào → tìm Openverse (CC0 trước, rồi CC BY; nhớ ở `_work/dai/nhac-ov.json`) — kém an toàn Content ID hơn.
- Ghi nguồn: `assets/dai/nhac/_nguon.json`; `mo_ta.py` tự thêm mục "Nhạc nền:" đầu khối NGUỒN (bài CC BY = đúng dòng ghi công; bài thư viện
  YouTube thường = ghi tên + "Thư viện âm thanh YouTube"). Nhạc người dùng tự đặt trong ✂ Chỉnh sửa (không có cờ "dai") được giữ nguyên.

## Lớp không khí & tiếng đời thường (16/12 chiều — ÍT MÀ ĐÚNG CHỖ)
- `chuong` thêm `"khong_khi": "mua|mua-mai-nha|gio|dem-con-trung"` (file `public/sfx/khong-khi/*.m4a`, YouTube Audio Library) → `nhac_nen`
  trộn vào chính file nhạc nền: lặp đủ chương, chuẩn −16 LUFS × `khong_khi_vol` (mặc định 0,5 so với nhạc), vuốt 3s. Chỉ khi truyện thật sự
  ở trong không khí đó (đêm mưa, đêm quê, gió lạnh).
- Dòng `t|0|am|{"ten":…,"vol":0.4}` → khối sfx `amNN` đúng câu nhắc. Tên: go-cua · dong-cua · dong-ho · chuong-dien-thoai · cho-sua ·
  tho-dai · khoc-nu · coi-cuu-thuong · sam · xe-may (Freesound CC0 qua `sfx_that.py`, 2–3 biến thể) · buoc-chan-trong-nha ·
  buoc-chan-ngoai-duong · khoc-nam (YouTube). 4–8 khoảnh khắc / video; `nhap` cảnh báo khi > 10. Khóc / thở dài vol ≤ 0,3.

## Nguồn hình (15/12: KHÔNG có kho cảnh riêng; bộ đồ hoạ TrueCrime ĐÃ TẮT — dòng `dohoa` bị bỏ khi nhập)
1. ĐỒ HOẠ AI VIẾT RIÊNG CHO TRUYỆN — dòng `canhai` (HTML/GSAP, nền trong suốt) CHỒNG lên 1 dòng `canh` cùng mốc. Mỗi chi tiết cụ thể
   (tin nhắn, cuộc gọi, ngày giờ, nơi chốn, ai ở đâu, giấy tờ, số liệu) = 1 cảnh, viết theo màu / font / cảm xúc của video đó.
   Mẫu khung ngang ĐÃ DUYỆT: `canh-ai/mau-ngang/` (tin-nhan-dem, ngay-thang, so-do-nha) — làm khung để viết lại, không chép nguyên.
2. CẢNH QUAY (Pixabay) = NỀN KHÔNG KHÍ: `nhap` tự cắt đúng đoạn, làm chậm, CHỈNH MÀU theo phong cách (ấm/lạnh theo màu nhấn), hạt phim,
   tối viền → `assets/dai/nen/`; cảnh dưới 1 cảnh AI tự LÀM MỜ HẲN (chi tiết lạc không đọc ra). Chỉ cần đúng KHÔNG KHÍ (ánh sáng, nơi,
   thời tiết). Ghi đè: dòng `"nen": "goc|ro|mo|rat_mo"`, cả video PHONG_CACH `"nen": {muc, bao_hoa, sang, am, hat, vien}`.
3. Ảnh tư liệu thật (`anh` + `"nguon":"ov"`) cho địa danh / thời kỳ / sự kiện có thật; `"ve"` (son_dau, mau_nuoc, chi, muc, bao_in) = lọc
   thành tranh, vẫn lia máy như ảnh thường.
4. Kho cảnh riêng (`kho-canh/`, dòng `canh` có `cam_xuc`) — hiện TRỐNG, chỉ có tác dụng khi người dùng bỏ clip vào.
**ẢNH TRƯỚC, VIDEO KHI KHỚP (người dùng chốt 15/12 — MẶC ĐỊNH mọi video dài):** sau đồ hoạ `canhai`, minh hoạ chính là ẢNH (`anh`,
`"nguon":"ov"` trước — ảnh thật, ≥ 1600px; Pixabay ảnh chỉ 1280px nên mềm) cho mọi nơi chốn / đồ vật / sự việc cụ thể; video Pixabay
(`canh`) CHỈ dùng cho cảnh cần chuyển động và dễ tìm đúng (mưa, quạt quay, xe chạy đêm, tay gõ điện thoại, khói, đèn xe). Lý do: video
Pixabay ít cảnh Việt Nam, hay lạc (truyện "cai tên" phải thay ~70 cảnh). Tỉ lệ đoạn giọng đọc gợi ý: ảnh 45–55% · video 20–30% · đồ hoạ
15–25% · thẻ chữ ~5%. Ảnh phải SINH ĐỘNG: 4–6s / ảnh (không > 6s), `lia` đổi liên tục vao / ra / trai / phai (2 ảnh liền nhau không cùng
chiều), chữ mốc / trích hiện đúng lúc nói. Ảnh Openverse tự ghi nguồn nhỏ ở góc; ghi danh sách nguồn vào bao-cao.md để dán mô tả YouTube.
Openverse ẩn danh: tối đa 20 kết quả / lần (xin hơn → lỗi 401 — đã chặn trong stock.py), không cần token.
CHỌN CẢNH BẰNG MẮT: `python scripts/video_dai.py ungvien "<folder>" g012,g015` (qua máy thật: `nho_may.py dai … ungvien g012,g015`)
→ `_work/dai/soat/ungvien-NN.jpg` (≤ 8 ứng viên / dòng, đánh số, khung vàng = đang dùng) → `thay.txt` dòng `g012|3`.
Duyệt nhanh 1 đoạn: `video_dai.py xem "<folder>" 650-702` → dự án tạm `_xem-<tên>` → `nho_may.py render` (~50s cho 1 phút).

## Bộ minh hoạ theo nội dung (PHONG_CACH "bo")
tam_ly (ảnh 40–55 · cảnh 20–35 · đồ hoạ 5–20 · thẻ chữ 5–15%) · vu_an (ảnh 35–55 · đồ hoạ 15–35 · cảnh 15–30%) · lich_su (ảnh 40–70 · đồ hoạ 10–30%)
· kien_thuc (đồ hoạ 30–60 · cảnh 20–45%) · du_lich (ảnh 30–60 · cảnh 30–60%) · tu_do. `nhap` / `kiem` in tỉ lệ thật trong đoạn giọng đọc và
báo lệch → thêm / bớt dòng loại đó. Bảng gợi ý đồ hoạ hợp từng bộ: mục B2 trong DE-BAI.md.

## Quy trình (báo tiến độ `tiendo.py buoc` như thường)
1. (buoc 1) `python scripts/nho_may.py dai "<folder>" ghep` — nhận giọng mọi file (cache `_work/dai/chep/`), khớp TỪNG CÂU kịch bản:
   câu MC nói trên hình (≥ 50% chữ) → lấy hình + tiếng MC; còn lại → giọng đọc trên nền đen. Ghép `_work/ghep.mp4` 1920×1080 30fps,
   âm lượng mỗi nguồn đưa về −16 LUFS, tiếng–hình khớp từng khung. Ghi `_work/words.json` (chữ ĐÚNG CHÍNH TẢ KỊCH BẢN theo mốc giờ),
   `_work/dai/doan.json` (đoạn MC / voice trên mạch chính), `_work/dai/cau.json`, `_work/sheet.jpg` (16 khung phần MC), `khung.json` 16:9.
   Đọc các dòng ⚠: câu không thấy trong file nào (đọc khác kịch bản), câu ghi MC mà MC không nói… — báo người dùng nếu mất ý.
2. `python scripts/video_dai.py de "<folder>"` → ĐỌC HẾT `_work/dai/DE-BAI.md` + XEM `_work/sheet.jpg`. Có `brief.txt` → ưu tiên.
3. (buoc 2) PHÂN TÍCH (mục A trong đề — bắt buộc): thể loại, bối cảnh (quốc gia, vùng, THỜI KỲ, mùa, nơi chốn, nhân vật), mạch cảm xúc theo
   chương, rồi CHỌN PHONG CÁCH có lý do (màu, font tiêu đề / chữ / trích, chuyển cảnh, tốc độ cảnh, nhạc, phụ đề, loại minh hoạ chủ đạo).
   Mỗi video một phong cách hợp nội dung — không dùng một kiểu cho mọi video. Người dùng nói "lên dàn ý / phân tích trước" → dừng ở đây, gửi
   bản phân tích + phong cách để duyệt.
4. (buoc 4) Viết bảng dựng `_work/dai/bang.txt` theo mục C của đề (PHAN_TICH … HET_PHAN_TICH, PHONG_CACH|{…}, mỗi dòng `t|dur|loại|{json}`).
   Video 40 phút ≈ 250–350 dòng: viết theo từng chương, mốc lấy đúng giây trong mục D. Phủ kín MỌI khoảng 🎙 GIỌNG ĐỌC; phần 🎥 MC để nguyên.
5. (buoc 3) `python scripts/nho_may.py dai "<folder>" nhap _work/dai/bang.txt` — tìm Pixabay (video ngang, lọc lộ mặt / lạc bối cảnh / quá vui
   cho truyện buồn, không lặp clip) → Openverse (ảnh có ghi nguồn tự chèn) song song 6 luồng, tải song song, tự kéo cảnh lấp khe nhỏ,
   cắt phần lấn sang MC, ghi plan.json (giữ khối người dùng đã khoá 🔒 và khối không phải của luồng này), làm bảng soát, tự kiểm tra.
   Nhập lại bảng đã sửa: dòng cùng mã + cùng từ khoá giữ nguyên cảnh cũ (khỏi tải lại).
6. (buoc 5) SOÁT HÌNH BẰNG MẮT (bắt buộc): xem HẾT `_work/dai/soat/trang-NN.jpg` (mỗi ô: mã g###, mốc, cảnh mong muốn, từ khoá + thẻ Pixabay).
   Cảnh lệch bối cảnh (tuyết, nhà Âu, xe hiện đại trong truyện xưa), lộ mặt rõ, sai cảm xúc, chữ / logo trên hình → ghi `_work/dai/thay.txt`:
   `g048|thu` (ứng viên kế) · `g048|{"tu_khoa":"…","tk2":["…"]}` (tìm lại) · `g048|bo` (bỏ — nhớ viết cảnh khác phủ chỗ đó) →
   `python scripts/nho_may.py dai "<folder>" thay _work/dai/thay.txt` → xem `vua-thay-N-*.jpg`, tối đa 3 vòng. Pixabay không có cảnh hợp
   → đổi dòng đó sang `dohoa` / `anh` tranh hoá trong bảng rồi nhập lại (cảnh khác giữ nguyên), đừng cố tìm mãi.
   KINH NGHIỆM 15/12 (truyện "nguoi dan ba" lọt cảnh hải cẩu dưới biển vào đoạn "đèn pin soi phòng"):
   - Từ khoá 1 chữ chung chung ("flashlight", "keys", "bag", "money", "helmet", "door", "map") ra cảnh lạc (thợ lặn, đàn piano, mèo con,
     tiền đô, lính Star Wars…). LUÔN viết 2–3 chữ có NƠI CHỐN / ÁNH SÁNG: "flashlight dark room", "motorbike key hand", "vietnamese money".
     Khi thay cảnh cũng vậy — đừng rút còn 1 chữ.
   - Tool đã tự loại nhãn lạc (TU_LAC + TU_LAC2 trong scripts/video_dai.py: biển / dưới nước, thú vật, tiền ngoại, đồ chơi, địa danh
     nước ngoài…). Gặp nhãn lạc mới → thêm vào TU_LAC2.
   - Soát XEM TỪNG Ô, đọc cả dòng thẻ Pixabay dưới ô (thẻ lạc = cảnh lạc dù hình tối khó nhận). Sau mỗi vòng `thay` PHẢI xem hết ảnh
     `vua-thay-*` — ứng viên thay thường còn tệ hơn. Vòng 3 vẫn tệ → dùng `ungvien` chọn bằng mắt (g###|số), đừng `thu` mãi.
   SOÁT CHỮ BẰNG MẮT (bắt buộc, chốt 16/12 — truyện "ke khieng quan tai" người dùng phải sửa tay: tên người nói "— Toản" đè lên câu
   trích 2 dòng; thẻ tên "Thiếu tá …" nằm góc dưới trái đè lên MC đang bị góc lệch đẩy sang trái, nửa phải bỏ trống):
   - Lập danh sách mốc: MỌI chữ trên phần MC (dòng `mc` có `chu` — ten / tu_khoa / moc) + MỌI câu `trich` có `phu` dài ≥ 40 ký tự
     + vài thẻ chữ dài. Chụp: `python scripts/nho_may.py check "<folder>" t1,t2,…` (mốc = start + 1,5s) → XEM `_work/check.jpg`.
   - Từng khung trả lời: chữ có đè mặt / người MC không? hai dòng chữ có chồng nhau không? chữ có nằm ở nửa tường TRỐNG không?
     Sai → sửa plan.json (dời x / y của khối đó, giữ daiId) hoặc sửa bảng dựng rồi nhập lại; chụp lại tới khi sạch.
   - Trên phần MC: thẻ tên (`ten`) và từ khoá chỉ đặt TRONG dòng `mc` goc lech; không dùng `ten` khi MC ở góc toàn / trung / cận.
   - Tool đã sửa 16/12 (video_dai.chu_els): tên người nói dưới câu trích tính theo số dòng đo bằng font.
   - THẺ TÊN / TỪ KHOÁ TRÊN MC ĐẶT THEO KHUNG HÌNH THẬT (người dùng chốt 16/12: "phân tích màn hình, xem trống chỗ nào thì đặt"):
     `nhap` tự gọi `scripts/cho_trong.py` cho mỗi dòng `mc` có chu ten / tu_khoa — lấy 3 khung trong khoảng chữ hiện (đã áp đúng góc
     máy), dò mặt YuNet → vùng người (đầu + vai + thân + micro), đo độ rối nền (tranh, kệ, đồ vật), chọn chỗ không chạm người, nền phẳng
     nhất, gần vị trí mặc định, trên phụ đề. Log "⚠ … chạm vùng người" / "không phân tích được khung" = phải đặt tay. Thẻ tên gọn ≤ 760px
     (chức vụ dài tự xuống dòng). Muốn giữ đúng vị trí tự ghi thì thêm `"co_dinh": true` vào chu. Thử 1 chỗ: `python scripts/cho_trong.py
     "<folder>" <giây> <rộng> <cao> --zoom 1.3,1,0.41` → `_work/cho-trong.jpg` (đỏ = người, vàng = chỗ chọn).
     Vẫn phải soát bằng mắt (mục trên) — dò mặt có thể trượt khi MC cúi / quay nghiêng.
   Đọc `_work/dai/kiem-tra.txt` (lộ nền đen trong đoạn giọng đọc, cảnh đè MC, file thiếu, cảnh > 20s, ít chữ) và sửa hết.
7. (buoc 6) XUẤT — THEO LỆNH (ô "Tự xuất video khi xong" cạnh nút 📋 Copy lệnh, mặc định BẬT, nhớ theo từng dự án):
   - Lệnh có "XUẤT VIDEO LUÔN" (hoặc người dùng nói "xuất luôn") → `python scripts/nho_may.py render "<folder>"` ("Vẫn đang chạy" thì gọi `cho`);
     render tự tạo thêm bản "<tên dự án> - final.mp4" trong thư mục xuất. Xuất xong kiểm tra thời lượng / có tiếng / vài khung hình.
   - Lệnh có "CHƯA xuất video" (người dùng bỏ tích để tự soát) → KHÔNG xuất. Soát xong → `tiendo.py xong`, báo: "đã sẵn sàng — mở ✂ Chỉnh
     sửa xem (xem trước giống bản xuất), ưng thì bấm Xuất (tự lưu ra thư mục xuất với tên dự án)".
8. Ghi `bao-cao.md` (phong cách đã chọn + lý do, câu không khớp, khe đã lấp tạm, ảnh Openverse cần ghi nguồn — tool tự chèn chữ nhỏ ở góc),
   báo người dùng 2–3 dòng, nhắc sửa tiếp bằng ✂ Chỉnh sửa (mọi khối có `daiId` = mã dòng bảng dựng).
9. MÔ TẢ YOUTUBE (bắt buộc, chốt 15/12 — người dùng không mở được .md, chỉ copy → dán): viết `mo-ta-youtube.txt` (chữ thường, KHÔNG markdown)
   rồi chạy `python scripts/mo_ta.py "<folder>"` (tự thêm khối NGUỒN HÌNH ẢNH dựng từ đúng các ảnh CC đang dùng trong plan.json; chạy lại
   sau mỗi lần thay cảnh — render.py cũng tự chạy khi xuất và chép "<tên dự án> - mô tả YouTube.txt" cạnh video trong thư mục xuất).
   Giao diện hiện thẻ "📋 Mô tả YouTube" có nút "Copy mô tả" / "Copy thẻ" — nút copy cắt theo DÒNG MỐC, nên file PHẢI đúng khung:
   `━━━ TIÊU ĐỀ (chọn 1) ━━━` → `━━━ THẺ / TAGS (dán vào ô Thẻ) ━━━` → `━━━ MÔ TẢ (dán vào ô Mô tả) ━━━` (mô tả + chương + hashtag; khối
   nguồn mo_ta.py tự nối cuối, nằm trong phần mô tả). Nội dung (chuẩn SEO YouTube):
   - `TIÊU ĐỀ (chọn 1):` 3 phương án ≤ 70 ký tự, từ khoá chính ở đầu (vd "Vụ án …", "Truyện …"), gợi tò mò, không giật tít sai sự thật.
   - `MÔ TẢ:` 2 câu đầu (≈ 150 ký tự — phần hiện trước "xem thêm") chứa từ khoá chính + hook; rồi 1 đoạn tóm tắt 3–5 câu KHÔNG tiết lộ
     kết; dòng ghi tác giả kịch bản nếu kịch bản có; dòng lưu ý (truyện bán hư cấu: tên người / địa danh đã thay đổi; nội dung chỉ để
     cảnh báo); lời kêu gọi đăng ký / bình luận ngắn.
   - `CHƯƠNG:` mốc theo các chương trong PHAN_TICH, tính trên video xuất (= mạch chính `_work/ghep.mp4`), dòng đầu PHẢI là `00:00`,
     ≥ 3 chương, mỗi chương ≥ 10 giây, dạng `MM:SS Tên chương` (YouTube tự tạo chương).
   - 3 hashtag (dòng riêng, YouTube hiện trên tiêu đề) + `THẺ (TAGS):` 10–20 cụm, tổng ≤ 500 ký tự, phân cách dấu phẩy.
   - Khối NGUỒN HÌNH ẢNH do mo_ta.py tự ghi — không tự gõ tay. Có nhạc CC BY → thêm dòng ghi nguồn nhạc phía trên khối đó.

## PHẦN MC SINH ĐỘNG — NHIỀU GÓC MÁY + CHỮ + THẺ TÊN TRUYỆN / BÀI HỌC (chốt 15/12 — mặc định mọi video dài)
Không phủ cảnh lên MC, nhưng không để MC đứng một khung suốt mấy phút. Viết bằng dòng `mc` / `canhai` trong bảng dựng (chi tiết mục B, C của DE-BAI):
- GÓC MÁY: `mc` `"goc": toan | trung | can | lech` + `"chuyen": lia | cat` = khối zoom video chính quanh mặt MC (PHONG_CACH `"mc_mat": {x, y}`
  — ước tâm mặt từ khung TOÀN của sheet.jpg, tỉ lệ 0–1). `lech` đẩy MC sang 1 bên, mở nửa tường trống cho chữ. GIỮ GÓC LÂU (chốt 15/12,
  người dùng thấy chóng mặt khi đổi nhanh): mỗi góc 20–40s, hook đầu video chỉ 2–3 lần đổi, `cat` chỉ 1–2 lần cả video, toàn ≥ 40%. Zoom đi đường VẼ NHANH (không làm xuất chậm); không dùng "shots" (bắt cả video đi Chrome).
- CHỮ: `"chu"` kiểu `tu_khoa` (1–3 từ IN HOA + dòng phụ, tự nằm ở nửa tường trống) ~1 lần / 30–60s: con số, câu chốt, tên chương mới.
  Đặt từ khoá BÊN TRONG một dòng `mc` goc lech dài (tool tự mở lệch ≥ 10s nếu thiếu). Chữ có viền tối (tường MC hay rực màu).
- CHUYỂN VÀO TRUYỆN sau câu giới thiệu tên tác phẩm / mời nghe: `canhai` `canh/vao-truyen` `"tren_mc": true, "z": 40` + `"sfx": "reverse"`
  + `"sfx2": [{"ten": "boom", "luc": 0.9}]` ở khoảng lặng 2,5–4,5s trước câu đầu của nội dung chính.
- THẺ TÊN TRUYỆN lúc MC xướng tên truyện: `canhai` `canh/ten-truyen` `"tren_mc": true` (6–10s) + `mc` goc lech cùng mốc.
- TÓM TẮT BÀI HỌC trước lời chào kết: `canhai` `canh/bai-hoc` `"tren_mc": true` (2–4 dòng hiện đúng lúc nói) + `mc` goc lech; lời kêu gọi
  đăng ký: `mc` chu tu_khoa nhỏ, không nhấp nháy.
- Mẫu dùng chung ở `canh-ai/mau-ngang/ten-truyen`, `bai-hoc` — `nhap` tự chép vào dự án, màu / font tự theo PHONG_CACH (video_dai thêm
  `_mau`, `_nhan`, `_font_td`, `_font_chu`, `_font_trich` vào data của MỌI canhai — cảnh tự viết cũng nên đọc các khoá này).
- Đã thử 15/12 trên bản sao "cai tên" (`cho-edit/_thu-mc`): cận, lệch + từ khoá, trung, thẻ tên truyện, bài học — không đè mặt.

## Mở đầu / kết thúc MƯỢT: LUÔN CÓ (chốt 15/12) — `nhap` tự gắn 2 khối canhAI `canh/mo-den` (daiId mo-dau: đen → hình 1s đầu;
mo-cuoi: hình → đen 1,5s cuối) + `segFadeIn` / `segFadeOut` cho tiếng (chỉ trong khoảng không có lời, không nuốt chữ đầu / cuối).
Không cần viết vào bảng dựng; người dùng muốn bỏ thì xoá 2 khối đó trong ✂ Chỉnh sửa.

## Phụ đề: LUÔN BẬT (chốt 15/12) — chữ theo kịch bản, chỉ chọn cỡ / font / màu trong PHONG_CACH "phu_de"; chỉ tắt khi brief ghi
"không phụ đề" / "tắt phụ đề". Phụ đề vẽ sẵn bằng ảnh (24 s / 20 phút video) — không làm xuất chậm.
Cách ngắt trang (sửa 15/12, video_dai.phu_de_trang): theo CÂU → dấu câu → chỗ người đọc ngừng hơi → trước chữ nối (và, nhưng, của…);
KHÔNG cắt ngang từ ghép ("hạnh | phúc", "bông | tai", "khu | công nghiệp"), trang ≤ chu_moi_dong + 3 chữ, câu rất ngắn ghép với câu trước;
tự đưa chữ cuối câu bị khớp giờ trễ về đúng chỗ ("vồ Chỉ vập." → "vồ vập."). Thấy còn chỗ ngắt xấu → thêm cặp chữ vào _DINH_CAP.

## Ghi chú kỹ thuật
- plan.json: `captions` = danh sách trang (chữ kịch bản, giữ hoa/thường) nếu PHONG_CACH.phu_de.bat; `captionTop` 900; `cheMo: false`; `shots: []`;
  `brandMark: false` (logo tự chèn làm cả video đi Chrome — chậm; người dùng muốn logo thì bật lại và chấp nhận xuất lâu); `dai` = phong cách.
- Khối do luồng này tạo có `daiId` (g### = dòng bảng dựng; x### = thẻ chữ tạm lấp khe). Nhập lại bảng → thay toàn bộ khối có daiId (trừ khối khoá).
- Cảnh quay: `broll` z 10, `rate` = toc, `from` lấy đoạn giữa clip, `kb: false`; ảnh: Ken Burns / lia (`panFrom`→`panTo`). Thẻ chữ nền tối:
  `assets/dai/nen-*.jpg` (vẽ theo màu phong cách). Chữ trích trên cảnh có lớp tối `assets/dai/lop-toi.png` (z 25), chữ z 30.
- Cảnh AI (`canhai`) viết khung 1920×1080 — dựng bằng Chrome nên ít thôi (3–5 cảnh). Không dùng khối dọc (chip, priceHook, cta…) cho video ngang.
- Nhạc nền: MẶC ĐỊNH KHÔNG THÊM NHẠC NỀN (chốt 15/12 — người dùng hay quên ghi nguồn nhạc CC BY). PHONG_CACH "nhac": "khong".
  Chỉ thêm khi dự án có nhac.json {"mode": "chon", "src": …} (dùng đúng bài đó) hoặc người dùng / brief nhờ thêm nhạc — khi đó
  `python scripts/nho_may.py nhac "<folder>" tim "<từ khoá EN>"` → `lay <số>` → khối audio bgm (volume 0,08–0,14, loop, fadeOut 3),
  và NHẮC RÕ trong lời báo xong + bao-cao.md dòng ghi nguồn phải dán vào mô tả YouTube nếu bài là CC BY.
- Vẽ nhanh khung ngang cần dịch lại chương trình vẽ 1 lần trên Mac: `python scripts/nho_may.py raea "<folder bất kỳ>" ve-cai`
  (hoặc `python scripts/ve_nhanh.py cai`) → tạo `_cache/fframes/src/target/release/nhamoi-ve.khung`. Chưa dịch → vẫn xuất được bằng Chrome (chậm).
