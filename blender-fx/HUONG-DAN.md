# Hiệu ứng Blender (khối `blenderFx`)

Blender (4.5 LTS, miễn phí, GPL — video dựng ra là của người dùng, dùng thương mại thoải mái) dựng những thứ
trình duyệt làm kém: **vật lý** (vỡ, đổ sập, rơi), **hạt có chiều sâu** (bokeh, bụi vàng, tia lửa), **vật liệu thật**
(kim loại, kính, ánh sáng), **mô hình tự lắp ráp**. Kết quả là chuỗi khung webp đè lên video như mọi khối khác.

## Khi nào dùng
- 1–3 KHOẢNH KHẮC ĐẮT GIÁ mỗi video (chốt giá, tên dự án, cao trào, mở/kết) — không rải khắp video.
- Đồ hoạ thường (chữ, thẻ, nhãn) vẫn dùng khối có sẵn; 3D nhẹ (chữ khối, ảnh bay) → `text3dPro` / `photo3d` (nhanh hơn).
- Blender đáng dùng khi cần: mảnh vỡ / vật rơi theo trọng lực, hàng trăm hạt có chiều sâu, mô hình nhà, phản chiếu thật.

## Quy trình (máy thật qua giao diện)
1. Lần đầu: `python scripts/nho_may.py blender "<folder>" cai` (tải ~400MB, 1 lần; Mac vào `_cache/blender/`).
2. `python scripts/blender_fx.py ds` / `xem <tên>` — chọn hiệu ứng + đọc thông số `data`.
3. THỬ: `python scripts/nho_may.py blender "<folder>" thu <hiệu ứng> --ten <tên> --giay 3 --data '{"chu": "GIÁ CHỈ\\n4,2 TỶ"}'`
   → xem `fx/<tên>/_thu.jpg` (4 khung trên nền giả). Chưa đẹp → đổi data, thử lại.
4. DỰNG: `… blender "<folder>" dung <hiệu ứng> --ten <tên> --giay 3 --data '…'` → `fx/<tên>/0001.webp…` + `fx.json`.
5. plan.json: `{"type": "blenderFx", "start": 4.2, "end": 7.2, "fx": "fx/<tên>", "z": 35}` — hạt sáng tự `"blend": "screen"`.
   Trường thêm: from, speed, loop (hạt nền quay vòng), fit, fadeIn, fadeOut (mặc định 0.2), opacity, z.
6. `nho_may.py check <mốc>` xem đúng chỗ, rồi render như thường.

`--giay` = thời lượng hiệu ứng = (end − start) của khối. Mốc vỡ / nổ trong data tính từ đầu hiệu ứng — canh đúng nhịp
lời nói / nhạc (vd chữ vỡ ngay khi giọng nói "chỉ còn…", hạt bung đúng phách mạnh).

## Hiệu ứng có sẵn
| tên | dùng cho | blend |
|---|---|---|
| `chu-vo` | chữ 3D kim loại tiếng Việt bay vào rồi vỡ vụn / đổ sập / bị thổi bay — chốt giá, hook mở đầu, chuyển đoạn | thường (trong suốt) |
| `hat-vang` | bụi vàng rơi có bokeh, nổ hạt sáng, đốm lửa bay lên — nền sang trọng, khoảnh khắc chúc mừng | screen |
| `nha-moc` | mô hình nhà tự lắp ráp (nền → tầng rơi nảy → cửa sổ bật → mái → cây), máy quay lượn — BĐS | thường |

## Font
`data.font` = tên font Google có tiếng Việt (mặc định Be Vietnam Pro), `data.dam` = độ đậm (mặc định 900),
`data.nghieng` = true. blender_fx.py tự tải .ttf vào `assets-chung/font-ttf/` (scripts/font_moi.py ttf). Chữ phải đúng dấu —
luôn xem `_thu.jpg` trước.

## Viết hiệu ứng MỚI (khi kịch bản cần thứ chưa có)
Tạo `blender-fx/<ten>.py` — docstring đầu file = mô tả + thông số data (blender_fx.py xem đọc từ đây):
```python
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _chung import *
J = job(); D = J.get("data", {})
s = scene_moi(J)                 # 1080×1920 (theo khung dự án), Eevee, nền trong suốt, môi trường phản chiếu
# scene_moi(J, nen_den=True) + J["screen"] = True  → hiệu ứng ánh sáng xuất nền đen, đè bằng blend screen
cam, tgt = camera((0, -12, 0), (0, 0, 0), 50)   # khung nhìn cao 5.76 đơn vị ở khoảng cách 12
...dựng vật thể: vat_lieu("Ten", "vang"|"bac"|"chrome"|"#hex"), den(...), key(obj, "location", khung, giá trị)...
phat_sang(s, muc=0.4)            # loá sáng (giữ alpha)
xuat(J)
```
Luật:
- MỌI chuyển động là hàm của số khung (keyframe, hoặc `bpy.app.handlers.frame_change_pre` tính toạ độ theo khung như
  chu-vo / hat-vang) — dựng khung nào cũng ra đúng, không phụ thuộc khung trước (để `thu` nhảy cóc được). KHÔNG dùng
  mô phỏng cần bake (rigid body / particle cache) trừ khi bake trong script trước `xuat`.
- Chữ đặt trong vùng an toàn: y ≥ 300px (thanh TikTok), không đè vùng phụ đề (dưới ~1500px) trừ khi cố ý.
- Thử nhanh: `thu` (nửa cỡ, 12 mẫu) — mỗi khung ~1–3s trên Mac; dựng thật 32 mẫu ~0.5–2s/khung.
- Ánh sáng: nền trong suốt nên vật phải tự đủ sáng; kim loại cần môi trường (scene_moi đã nạp `city`; data.moiTruong =
  city | studio | sunset | interior | forest | night | courtyard | sunrise).
- Đặt tên tiếng Việt không dấu, gạch nối; thêm dòng vào bảng trên.
