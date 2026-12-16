"""GLITCH: chữ hiện bằng nhiễu số — lát cắt ngang lệch, tách kênh đỏ / xanh, vạch quét; ổn định rồi giật lại 1–2 nhịp.
Hợp: "sự thật", bất ngờ, công nghệ, lỗi, tin nóng."""
MAU, MAU2 = "#ffffff", "#e8f4ff"
DAI = 2.5


def ve(c):
    cv2, np = c.cv2, c.np
    c.rnd.seed(int(c.t * 24) * 977)
    burst = c.t < 0.45 or (0.95 < c.t < 1.12) or (1.7 < c.t < 1.8)
    m = c.mask
    if burst:
        m = m.copy()
        x0, y0, x1, y1 = c.box
        for _ in range(6):
            a = c.rnd.randint(y0, max(y0 + 1, y1 - 8))
            b = min(c.H, a + c.rnd.randint(6, 40))
            m[a:b] = np.roll(m[a:b], c.rnd.randint(-60, 60), axis=1)
        sh = c.rnd.randint(6, 16)
        c.dan(np.roll(m, -sh, axis=1), rgb=(255, 60, 40), alpha=0.85)    # kênh xanh lơ lệch trái
        c.dan(np.roll(m, sh, axis=1), rgb=(60, 40, 255), alpha=0.85)     # kênh đỏ lệch phải
        if c.rnd.random() < 0.5:
            yy = c.rnd.randint(y0, y1)
            cv2.line(c.sp, (x0 - 40, yy), (x1 + 40, yy), (200, 255, 255), 2)
    c.bong(c.mask, 0.4)
    c.dan(m, alpha=1.0 if not burst or c.rnd.random() < 0.7 else 0.4)
    # vạch quét mảnh suốt thời gian
    x0, y0, x1, y1 = c.box
    yy = int(y0 + (y1 - y0) * ((c.t * 1.3) % 1))
    cv2.line(c.sp, (x0, yy), (x1, yy), (70, 90, 90), 1)
