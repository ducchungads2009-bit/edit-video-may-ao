"""VỆT SÁNG QUÉT: chữ nảy lên (phóng 0.85→1, mờ→rõ), một vệt sáng chéo quét qua mặt chữ như kim loại bóng, lấp lánh ở mép.
Hợp: giá, tên dự án, con số chính, thương hiệu. Màu mặc định trắng → vàng nhạt."""
MAU, MAU2 = "#ffffff", "#ffd27a"
DAI = 2.5


def ve(c):
    cv2, np = c.cv2, c.np
    k = c.ease(c.t / 0.35)
    s = 0.85 + 0.15 * k
    x0, y0, x1, y1 = c.box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    M = np.float32([[s, 0, cx * (1 - s)], [0, s, cy * (1 - s)]])
    m = cv2.warpAffine(c.mask, M, (c.W, c.H))
    c.bong(m, 0.5 * k)
    c.dan(m, alpha=k)
    ph = (c.t - 0.35) / 0.9   # vệt sáng chéo quét qua
    if 0 <= ph <= 1:
        bx = x0 - 200 + (x1 - x0 + 400) * c.ease(ph)
        Y0, Y1, X0, X1 = max(0, y0 - 20), min(c.H, y1 + 20), max(0, x0 - 20), min(c.W, x1 + 20)
        yy, xx = np.mgrid[Y0:Y1, X0:X1]
        band = np.clip(1 - np.abs((xx - bx) + (yy - cy) * 0.45) / 38, 0, 1).astype(np.float32)
        hl = np.zeros((c.H, c.W), np.float32)
        hl[Y0:Y1, X0:X1] = band * m[Y0:Y1, X0:X1]
        c.dan(hl, rgb=(255, 255, 255), alpha=0.9)
        g = (hl[::2, ::2] * 160).astype(np.uint8)
        for ch in range(3):
            c.hq[:, :, ch] = cv2.add(c.hq[:, :, ch], g)
        if c.fi % 3 == 0 and len(c.epts):
            for p in c.epts[np.abs(c.epts[:, 0] - bx) < 40][:2]:
                star(c, p[0], p[1], 18)
    if c.t > 1.3 and c.fi % 9 == 0 and len(c.epts):   # lấp lánh nhẹ sau đó
        p = c.epts[c.rnd.randrange(len(c.epts))]
        star(c, p[0], p[1], 14)


def star(c, x, y, r):
    cv2 = c.cv2
    cv2.line(c.sp, (int(x - r), int(y)), (int(x + r), int(y)), (255, 255, 255), 2, cv2.LINE_AA)
    cv2.line(c.sp, (int(x), int(y - r)), (int(x), int(y + r)), (255, 255, 255), 2, cv2.LINE_AA)
    cv2.circle(c.hq, (int(x / 2), int(y / 2)), 4, (200, 240, 255), -1, cv2.LINE_AA)
