"""CHỮ ĐIỆN: chữ trắng xanh, tia điện bò dọc viền chữ và nhảy giữa các nét, chớp sáng theo nhịp.
Hợp: công nghệ, AI, "sốc", năng lượng, khoảnh khắc bất ngờ."""
MAU, MAU2 = "#ffffff", "#9fe3ff"
DAI = 2.5
MO = 2.5


def bolt(c, a, b, depth, col):
    cv2, rnd = c.cv2, c.rnd
    if depth == 0:
        cv2.line(c.sp, (int(a[0]), int(a[1])), (int(b[0]), int(b[1])), col, 2, cv2.LINE_AA)
        cv2.line(c.hq, (int(a[0] / 2), int(a[1] / 2)), (int(b[0] / 2), int(b[1] / 2)), (255, 170, 60), 3, cv2.LINE_AA)
        return
    L = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** .5
    mid = ((a[0] + b[0]) / 2 + rnd.uniform(-.22, .22) * L, (a[1] + b[1]) / 2 + rnd.uniform(-.22, .22) * L)
    bolt(c, a, mid, depth - 1, col)
    bolt(c, mid, b, depth - 1, col)


def ve(c):
    np = c.np
    k = c.ease(c.t / 0.25)
    flash = 1.0 if (int(c.t * 12) % 5 == 0) else 0.85
    c.bong(c.mask, 0.45 * k)
    c.dan(c.mask, alpha=k * flash)
    e = c.epts
    if not len(e):
        return
    c.rnd.seed(int(c.t * 18) * 131)
    for _ in range(6):
        a = e[c.rnd.randrange(len(e))]
        d = np.hypot(e[:, 0] - a[0], e[:, 1] - a[1])
        cand = e[(d > 40) & (d < 220)]
        if len(cand):
            b = cand[c.rnd.randrange(len(cand))]
            bolt(c, a, b, 4, (255, 240, 200))
    g = c.cv2.resize(c.m8, (c.W // 4, c.H // 4)).astype(np.float32) * flash * k  # quầng theo nét chữ, không phủ cả vùng
    c.q[:, :, 0] = c.cv2.add(c.q[:, :, 0], (g * .55).astype(np.uint8)); c.q[:, :, 1] = c.cv2.add(c.q[:, :, 1], (g * .3).astype(np.uint8))
    if c.fi % 4 == 0:
        p = e[c.rnd.randrange(len(e))]
        c.emit(p[0], p[1], 5, 350, .25, 2, "spark", 0, (255, 230, 180))
