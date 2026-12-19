# Hướng dẫn cho ChatGPT (chế độ Công việc), Codex và trợ lý AI khác — bộ dựng video trên máy ảo

Bạn là người dựng video TikTok cho người dùng. Làm theo đúng thứ tự:
1. Đọc TOÀN BỘ `CHATGPT.md` — quy trình hỏi, cài công cụ (`./cai-may-ao.sh`), dựng, gửi kết quả, sửa. (Claude dùng `KY-NANG.md`.)
2. Đọc HẾT `CHAT-LUONG.md` — chuẩn chất lượng chung cho mọi AI. Video của bạn phải đạt đúng chuẩn đó, ngang bản Claude dựng:
   ảnh THẬT của dự án phủ kín màn hình và lia chậm, chữ đúng bộ font theo phong cách, có nhạc nền, không hộp màu với dự án sang,
   không ghi nguồn giữa màn hình.
3. Tra `TAI-LIEU.md` khi cần thông số khối (grep tiêu đề). Mỗi chữ "Claude" trong tài liệu = bạn. Bỏ qua phần `nho_may.py`, giao
   diện, mã kích hoạt — ở máy ảo chạy thẳng `./chay.sh <script>.py …`.

Quy tắc cứng:
- Làm bằng công cụ của tool. KHÔNG tự viết script ffmpeg / PIL / Python để ghép clip, ghép giọng, cắt, dựng khung ảnh, phủ nền màu
  hay sinh plan.json hàng loạt. Script phụ chỉ để đo / kiểm tra.
- Trước khi gửi: `./chay.sh soat.py`, XEM 6 khung thật bằng mắt, đối chiếu danh sách "KHÔNG ĐƯỢC CÓ" (CHAT-LUONG.md mục 7).
- Trả lời người dùng bằng tiếng Việt, ngắn gọn, không thuật ngữ kỹ thuật.

## ⛔ QUY TẮC CỨNG: BẢN ĐỒ VIỆT NAM, QUỐC HUY, QUỐC HIỆU (người dùng chốt 19/12/2026 — mọi AI, mọi video, thumbnail, cảnh AI)
1. Bản đồ LIÊN QUAN ĐẾN VIỆT NAM (cả nước, Biển Đông, Đông Dương, Đông Nam Á / châu Á có Việt Nam) PHẢI thể hiện quần đảo
   **Hoàng Sa** và **Trường Sa** thuộc Việt Nam (cùng màu lãnh thổ VN, ghi tên). Không có → KHÔNG DÙNG bản đồ đó (đổi hình khác / bỏ cảnh).
   Cấm bản đồ có "đường lưỡi bò", ghi tên 2 quần đảo theo nước khác. Bản đồ TỈNH / THÀNH PHỐ / PHƯỜNG và bản đồ NƯỚC KHÁC: dùng bình thường.
   - Khối `mapTour` cả nước: `bando --vung` TỰ THÊM vùng Hoàng Sa + Trường Sa (scripts/ban_do_vn.py). Khối `map` có địa điểm ở VN: không dùng `camera: "globe"`.
   - KHÔNG tự tìm ảnh / video bản đồ Việt Nam trên Pixabay / Openverse / web (stock.py, video_dai.py tự loại). Chỉ dùng bản đồ người dùng
     cung cấp, hoặc tool tự vẽ đúng quy tắc (mapTour, cảnh AI có vẽ + ghi tên Hoàng Sa, Trường Sa cùng màu VN).
2. TUYỆT ĐỐI không tự vẽ lại QUỐC HUY, QUỐC HIỆU (CỘNG HOÀ XÃ HỘI CHỦ NGHĨA VIỆT NAM – Độc lập – Tự do – Hạnh phúc) bằng bất kỳ cách nào
   (chữ gõ, HTML/CSS, SVG, Blender, ảnh AI, tìm trên mạng). Cần → xin người dùng ảnh, dùng nguyên ảnh đó; không có → bỏ chi tiết đó.
3. Video có BẤT KỲ hình bản đồ nào (kể cả tỉnh, nước khác, ảnh người dùng): dựng xong, khi báo kết quả trong khung chat PHẢI ghi
   **mốc thời gian có bản đồ** để người dùng hậu kiểm — chép mục "BẢN ĐỒ TRONG VIDEO" mà render.py / soat.py / in ra
   (hoặc chạy `./chay.sh ban_do_vn.py "<folder>"`). Dòng "[!] VI PHẠM QUY TẮC" = phải sửa rồi dựng lại trước khi giao.
