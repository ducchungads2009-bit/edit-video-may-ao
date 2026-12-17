"""LƯỚI MẶT QUÉT (sau `do --mat`): lưới tam giác 3D trên khuôn mặt hiện theo vạch quét từ trên xuống rồi mờ dần còn chấm mốc,
viền mắt / môi sáng hơn. Kiểu "AI đọc biểu cảm". Đặt chữ biểu cảm / số liệu bằng khối chip riêng (đừng che mắt, miệng)."""
TAT_KHI_MAT = True
MO = 1.5
_E = None


def edges():
    global _E
    if _E is None:
        from mediapipe.tasks.python import vision
        C = vision.FaceLandmarksConnections
        _E = ([(e.start, e.end) for e in C.FACE_LANDMARKS_TESSELATION],
              [(e.start, e.end) for e in (C.FACE_LANDMARKS_LEFT_EYE + C.FACE_LANDMARKS_RIGHT_EYE + C.FACE_LANDMARKS_LIPS
                                          + C.FACE_LANDMARKS_FACE_OVAL)])
    return _E


def ve(c):
    P = c.pts_at(c.t)
    if not P:
        return
    cv2 = c.cv2
    tess, hi = edges()
    ph = c.ease((c.t - c.t0) / 1.0)            # vạch quét đi xuống trong 1 giây đầu
    yq = c.y + c.h * ph
    fade = 1 - 0.75 * c.ease((c.t - c.t0 - 1.2) / 0.8)  # sau đó lưới mờ còn 25%
    col = tuple(int(v * fade) for v in (255, 210, 120))
    for a, b in tess[::2]:
        pa, pb = P[a], P[b]
        if pa[1] <= yq and pb[1] <= yq:
            cv2.line(c.sp, tuple(pa), tuple(pb), col, 1, cv2.LINE_AA)
    for a, b in hi:
        pa, pb = P[a], P[b]
        if pa[1] <= yq and pb[1] <= yq:
            cv2.line(c.sp, tuple(pa), tuple(pb), (255, 240, 200), 2, cv2.LINE_AA)
    for i in range(0, len(P), 9):
        if P[i][1] <= yq:
            cv2.circle(c.sp, tuple(P[i]), 2, (255, 255, 255), -1, cv2.LINE_AA)
    if ph < 1:
        cv2.line(c.sp, (int(c.x - 30), int(yq)), (int(c.x + c.w + 30), int(yq)), (255, 230, 150), 2, cv2.LINE_AA)
        cv2.rectangle(c.q, (int((c.x - 30) / 4), int((yq - 30) / 4)), (int((c.x + c.w + 30) / 4), int(yq / 4)), (90, 70, 20), -1)
