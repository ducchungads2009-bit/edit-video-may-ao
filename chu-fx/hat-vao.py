"""HẠT TỤ THÀNH CHỮ: hàng nghìn hạt sáng bay từ khắp nơi về đúng nét chữ (lần lượt trái → phải), chữ hiện rõ dần, loé sáng
lúc tụ xong. Hợp: mở đầu, hé lộ tên / con số, "AI tạo ra"."""
MAU, MAU2 = "#ffffff", "#ffd27a"
DAI = 3.0


def ve(c):
    np, cv2 = c.np, c.cv2
    P = c.pts
    if "src" not in c.state:
        rs = np.random.default_rng(5)
        ang = rs.uniform(0, 6.283, len(P))
        r = rs.uniform(300, 900, len(P))
        c.state["src"] = P + np.stack([np.cos(ang) * r, np.sin(ang) * r - 200], 1)
        x0, _, x1, _ = c.box
        c.state["delay"] = (P[:, 0] - x0) / max(1, x1 - x0) * 0.6 + rs.uniform(0, 0.25, len(P))
    T = 1.4
    p = np.clip((c.t - c.state["delay"]) / T, 0, 1)
    e = 1 - (1 - p) ** 3
    pos = c.state["src"] * (1 - e[:, None]) + P * e[:, None]
    live = (p > 0) & (p < 1)
    for (x, y), on in zip(pos[::2], live[::2]):
        if on:
            cv2.circle(c.sp, (int(x), int(y)), 2, (210, 240, 255), -1, cv2.LINE_AA)
    done = float((p >= 1).mean())
    a = c.ease((done - 0.6) / 0.4)
    c.bong(c.mask, 0.45 * a)
    c.dan(c.mask, alpha=a)
    if 0.95 < done and "boom" not in c.state:
        c.state["boom"] = c.t
    if "boom" in c.state:
        f = 1 - c.ease((c.t - c.state["boom"]) / 0.5)
        g = cv2.resize(c.m8, (c.W // 4, c.H // 4)).astype(np.float32) * f
        for ch, w in enumerate((.5, .8, 1.0)):
            c.q[:, :, ch] = cv2.add(c.q[:, :, ch], (g * w).astype(np.uint8))
