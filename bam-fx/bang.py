"""BĂNG GIÁ: tinh thể băng mọc dần quanh vật (các nhánh lục giác), khói lạnh tỏa xuống, lấp lánh. Hợp: đồ uống lạnh, kem,
"đóng băng" khoảnh khắc, giá "đóng băng"."""
TAT_KHI_MAT = True
MO = 3.0


def crystal(c, x, y, L, a, depth, col):
    cv2, m = c.cv2, c.math
    x2, y2 = x + m.cos(a) * L, y + m.sin(a) * L
    cv2.line(c.sp, (int(x), int(y)), (int(x2), int(y2)), col, 1 if depth < 2 else 2, cv2.LINE_AA)
    if depth > 0:
        for s in (-1, 1):
            crystal(c, x + (x2 - x) * .55, y + (y2 - y) * .55, L * .45, a + s * 1.047, depth - 1, col)


def ve(c):
    m = c.math
    g = c.ease((c.t - c.t0) / 0.8)  # mọc dần
    col = (255, 240, 210)
    c.rnd.seed(42)
    for i in range(14):
        a = i / 14 * 6.283 + c.rnd.uniform(-.15, .15)
        L = c.R * c.rnd.uniform(.35, .7) * g
        x, y = c.cx + m.cos(a) * c.R * .92, c.cy + m.sin(a) * c.R * .92
        if L > 3:
            crystal(c, x, y, L, a, 2, col)
    c.cv2.circle(c.q, (int(c.cx / 4), int(c.cy / 4)), int(c.R * 1.8 / 4), (55, 40, 18), -1, c.cv2.LINE_AA)
    c.rnd.seed(int(c.t * 60))
    # khói lạnh rơi xuống
    for _ in range(2):
        c.parts.append([c.cx + c.rnd.uniform(-c.R, c.R), c.cy + c.R * .8, c.rnd.uniform(-15, 15), c.rnd.uniform(30, 70), 0,
                        c.rnd.uniform(1.0, 1.6), c.rnd.uniform(0, 6.28), "steam"])
    if c.rnd.random() < .5:
        a = c.rnd.uniform(0, 6.28)
        c.emit(c.cx + m.cos(a) * c.R, c.cy + m.sin(a) * c.R, 1, 30, .4, 2, "ember")
