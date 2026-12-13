"""CHỮ 3D KIM LOẠI VỠ VỤN — chữ tiếng Việt khối kim loại bay vào, đứng một nhịp rồi vỡ thành mảnh bay tung (hoặc đổ sập).

data:
  chu        "GIÁ CHỈ\\n4,2 TỶ"   chữ (xuống dòng bằng \\n)
  mau        vang | vang-hong | bac | chrome | dong | den-bong | #hex     (mặc định vang)
  y          tâm chữ theo khung 1080×1920 (px, mặc định 900)
  rong       chữ rộng bao nhiêu phần khung (0.5–0.92, mặc định 0.82)
  day        độ dày khối (0.05–0.4, mặc định 0.16)
  vao        bay | no | khong          cách hiện (mặc định bay: từ sâu bay ra + nghiêng về)
  vo         giây bắt đầu vỡ (mặc định 60% thời lượng; false = không vỡ, chỉ là chữ 3D)
  kieuVo     no (bung về phía người xem) | sap (đổ sập rơi xuống) | gio (bị thổi ngang)
  manh       nho | vua | to         cỡ mảnh (mặc định vua)
  diemVo     [x, y] px chỗ vỡ đầu tiên (mặc định giữa chữ) — mảnh gần đó vỡ trước
  loe        true/false  chớp sáng lúc vỡ (mặc định true)
  can        lực cản không khí (mặc định 1.6; 0 = bay thẳng không chậm lại)
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _chung import *

J = job()
D = J.get("data", {})
s = scene_moi(J)
fps, N = J["fps"], J["frames"]
dur = N / fps

DIST = 12.0
vis_h = DIST * 24 / 50
vis_w = vis_h * J["w"] / J["h"]
cam, tgt = camera((0, -DIST, 0), (0, 0, 0), 50)

# ---- chữ
chu = str(D.get("chu", "NHAMOI")).replace("\\n", "\n")
cu = bpy.data.curves.new("Chu", "FONT")
cu.body = chu
f = font(J)
if f:
    cu.font = f
cu.align_x, cu.align_y = "CENTER", "CENTER"
cu.space_line = float(D.get("gianDong", 0.95))
day = float(D.get("day", 0.16))
cu.extrude = day / 2
cu.bevel_depth = day * 0.18
cu.bevel_resolution = 3
cu.resolution_u = 10
ob = bpy.data.objects.new("Chu", cu)
s.collection.objects.link(ob)
ob.rotation_euler = (math.radians(90), 0, 0)
bpy.context.view_layer.update()

# cỡ: rộng theo khung, không cao quá 30% khung
dx, dz = ob.dimensions.x, ob.dimensions.y
k = min(vis_w * float(D.get("rong", 0.82)) / max(dx, 1e-3), vis_h * 0.30 / max(dz, 1e-3))
y_px = float(D.get("y", 900))
z0 = (J["h"] / 2 - y_px) / J["h"] * vis_h
ob.scale = (k, k, k)
ob.location = (0, 0, z0)

mau = D.get("mau", "vang")
mat = vat_lieu("KimLoai", mau)
cu.materials.append(mat)

den("AREA", (-4, -7, 5), 900, (1, 0.96, 0.9), 5)
den("AREA", (5, -5, -2), 450, (0.9, 0.95, 1), 4)
den("AREA", (0, 4, 3), 700, (1, 1, 1), 6)  # viền sau

# ---- hiện vào
vao = D.get("vao", "bay")
f_in = giay(J, min(0.7, dur * 0.25))
if vao == "bay":
    key(ob, "location", 1, (0, 6, z0 + 0.4))
    key(ob, "rotation_euler", 1, (math.radians(90 + 28), 0, math.radians(-12)))
    key(ob, "location", f_in, (0, 0, z0))
    key(ob, "rotation_euler", f_in, (math.radians(90), 0, 0))
elif vao == "no":
    key(ob, "scale", 1, (0.001, 0.001, 0.001))
    key(ob, "scale", f_in, (k, k, k))
    for fc in ob.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation, kp.easing = "BACK", "EASE_OUT"

# máy quay đẩy nhẹ suốt cảnh (sống động)
key(cam, "location", 1, (0, -DIST, 0))
key(cam, "location", N, (0.25, -DIST * 0.93, 0.12), "LINEAR")

vo = D.get("vo", round(dur * 0.6, 2))
if vo is not False and vo is not None:
    f_vo = giay(J, float(vo))
    # ---- mảnh vỡ: bản phẳng của chữ -> tam giác -> chia nhỏ cạnh dài -> tách rời -> làm dày bằng Solidify
    cu2 = cu.copy()
    cu2.extrude, cu2.bevel_depth = 0, 0
    o2 = bpy.data.objects.new("Manh", cu2)
    s.collection.objects.link(o2)
    o2.rotation_euler, o2.scale, o2.location = ob.rotation_euler.copy(), ob.scale.copy(), Vector((0, 0, z0))
    o2.animation_data_clear()
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o2.evaluated_get(dg))
    me.transform(o2.matrix_world)
    bpy.data.objects.remove(o2)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    cao = dz * k
    maxlen = cao * {"nho": 0.07, "vua": 0.12, "to": 0.2}.get(D.get("manh", "vua"), 0.12)
    for _ in range(6):
        dai = [e for e in bm.edges if e.calc_length() > maxlen]
        if not dai:
            break
        bmesh.ops.subdivide_edges(bm, edges=dai, cuts=1, use_grid_fill=False)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.split_edges(bm, edges=bm.edges[:])
    bm.to_mesh(me)
    bm.free()
    sh = bpy.data.objects.new("ManhVo", me)
    s.collection.objects.link(sh)
    me.materials.append(mat)
    so = sh.modifiers.new("Day", "SOLIDIFY")
    so.thickness, so.offset = day * k, 0
    so.use_even_offset = True

    # ẩn / hiện đúng khung vỡ
    for o, an_truoc in ((ob, False), (sh, True)):
        o.hide_render = an_truoc
        o.keyframe_insert("hide_render", frame=f_vo - 1)
        o.hide_render = not an_truoc
        o.keyframe_insert("hide_render", frame=f_vo)

    # động học từng mảnh (tính sẵn, mỗi khung đặt lại toạ độ)
    goc = [v.co.copy() for v in me.vertices]
    tris = [list(p.vertices) for p in me.polygons]
    if D.get("diemVo"):
        px, py = D["diemVo"]
        tam = Vector(((px - J["w"] / 2) / J["w"] * vis_w, 0.4, (J["h"] / 2 - py) / J["h"] * vis_h))
    else:
        tam = Vector((0, 0.4, z0))
    kieu = D.get("kieuVo", "no")
    rng = random.Random(J.get("seed", 7))
    DL = []
    for t in tris:
        c = sum((goc[i] for i in t), Vector()) / 3
        d = c - tam
        kc = d.length
        if kieu == "sap":
            v = Vector((d.x * 0.6, -rng.uniform(0.2, 1.2), rng.uniform(0, 1.2)))
            g = 9.0
        elif kieu == "gio":
            v = Vector((rng.uniform(4, 9), rng.uniform(-2, 0.5), rng.uniform(-0.5, 1.5)))
            g = 1.5
        else:
            dd = d.normalized() if kc > 1e-4 else Vector((0, -1, 0))
            dd = (dd + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * 0.7).normalized()
            v = dd * rng.uniform(2.5, 6) + Vector((0, -rng.uniform(1, 4), rng.uniform(0, 1.2)))
            g = 2.5
        ax = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized()
        w = rng.uniform(3, 12) * (1 if kieu != "sap" else 0.6)
        tre = kc * (0.05 if kieu != "gio" else 0.0) + (max(0, c.x - (-vis_w)) * 0.03 if kieu == "gio" else 0)
        DL.append((t, c, v, ax, w, tre, g))

    CAN = float(D.get("can", 1.6))

    def cap_nhat(scene, *_):
        fr = scene.frame_current + scene.frame_current_final % 1
        tau0 = (fr - f_vo) / fps
        co = [0.0] * (len(goc) * 3)
        for t, c, v, ax, w, tre, g in DL:
            tau = max(0.0, tau0 - tre)
            R = Matrix.Rotation(w * tau, 3, ax)
            di = (1 - math.exp(-CAN * tau)) / CAN  # lực cản: bung mạnh rồi trôi chậm (kiểu điện ảnh)
            dc = v * di + Vector((0, 0, -0.5 * g * tau * tau))
            for i in t:
                p = R @ (goc[i] - c) + c + dc
                co[3 * i:3 * i + 3] = (p.x, p.y, p.z)
        me.vertices.foreach_set("co", co)
        me.update()

    bpy.app.handlers.frame_change_pre.append(cap_nhat)

    if D.get("loe", True):  # chớp sáng ở điểm vỡ
        L = bpy.data.lights.new("Loe", "POINT")
        L.color = (1, 0.85, 0.55)
        lo = bpy.data.objects.new("Loe", L)
        s.collection.objects.link(lo)
        lo.location = tam + Vector((0, -1.2, 0))
        for fr, e in ((f_vo - 1, 0), (f_vo, 4000), (f_vo + round(fps * 0.35), 0)):
            L.energy = e
            L.keyframe_insert("energy", frame=fr)

phat_sang(s, muc=0.35, nguong=0.9, co=6)
xuat(J)
