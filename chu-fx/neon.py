"""NEON: chữ là ống đèn neon — viền màu sáng + lõi trắng mảnh, bật chập chờn 0,6 giây đầu rồi sáng đều, hơi "thở".
Hợp: đêm, quán, phong cách trẻ / retro, tên quán / món. Màu ống: --mau (mặc định hồng neon), --mau2 = quầng."""
MAU, MAU2 = "#ff4fd8", "#ff4fd8"
DAI = 2.5
MO = 4
MO_Q = 10


def ve(c):
    cv2, np, m = c.cv2, c.np, c.math
    on_pat = [1, 0, 1, 1, 0, 0, 1, 0, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1]
    i = int(c.t * 30)
    on = 1.0 if i >= len(on_pat) else on_pat[i] * (0.6 + 0.4 * (i / len(on_pat)))
    on *= 0.93 + 0.07 * m.sin(c.t * 5)
    tube = cv2.dilate(c.edge, np.ones((5, 5), np.uint8)).astype(np.float32) / 255
    core = c.edge.astype(np.float32) / 255
    col = tuple(float(v) for v in c.c1)
    c.dan(tube, rgb=col, alpha=on)
    c.dan(core, rgb=(255, 255, 255), alpha=on * 0.9)
    c.dan(c.mask, rgb=col, alpha=0.12 * on)  # lòng chữ hơi ửng
    g = cv2.resize(cv2.dilate(c.edge, np.ones((3, 3), np.uint8)), (c.W // 2, c.H // 2)).astype(np.float32) * on
    for ch in range(3):
        c.hq[:, :, ch] = cv2.add(c.hq[:, :, ch], (g * c.c2[ch] / 255).astype(np.uint8))
    gq = cv2.resize(c.m8, (c.W // 4, c.H // 4)).astype(np.float32) * on * 0.5
    for ch in range(3):
        c.q[:, :, ch] = cv2.add(c.q[:, :, ch], (gq * c.c2[ch] / 255).astype(np.uint8))
