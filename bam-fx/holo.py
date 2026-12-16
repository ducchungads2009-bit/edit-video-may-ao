"""HOLOGRAM quanh vật: 2 vòng elip nghiêng quay (như bệ chiếu), vạch quét dọc chạy qua vật, chấm số liệu nhấp nháy, góc khung.
Hợp: giới thiệu sản phẩm / món đồ, "AI phân tích". Chữ nhỏ cạnh vật: --chu "PHÂN TÍCH" (chữ Latin không dấu cho chắc nét)."""
TAT_KHI_MAT = True
MO = 2.0


def ve(c):
    cv2, m = c.cv2, c.math
    col = (255, 220, 120)  # xanh lơ (BGR)
    dim = tuple(int(v * .55) for v in col)
    a = c.intro
    rx, ry = int(c.R * 1.5 * a), int(c.R * .45 * a)
    base_y = int(c.cy + c.R * .95)
    for j, (sx, sp) in enumerate(((1.0, 1.3), (1.25, -0.9))):
        ang = m.degrees(c.t * sp)
        cv2.ellipse(c.sp, (int(c.cx), base_y), (int(rx * sx), int(ry * sx)), 0, ang, ang + 250, col if j == 0 else dim, 2, cv2.LINE_AA)
        cv2.ellipse(c.hq, (int(c.cx / 2), base_y // 2), (int(rx * sx / 2), int(ry * sx / 2)), 0, ang, ang + 250, dim, 3, cv2.LINE_AA)
    # vạch quét dọc
    ph = (c.t * .8) % 1.0
    yy = int(c.y + c.h * ph)
    cv2.line(c.sp, (int(c.x - 10), yy), (int(c.x + c.w + 10), yy), col, 2, cv2.LINE_AA)
    cv2.rectangle(c.q, (int(c.x / 4), int((yy - 18) / 4)), (int((c.x + c.w) / 4), int((yy + 4) / 4)), tuple(int(v * .35) for v in col), -1)
    # góc khung
    L = int(min(c.w, c.h) * .22)
    for (bx, by, dx, dy) in ((c.x, c.y, 1, 1), (c.x + c.w, c.y, -1, 1), (c.x, c.y + c.h, 1, -1), (c.x + c.w, c.y + c.h, -1, -1)):
        cv2.line(c.sp, (int(bx), int(by)), (int(bx + dx * L), int(by)), col, 2, cv2.LINE_AA)
        cv2.line(c.sp, (int(bx), int(by)), (int(bx), int(by + dy * L)), col, 2, cv2.LINE_AA)
    # cột số liệu nhấp nháy bên phải
    tx = int(c.x + c.w + 24)
    for i in range(5):
        on = (int(c.t * 6) + i * 3) % 7 != 0
        w = int(30 + 60 * abs(m.sin(c.t * 2 + i)))
        if on:
            cv2.line(c.sp, (tx, int(c.y + 14 + i * 16)), (tx + w, int(c.y + 14 + i * 16)), dim, 3, cv2.LINE_AA)
    if c.chu:
        cv2.putText(c.sp, c.chu, (tx, int(c.y)), cv2.FONT_HERSHEY_SIMPLEX, .7, col, 2, cv2.LINE_AA)
