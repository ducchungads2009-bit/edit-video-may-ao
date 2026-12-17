"""CHỮ TAN THÀNH HẠT: chữ hiện rõ, rồi tan dần từ trái sang phải thành bụi sáng bị gió thổi bay (kiểu "biến mất").
Hợp: kết đoạn, "không còn", "biến mất", nói về điều cũ / sai lầm. Tự lo phần kết (không mờ dần)."""
MAU, MAU2 = "#ffffff", "#cfd8e6"
DAI = 3.0
TU_KET = True


def ve(c):
    np, cv2 = c.np, c.cv2
    x0, y0, x1, y1 = c.box
    if "noise" not in c.state:
        rs = np.random.default_rng(9)
        nz = cv2.resize(rs.random((c.H // 16, c.W // 16)).astype(np.float32), (c.W, c.H), interpolation=cv2.INTER_CUBIC)
        xx = np.arange(c.W, dtype=np.float32)[None, :]
        c.state["thr"] = np.clip((xx - x0) / max(1, x1 - x0), 0, 1) * 0.8 + nz * 0.2
        c.state["prev"] = None
    k = c.ease(c.t / 0.3)
    prog = c.ease((c.t - 0.9) / (c.dai - 1.2)) * 1.05  # 0 → 1 tan hết
    alive = (c.state["thr"] > prog).astype(np.float32)
    c.bong(c.mask * alive, 0.4 * k)
    c.dan(c.mask * alive, alpha=k)
    # viền đang tan sáng lên + hạt bay
    front = c.mask * ((c.state["thr"] > prog - 0.04) & (c.state["thr"] <= prog + 0.02))
    if front.any():
        g = (cv2.resize(front, (c.W // 2, c.H // 2)) * 255).astype(np.uint8)
        c.hq[:, :, 0] = cv2.add(c.hq[:, :, 0], g); c.hq[:, :, 1] = cv2.add(c.hq[:, :, 1], g); c.hq[:, :, 2] = cv2.add(c.hq[:, :, 2], g)
        ys, xs = np.nonzero(front > 0.5)
        for i in c.rnd.sample(range(len(xs)), min(len(xs), 70)):
            c.parts.append([float(xs[i]), float(ys[i]), c.rnd.uniform(80, 260), c.rnd.uniform(-160, -40), 0, c.rnd.uniform(.6, 1.2),
                            c.rnd.uniform(1.5, 3), "dust", (230, 235, 245)])
