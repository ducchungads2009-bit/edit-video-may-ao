# Hiệu ứng BÁM VẬT tự viết — `bam-fx/<kiểu>.py`

Hiệu ứng có sẵn trong `scripts/bam_vat.py`: lua, nangluong, ngam, hoi, muc. Mọi file trong thư mục này là một KIỂU mới, gọi như
kiểu có sẵn: `bam_vat.py ve "<du-an>" <tên vật đã dò> <kiểu>`. AI được (và nên) viết kiểu mới khi ý tưởng video cần — giống viết
cảnh AI / hiệu ứng Blender. Có sẵn: `set` (tia sét), `holo` (hologram), `bang` (băng giá), `luoi-mat` (lưới mặt, cần `do --mat`).

## Hợp đồng
```python
TAT_KHI_MAT = True   # vật ra khỏi khung / bị che -> hiệu ứng tắt dần (False: vẫn vẽ ở vị trí nội suy)
MO = 3.0             # độ nhoè lớp quầng nửa cỡ (hq)
def ve(c):           # gọi mỗi khung (30 khung/giây)
    ...
```
`c` có: `t` (giây gốc), `t0`, `t1`, `fi` (số khung), `dt`; hộp vật `x, y, w, h`, tâm `cx, cy`, bán kính `R`; khung `W, H`;
`pts_at(t)` (điểm mặt 478 / None), `box_at(t)` (hộp lúc khác — vẽ đuôi, dự đoán hướng bay); `intro` (0→1 trong 0,3 giây đầu);
`vis`; `pal` (4 màu BGR theo `--mau-lua`: đậm→sáng); `chu` (chuỗi `--chu`); `state` (dict giữ trạng thái giữa các khung);
`rnd` (random có hạt cố định — dựng lại ra y hệt); `cv2, np, math, ease`.
Lớp vẽ (cộng sáng trên nền đen, render tự đặt blend screen):
- `c.q`  — 1/4 cỡ, nhoè rất mạnh: quầng sáng rộng. Toạ độ chia 4.
- `c.hq` — 1/2 cỡ, nhoè vừa (MO): lõi sáng, vệt, khói. Toạ độ chia 2.
- `c.sp` — cỡ thật, nét sắc + loé nhẹ: đường mảnh, tia, chữ, góc khung.
Hạt: `c.emit(x, y, số, tốc_độ, đời_giây, cỡ, kiểu, bay_lên)` — kiểu "spark" (tia rơi), "ember" (đốm bay lên), "flame" (lửa),
"steam" (khói: `c.parts.append([x, y, vx, vy, 0, đời, pha, "steam"])`).

## Luật
1. Chuyển động là HÀM CỦA `c.t` (và `c.rnd.seed(...)` theo t) — không phụ thuộc thứ tự chạy; dựng lại ra y hệt.
2. Chỉ CỘNG SÁNG (màu trên nền đen). Không vẽ nền, không che người. Màu tối = trong suốt.
3. Bám theo hộp: mọi kích thước tính theo `c.R` / `c.w` (vật gần, xa đều đẹp).
4. Chữ trong hiệu ứng: chữ Latin không dấu ngắn bằng `cv2.putText` (cv2 không vẽ dấu tiếng Việt). Chữ tiếng Việt → khối chip / text
   riêng + `bam_vat.py gan` cho nó đi theo vật.
5. Thử: `bam_vat.py thu "<du-an>" <tên> <kiểu> --tu … --den …` → `_work/bam/thu-<tên>-<kiểu>.jpg` (4 khung ghép lên video). XEM,
   sửa, thử lại tới khi đẹp rồi mới `ve`. Mỗi file ≤ ~120 dòng; ghi docstring: hiệu ứng là gì, hợp với lúc nào.
6. Kiểu hay → giữ lại trong bam-fx (dùng lại cho video sau), ghi 1 dòng vào danh sách "Có sẵn" ở trên.
