"""TIA SÉT quanh vật: 3–5 tia điện zig-zag phóng từ vật ra ngoài, nháy theo nhịp, quầng xanh điện. Hợp: vật "có năng lượng",
khoảnh khắc mạnh, đồ công nghệ. Màu theo --mau-lua (mặc định cam; xanh = điện xanh, tim = điện tím)."""
TAT_KHI_MAT = True
MO = 2.5


def bolt(c, x0, y0, x1, y1, depth, col, th):
    cv2, rnd = c.cv2, c.rnd
    if depth == 0:
        cv2.line(c.sp, (int(x0), int(y0)), (int(x1), int(y1)), col, th, cv2.LINE_AA)
        cv2.line(c.hq, (int(x0 / 2), int(y0 / 2)), (int(x1 / 2), int(y1 / 2)), col, th + 2, cv2.LINE_AA)
        return
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    L = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** .5
    mx += rnd.uniform(-.25, .25) * L
    my += rnd.uniform(-.25, .25) * L
    bolt(c, x0, y0, mx, my, depth - 1, col, th)
    bolt(c, mx, my, x1, y1, depth - 1, col, th)
    if depth >= 3 and rnd.random() < .3:  # nhánh phụ
        a = rnd.uniform(0, 6.28)
        bolt(c, mx, my, mx + c.math.cos(a) * L * .35, my + c.math.sin(a) * L * .35, depth - 2, col, max(1, th - 1))


def ve(c):
    m = c.math
    col, glow = c.pal[3], c.pal[0]
    k = int(c.t * 20)  # đổi hình tia 20 lần/giây
    c.rnd.seed(k * 7919)
    n = 3 + k % 3
    for i in range(n):
        a = c.rnd.uniform(0, 6.28)
        r0, r1 = c.R * .9, c.R * c.rnd.uniform(1.8, 2.8)
        bolt(c, c.cx + m.cos(a) * r0, c.cy + m.sin(a) * r0, c.cx + m.cos(a) * r1, c.cy + m.sin(a) * r1, 4, col, 2)
    g = tuple(int(v * (.25 + .2 * (k % 2))) for v in glow)  # quầng nhẹ, nháy theo tia — không phủ màu lên vật
    c.cv2.circle(c.q, (int(c.cx / 4), int(c.cy / 4)), int(c.R * 2.2 / 4), g, -1, c.cv2.LINE_AA)
    if k % 5 == 0:
        c.emit(c.cx, c.cy, 6, 400, .25, 2)
