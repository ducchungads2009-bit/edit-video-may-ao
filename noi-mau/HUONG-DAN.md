# Chuyển cảnh bằng chính hình — AI TỰ SÁNG TẠO

Chuyển giữa 2 ảnh/video trám (broll) liền nhau mà không dùng màn che: chính 2 cảnh chuyển động, bị che bằng mặt nạ, bị chia dải
hoặc chớp sáng để nối vào nhau. Mỗi kiểu là **1 file mô tả JSON**. Bộ dựng Chrome (Media.tsx) và bộ vẽ nhanh (ve_nhanh.py) đọc
cùng một file nên kết quả giống nhau. Cú pháp đầy đủ xem bằng `./chay.sh noi.py` (in phần FILE MÔ TẢ).

## Quy tắc
1. **Mỗi video phải có 1–3 kiểu TỰ VIẾT** trong `<dự án>/noi/<tên>.json`, nghĩ từ nội dung và phong cách của video đó.
   Có thể lấy mẫu trong thư viện này làm gốc rồi đổi. Các kiểu mẫu ở đây chỉ để dùng thêm, đừng chỉ dùng mẫu.
2. Ghi vào plan ở broll ĐẾN: `"noi": "<tên>"`, có thể kèm `"noiDur": 0.6`. Broll trước phải kết thúc đúng lúc broll này bắt
   đầu và cùng z. Thứ tự tìm file: `noi/` của dự án, rồi `noi-mau/`.
3. Mỗi video dùng 3–5 điểm nối và không lặp lại cùng một kiểu liên tiếp. Chỗ nào nhịp cần dứt khoát thì cắt thẳng.
4. **Kiểm tra từng kiểu mới** ở đầu, giữa và cuối cửa sổ: `./chay.sh render.py "<dự án>" --check t-0.2,t,t+0.2` (t là điểm
   nối), rồi xem `_work/check.jpg`. Lỗi hay gặp:
   - Lộ nền đen do cảnh bị thu nhỏ dưới 1 hoặc trượt hở. Cách sửa: giữ sc ≥ 1 khi cảnh đang phủ khung, và cho 2 lớp trượt dính liền
     nhau (tx cảnh cũ = tx cảnh mới − 1).
   - Nhoè quá tay (bx/by trên 100).
   - Chớp che mất chữ quan trọng quá lâu.
5. Kèm tiếng hợp với chuyển động ở broll đến (whoosh, swoosh, sóng, chime...). Đừng chồng thêm sfx của khối hiện cùng lúc.

## Nghĩ kiểu chuyển từ nội dung (gợi ý, không phải luật)
| Nội dung / phong cách | Ý tưởng chuyển cảnh |
|---|---|
| Biển, hồ bơi, nước | Sóng dâng: dải ngang từ dưới lên, mờ nước (`by`) rồi trong lại. Lia ngang dài. Đường chân trời mở ra |
| Kiến trúc, căn hộ, nội thất | Cửa sổ hoặc khung cửa mở (`mat` chu-nhat). Rèm dọc. Trượt theo đường thẳng của toà nhà |
| Sang trọng, cao cấp | Chậm (0,7–0,9 s, `io5`). Lỗ tròn hoặc thoi nở từ vật chính. Chớp vàng ấm. Ít nhoè |
| Năng lượng, trẻ, sale | Nhanh (0,35–0,5 s). Dải lệch nhịp, xoay, lao xuyên, `back` bật nảy |
| Giá / con số / khoảnh khắc "wow" | Chớp sáng màu thương hiệu (`chop`), phóng vào đỉnh chớp rồi cắt |
| Vị trí, di chuyển, khoảng cách | Lia theo hướng di chuyển (ra sân bay = trượt ngang). Lao xuyên vào cảnh đích |
| Liệt kê tiện ích nối tiếp | Đẩy lên, rèm, dải — mỗi mục đổi hướng hoặc đổi số dải cho đỡ đều |
| Người / mặt | Tâm (`tamVao`, `mat` x,y) đặt vào mặt hoặc vật chính để cảnh mở ra từ đó |

Màu chớp lấy từ theme hoặc accent của video. Hướng chuyển động nên theo hướng chuyển động có sẵn trong clip (máy lia trái thì
cảnh trượt trái).

## Học từ video mẫu
Khi người dùng gửi video mẫu (học phong cách, hoặc "làm chuyển cảnh giống video này"), học từng chuyển cảnh đặc trưng thành file
mô tả rồi so với bản gốc từng khung.
1. Tìm chỗ chuyển. Sau khi học phong cách, mục "HỌC CHUYỂN CẢNH" trong `_mau/_phan-tich/chuyen-dong.md` có sẵn lệnh cho từng chỗ.
   Có thể xem thêm `chuyen-canh_XX.jpg`, hoặc lấy giây người dùng chỉ.
2. Tách: `./chay.sh hoc_noi.py tach "_mau/<video>" <giây> "_hoc/noi-<k>" --dai 0.4`
   - Ra `dai.jpg`: dải khung qua chuyển cảnh, có ghi p từ 0 đến 1. Mở ra xem để biết từng mốc p trông thế nào.
   - Ra `A.png` / `B.png`: khung trước và sau khi chuyển.
   - Ra `noi-hoc.json`: cửa sổ chuyển đo được.
3. Viết file mô tả vào `<dự án>/_mau/noi/<tên>.json`. Đặt tên theo kiểu chuyển (ví dụ `xe-doc-nhoe`), không theo tên kênh. Trong
   `mo_ta` ghi rõ nó là gì và hợp dùng lúc nào.
4. So: `./chay.sh hoc_noi.py thu <tên> "_hoc/noi-<k>" --du-an "<dự án>"`
   - Bản làm lại được dựng bằng Python từ A, B theo file mô tả, nên vài giây là xong.
   - Ra `p-N.jpg` (gốc ở hàng trên, bản làm lại ở hàng dưới, cùng các mốc p) và `so-N/so-sanh.md` (lệch ms, % điểm ảnh khác).
   - Sửa chỗ lệch nhất rồi chạy lại. Thường 2–4 vòng.
   - Đạt khi nhìn `p-N.jpg` thấy cùng dạng chuyển (mặt nạ, dải, hướng, chớp, nhịp) và hình khác khoảng 3–5% trở xuống.
   - A, B là ảnh tĩnh nên phần clip tự chuyển động vẫn khác, đừng sửa theo phần đó.
   - Đừng chạy theo mục "easing / quãng đường" trong so-sanh.md khi 2 dải p đã giống nhau. Mục đó đo theo vật chuyển động, không
     hợp với chuyển cảnh cả khung.
5. Phân biệt cho đúng. Nếu trong mẫu chỉ khung, thẻ hay chữ chuyển, còn nền đứng yên, thì đó là hiệu ứng của khối (học bằng
   huong-dan/hoc-chuyen-dong.md), không phải chuyển cảnh broll.
6. Lưu bộ phong cách (`phongcach.py luu` / `luu-ketqua`) sẽ tự chép `_mau/noi/*.json` và `noi/*.json` vào bộ thành
   `noi-<tên>.json`. Gói `.phongcach` gửi cho người khác cũng mang theo các file này.
   - Dự án dùng bộ đó thì `noi.py ds "<dự án>"` liệt kê được.
   - Dùng trong plan như mẫu: `"noi": "<tên>"`.
   - Video theo bộ đó dùng chuyển cảnh của bộ là chính. Vẫn có thể tự viết thêm cho hợp nội dung.
- Dựng thử 1 kiểu từ 2 ảnh bất kỳ (không cần video mẫu): `./chay.sh hoc_noi.py ve <tên> a.png b.png thu.mp4`.

## Thư viện mẫu
`./chay.sh noi.py ds` để xem danh sách:
- zoom-xuyen, lia, xoay, day-len
- cua-so, mo-tron, rem-sap, dai-truot, chop-sang, thoi-xoay

Ví dụ tự viết cho Vịnh Ngọc (biển, sang): `cho-edit/_thu-vinh-ngoc/noi/`
- chan-troi: cảnh mới mở ra từ đường chân trời.
- song-vo: dải ngang dâng lên như sóng.
- chop-vang: chớp vàng ở khoảnh khắc giá.

## Ví dụ file tự viết
```json
{"mo_ta": "Sóng vỗ: cảnh mới dâng lên từng dải ngang từ dưới lên", "dur": 0.75,
 "ra":  [[0, {}], [1, {"ty": -0.06, "sc": 1.05}, "io"]],
 "vao": [[0, {"ty": 0.3, "op": 0, "by": 28}], [0.55, {"ty": 0.03, "op": 1, "by": 6}, "out"], [1, {}, "out"]],
 "manh": {"so": 6, "huong": "ngang", "tre": 0.55, "dao": true}}
```
Mỗi mốc có dạng `[p, {thông số}, "đường cong của đoạn tới mốc này"]`, với p từ 0 đến 1 trong cửa sổ chuyển.
- Muốn **nhảy cắt ở giữa** (lao xuyên, chớp): đặt mốc `[0.5, …]` rồi `[0.5001, {…}, "step"]`.
- Muốn **2 cảnh dính liền** khi trượt: cảnh mới phải luôn có tx = tx cảnh cũ + 1.
- `"toi": false`: tắt lớp tối mép trong lúc chuyển (dùng khi trượt dọc, kẻo hiện dải tối ở đường giáp).
- `"tren": "ra"`: cảnh cũ nằm trên, dùng khi cảnh cũ bị xé hoặc thu nhỏ đi để lộ cảnh mới bên dưới (mặt nạ, dải và chớp áp cho lớp trên).
