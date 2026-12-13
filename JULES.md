# Dựng video bằng Google Jules (Gemini) — dùng được trên điện thoại (thử nghiệm)

Jules (jules.google) là agent Gemini chạy trong máy ảo đám mây của Google, có mạng, làm việc trên repo GitHub này rồi trả kết quả
về một nhánh / pull request. Mở bằng trình duyệt điện thoại được, giao việc xong khoá máy cũng được.
App Gemini thường (gemini.google.com / app Gemini) KHÔNG dựng được: không có máy ảo chạy lệnh, không cài được Node / trình duyệt dựng hình.

## Người dùng làm 1 lần
1. Vào jules.google bằng tài khoản Google → kết nối GitHub → chọn repo `edit-video-may-ao`.
2. Cấu hình môi trường của repo (Environment / Setup script) dán đúng 1 dòng: `./cai-may-ao.sh` → bấm chạy thử + lưu ảnh chụp môi trường
   (lần sau mở việc nhanh hơn).
3. Clip / ảnh / giọng: tải lên Google Drive, chia sẻ "Bất kỳ ai có đường liên kết" → lấy link.

## Câu lệnh giao việc (dán vào ô task của Jules)
```
Đọc AGENTS.md rồi JULES.md, dựng video theo ĐƠN EDIT dưới đây đến khi có final.mp4. Không hỏi lại.
Link clip (Google Drive): <link thư mục hoặc từng file>
ĐƠN EDIT
<dán nguyên đơn từ trang https://bdsnhamoi.vn/edit-video-ai/ — hoặc: tên dự án, giá, SĐT, ý tưởng / phong cách>
```

## Agent (Jules) làm
- Bạn đọc `CHATGPT.md` như ChatGPT (chỗ nào ghi ChatGPT = bạn), `CHAT-LUONG.md`, `SANG-TAO.md`; chạy lệnh bằng `./chay.sh <script>.py`.
  Môi trường đã cài bằng `./cai-may-ao.sh`; chưa thấy "SẴN SÀNG" thì chạy lại.
- Tải clip từ link: làm đúng CHATGPT.md mục "Có LINK" (`./chay.sh tai_link.py …`), vào `cho-edit/<du-an>/`.
- Phong cách mặc định: ✨ AI tự sáng tạo (SANG-TAO.md) — `dao_dien.py`, chữ tạp chí `chu-tap-chi`, font kho, tiếng hiệu ứng thật.
  KHÔNG dùng Blender (máy ảo Jules không có card đồ hoạ, quá chậm) — dùng cảnh AI / text3dPro thay.
- Xem ảnh kiểm tra (`_work/check.jpg`) bằng công cụ đọc ảnh trước khi xuất; `./chay.sh soat.py` hết dòng "CHUẨN".
- GIAO KẾT QUẢ: `cho-edit/` không được git theo dõi → chép `final.mp4` (≤ 95MB; lớn hơn thì xuất thêm bản nén
  `ffmpeg -i final.mp4 -c:v libx264 -crf 26 -c:a copy ket-qua/<du-an>/final-nhe.mp4`) và `plan.json`, `bao-cao.md` vào
  `ket-qua/<du-an>/`, commit lên NHÁNH RIÊNG `video/<du-an>-<ngày>` và mở pull request tiêu đề "Video: <du-an>". KHÔNG sửa mã nguồn
  tool, KHÔNG gộp vào main. Trong mô tả PR ghi 2–3 dòng: đã dựng gì, còn thiếu gì.
- Người dùng tải video ở tab "Files changed" của PR (hoặc app GitHub) rồi đóng PR + xoá nhánh (để repo không nặng).

## Giới hạn
- Jules không có màn hình chat liên tục như Claude / ChatGPT: sửa video = giao task mới "sửa video <du-an> ở nhánh …: <yêu cầu>".
- Thời gian / số task mỗi ngày theo gói Jules của tài khoản. Video dài (> 2 phút) có thể quá thời gian một task.
