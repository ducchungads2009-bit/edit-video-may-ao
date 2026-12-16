"""CHỮ CHÁY: chữ nóng đỏ cam → vàng, lửa bốc lên từ mép trên mỗi nét, tàn lửa bay, chữ rung nhẹ vì nhiệt.
Hợp: "hot", sale, giá sốc, cao trào, "bùng nổ"."""
MAU, MAU2 = "#fff3b0", "#ff5a1f"
DAI = 2.5
MO = 3.5


def ve(c):
    cv2, np, m = c.cv2, c.np, c.math
    k = c.ease(c.t / 0.3)
    c.bong(c.mask, 0.45 * k)
    c.dan(c.mask, alpha=k)
    # lõi nóng sáng
    hot = cv2.resize(c.m8, (c.W // 2, c.H // 2))
    fl = 0.75 + 0.25 * m.sin(c.t * 31) * m.sin(c.t * 17)
    c.hq[:, :, 1] = cv2.add(c.hq[:, :, 1], (hot * 0.35 * fl * k).astype(np.uint8))
    c.hq[:, :, 2] = cv2.add(c.hq[:, :, 2], (hot * 0.6 * fl * k).astype(np.uint8))
    # lửa từ mép trên: điểm mép có pixel trống ngay phía trên
    if "top" not in c.state:
        e = c.epts
        up = c.m8[np.clip(e[:, 1].astype(int) - 6, 0, c.H - 1), e[:, 0].astype(int)] < 60
        c.state["top"] = e[up]
    top = c.state["top"]
    for _ in range(int(24 * k)):
        if not len(top):
            break
        x, y = top[c.rnd.randrange(len(top))]
        c.parts.append([x + c.rnd.uniform(-4, 4), y, c.rnd.uniform(-25, 25), -c.rnd.uniform(120, 260), 0, c.rnd.uniform(.25, .5),
                        c.rnd.uniform(4, 8), "ember", (20, 120 + c.rnd.randrange(100), 255)])
    if c.fi % 2 == 0 and len(top):
        x, y = top[c.rnd.randrange(len(top))]
        c.emit(x, y, 1, 60, .9, 3, "ember", 120, (60, 200, 255))
    g = cv2.resize(c.m8, (c.W // 4, c.H // 4)).astype(np.float32) * k * fl
    c.q[:, :, 1] = cv2.add(c.q[:, :, 1], (g * .18).astype(np.uint8)); c.q[:, :, 2] = cv2.add(c.q[:, :, 2], (g * .45).astype(np.uint8))
