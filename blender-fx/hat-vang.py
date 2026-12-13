"""HẠT SÁNG — bụi vàng / tia lửa / bokeh lấp lánh, có chiều sâu (gần mờ nhoè, xa nhỏ nét). Xuất nền ĐEN,
khối blenderFx đè lên video bằng "blend": "screen" (chỉ cộng ánh sáng, chỗ đen biến mất).

data:
  kieu     roi (bụi vàng rơi chậm, xoáy nhẹ — nền sang trọng) | bung (nổ tung từ 1 điểm rồi rơi — lúc chốt giá, khai trương)
           | bay-len (đốm lửa / đom đóm bay lên — ấm, cảm xúc)            (mặc định roi)
  mau      "#FFC35A" màu hạt (mặc định vàng kim); mau2 = màu thứ hai trộn ngẫu nhiên (mặc định "#FFF1C9")
  soLuong  số hạt (mặc định 260; bung 420)
  co       cỡ hạt (mặc định 1)
  sang     độ sáng (mặc định 1)
  mo       độ nhoè chiều sâu 0–1 (mặc định 0.6; 0 = mọi hạt đều nét)
  tam      [x, y] px chỗ nổ (bung; mặc định [540, 800])
  luc      giây nổ (bung; mặc định 0.2)
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _chung import *

J = job()
D = J.get("data", {})
J["screen"] = True
s = scene_moi(J, nen_den=True)
s.render.use_motion_blur = True
fps, N = J["fps"], J["frames"]
dur = N / fps
DIST = 12.0
vis_h = DIST * 24 / 50
vis_w = vis_h * J["w"] / J["h"]
mo = float(D.get("mo", 0.6))
cam, tgt = camera((0, -DIST, 0), (0, 0, 0), 50, dof=(0.08 / mo) if mo > 0 else None)
s.eevee.bokeh_max_size = 220

kieu = D.get("kieu", "roi")
n = int(D.get("soLuong", 420 if kieu == "bung" else 260))
co = float(D.get("co", 1)) * 0.035
rng = random.Random(J.get("seed", 7))
c1, c2 = hex_rgb(D.get("mau", "#FFC35A")), hex_rgb(D.get("mau2", "#FFF1C9"))

# 1 lưới chứa n hạt (khối 20 mặt nhỏ), mỗi khung đặt lại toạ độ — tua tới khung nào cũng đúng
bm = bmesh.new()
nhom = []
for i in range(n):
    r = co * rng.uniform(0.4, 1.6) * (1.6 if rng.random() < 0.08 else 1)
    res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
    nhom.append((res["verts"], r))
bm.verts.index_update()
idx = [[v.index for v in vs] for vs, _ in nhom]
goc = [[v.co.copy() for v in vs] for vs, _ in nhom]
me = bpy.data.meshes.new("Hat")
bm.to_mesh(me)
bm.free()
ca = me.color_attributes.new("Mau", "FLOAT_COLOR", "POINT")
cols = [0.0] * (len(me.vertices) * 4)
for i, vs in enumerate(idx):
    t = rng.random()
    c = [c1[j] * (1 - t) + c2[j] * t for j in range(3)]
    b = rng.uniform(0.5, 1.6) * float(D.get("sang", 1))
    for v in vs:
        cols[4 * v:4 * v + 4] = (c[0] * b, c[1] * b, c[2] * b, 1)
ca.data.foreach_set("color", cols)
ob = bpy.data.objects.new("Hat", me)
s.collection.objects.link(ob)

m = bpy.data.materials.new("SangHat")
m.use_nodes = True
nt = m.node_tree
for x in list(nt.nodes):
    if x.type != "OUTPUT_MATERIAL":
        nt.nodes.remove(x)
em = nt.nodes.new("ShaderNodeEmission")
at = nt.nodes.new("ShaderNodeAttribute")
at.attribute_name = "Mau"
em.inputs["Strength"].default_value = 2.2
nt.links.new(at.outputs["Color"], em.inputs["Color"])
nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs[0])
me.materials.append(m)

# quỹ đạo từng hạt
P = []
for i in range(n):
    y = rng.uniform(-6, 9)  # chiều sâu (âm = gần máy quay)
    sc = (DIST + y) / DIST  # khung nhìn rộng ra theo chiều sâu
    if kieu == "bung":
        px, py = D.get("tam", [540, 800])
        o = Vector(((px - J["w"] / 2) / J["w"] * vis_w, 0, (J["h"] / 2 - py) / J["h"] * vis_h))
        d = Vector((rng.gauss(0, 1), rng.gauss(0, 1) * 0.8, rng.gauss(0, 1))).normalized()
        P.append(("bung", o, d * rng.uniform(2, 9), rng.uniform(0.8, 2.4)))
    else:
        x = rng.uniform(-0.65, 0.65) * vis_w * sc
        z = rng.uniform(-0.55, 0.55) * vis_h * sc
        tocdo = rng.uniform(0.15, 0.55) * (1 if kieu == "roi" else -1.4)
        P.append((kieu, Vector((x, y, z)), tocdo, rng.uniform(0, 6.28), rng.uniform(0.3, 1.1), vis_h * sc * 1.15))
luc = float(D.get("luc", 0.2))
nhap = [rng.uniform(1.5, 5) for _ in range(n)]  # tốc độ lấp lánh


def cap_nhat(scene, *_):
    t = (scene.frame_current + scene.frame_current_final % 1 - 1) / fps
    co_ = [0.0] * (len(me.vertices) * 3)
    for i, p in enumerate(P):
        if p[0] == "bung":
            _, o, v, song = p
            tau = max(0.0, t - luc)
            di = (1 - math.exp(-2.2 * tau)) / 2.2
            c = o + v * di + Vector((0, 0, -0.9 * tau * tau))
            k = max(0.0, 1 - tau / song) if tau > 0 else 0.0
        else:
            _, o, tocdo, pha, xoay, cao = p
            z = o.z - tocdo * t
            z = (z + cao / 2) % cao - cao / 2  # quay vòng liền mạch
            c = Vector((o.x + math.sin(t * xoay + pha) * 0.25, o.y, z))
            k = 1.0
        k *= 0.65 + 0.35 * math.sin(t * nhap[i] * 3.0 + i)  # lấp lánh
        for vi, g in zip(idx[i], goc[i]):
            q = c + g * k  # khối 20 mặt tạo quanh gốc toạ độ
            co_[3 * vi:3 * vi + 3] = (q.x, q.y, q.z)
    me.vertices.foreach_set("co", co_)
    me.update()


bpy.app.handlers.frame_change_pre.append(cap_nhat)
phat_sang(s, muc=0.45, nguong=0.6, co=5, giu_alpha=False, san_den=0.035)
xuat(J)
