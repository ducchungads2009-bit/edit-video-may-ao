# Hiệu ứng CHỮ tự viết — `chu-fx/<kiểu>.py`

Dùng: `chu_vfx.py "<du-an>" <tên> --chu "…" --kieu <kiểu>` (scripts/chu_vfx.py). Có sẵn: `quet`, `lua`, `dien`, `hat-vao`, `hat-ra`,
`neon`, `glitch`. AI được (và nên) viết kiểu mới khi ý video cần — mỗi file 1 kiểu, ≤ ~100 dòng, docstring ghi hợp lúc nào.

## Hợp đồng
```python
MAU, MAU2 = "#ffffff", "#ffd27a"   # màu mặc định (trên → dưới); người dùng đổi bằng --mau / --mau2
DAI = 2.5                          # giây mặc định
MO, MO_Q = 3, 8                    # độ nhoè lớp quầng 1/2 và 1/4
TU_KET = False                     # True: kiểu tự lo phần kết (không mờ dần 0,25 giây cuối)
def ve(c): ...                     # gọi mỗi khung (30 khung/giây)
```
`c`: `t` (0 → `dai`), `p` (0–1), `fi`; `mask` (mặt nạ chữ float 0–1 cỡ khung), `m8` (uint8), `edge` (viền chữ uint8), `pts`
(≤ 3000 điểm trong nét chữ, Nx2), `epts` (≤ 1500 điểm trên viền), `box` (x0, y0, x1, y1 của chữ), `fill` (màu chữ đã chuyển dọc),
`c1`, `c2` (BGR); `state` (dict giữ qua các khung), `rnd`, `cv2`, `np`, `math`, `ease`.
Vẽ:
- `c.dan(mặt_nạ, rgb=None|(B,G,R)|ảnh, alpha)` — SƠN chữ lên lớp chữ (đặc, che video). Biến dạng chữ = biến dạng mặt nạ rồi dán
  (warpAffine, np.roll, nhân với mặt nạ khác…).
- `c.q` (1/4 cỡ) / `c.hq` (1/2) / `c.sp` (cỡ thật): lớp SÁNG cộng thêm (quầng, tia, hạt) — màu trên nền đen; toạ độ chia 4 / 2 / 1.
- Hạt: `c.emit(x, y, số, tốc_độ, đời, cỡ, kiểu, bay_lên, màu)` — kiểu "spark" (tia rơi), "ember" (bay lên), "dust" (trôi, chậm dần);
  hoặc `c.parts.append([x, y, vx, vy, 0, đời, cỡ, kiểu, màu])`.

## Luật
1. Chữ PHẢI ĐỌC ĐƯỢC rõ ít nhất 1,2 giây (hiệu ứng mạnh ở vào / ra, giữa ổn định). Dấu tiếng Việt không được vỡ / mất.
2. Chuyển động là hàm của `c.t` (+ `c.rnd.seed(...)` theo t) — dựng lại ra y hệt.
3. Kích thước theo `c.box` (chữ to / nhỏ đều đẹp). Không vẽ ra ngoài khung quá xa chữ (lớp tính trong vùng `c.vung`).
4. XEM `_work/chu-vfx/<tên>.jpg` (4 khung, `--nen <giây>` = khung video thật làm nền) trước khi đưa vào plan.
5. Kiểu hay → giữ trong chu-fx, ghi vào danh sách "Có sẵn" ở trên và trong docstring của scripts/chu_vfx.py.
