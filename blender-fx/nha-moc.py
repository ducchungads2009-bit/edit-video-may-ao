"""NHÀ MỌC LÊN — mô hình nhà 3D tự lắp ráp: nền, từng tầng rơi xuống nảy nhẹ, cửa sổ bật sáng, mái úp, cây mọc;
máy quay lượn quanh. Hợp video BĐS (giới thiệu căn nhà / dự án, "xây xong trong 1 nốt nhạc").

data:
  tang     số tầng 1–5 (mặc định 2)
  mau      màu mái / điểm nhấn (mặc định "#C0583A" ngói đỏ; "#2F3A45" mái xám hiện đại)
  tuong    màu tường (mặc định "#F3EFE7")
  kieu     mai-ngoi (mái dốc) | mai-bang (mái bằng hiện đại, có lan can kính)   (mặc định mai-ngoi)
  dem      true = cửa sổ sáng đèn vàng ấm (mặc định false)
  cay      số cây quanh nhà 0–4 (mặc định 2)
  y        tâm mô hình theo khung 1080×1920 px (mặc định 1080)
  rong     mô hình rộng bao nhiêu phần khung (mặc định 0.8)
  xong     giây lắp xong (mặc định 70% thời lượng) — phần còn lại máy quay tiếp tục lượn
  xoay     độ máy quay lượn quanh (mặc định 40)
  de       độ đậm đế tròn dưới nhà 0–1 (mặc định 0.35; 0 = bỏ đế)
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _chung import *

J = job()
D = J.get("data", {})
s = scene_moi(J)
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
bpy.data.worlds[0].node_tree.nodes["Background"].inputs[1].default_value = float(D.get("sangMoiTruong", 0.7))
fps, N = J["fps"], J["frames"]
dur = N / fps
rng = random.Random(J.get("seed", 7))
tang = max(1, min(5, int(D.get("tang", 2))))
mai_bang = D.get("kieu", "mai-ngoi") == "mai-bang"
dem = bool(D.get("dem", False))

M_TUONG = vat_lieu("Tuong", D.get("tuong", "#F3EFE7"), nham=0.7)
M_MAI = vat_lieu("Mai", D.get("mau", "#C0583A"), nham=0.55)
M_KINH = vat_lieu("Kinh", "#9CC9E8", nham=0.05, phat_sang=2.5 if dem else 0.0, sang_mau="#FFD38A")
M_GO = vat_lieu("Go", "#7A5236", nham=0.6)
M_CAY = vat_lieu("La", "#4E8C5A", nham=0.8)
M_THAN = vat_lieu("Than", "#6B4A33", nham=0.8)
M_NEN = vat_lieu("Nen", "#E9E6E0", nham=0.9)

goc = bpy.data.objects.new("MoHinh", None)
s.collection.objects.link(goc)
PARTS = []  # (obj, kiểu hiện, thứ tự)


def hop(ten, kt, vt, mat, cha=goc):
    bpy.ops.mesh.primitive_cube_add(size=1, location=vt)
    o = bpy.context.object
    o.name = ten
    o.scale = kt
    bpy.ops.object.transform_apply(scale=True)
    bv = o.modifiers.new("Bo", "BEVEL")
    bv.width, bv.segments = min(kt) * 0.08 if min(kt) > 0.05 else 0.004, 2
    o.data.materials.append(mat)
    o.parent = cha
    return o


R, S_ = 3.4, 2.6  # rộng, sâu
H = 1.25           # cao 1 tầng
nen = hop("Nen", (R + 0.9, S_ + 0.9, 0.18), (0, 0, 0.09), M_NEN)
PARTS.append((nen, "no", 0))
for i in range(tang):
    z = 0.18 + i * H
    lui = 0.12 * (i % 2)  # tầng xen kẽ lùi nhẹ cho có khối
    t = hop(f"Tang{i}", (R - lui, S_ - lui, H - 0.06), (0, 0, z + H / 2), M_TUONG)
    PARTS.append((t, "roi", 1 + i * 2))
    # cửa sổ mặt trước (−Y) + hông (+X)
    so = 3 if i else 2
    ws = []
    for k in range(so):
        x = (k - (so - 1) / 2) * (R / so)
        if i == 0 and k == so - 1:
            ws.append(hop(f"Cua{i}", (0.55, 0.06, 0.95), (x, -(S_ - lui) / 2 - 0.02, z + 0.5), M_GO))
        else:
            ws.append(hop(f"So{i}{k}", (R / so * 0.62, 0.06, 0.62), (x, -(S_ - lui) / 2 - 0.02, z + H * 0.55), M_KINH))
    ws.append(hop(f"SoHong{i}", (0.06, S_ * 0.45, 0.6), ((R - lui) / 2 + 0.02, 0, z + H * 0.55), M_KINH))
    for w in ws:
        PARTS.append((w, "bat", 2 + i * 2))
    if i:  # ban công / gờ sàn
        PARTS.append((hop(f"Go{i}", (R + 0.12, S_ + 0.12, 0.07), (0, 0, z), M_MAI if mai_bang else M_TUONG), "bat", 1 + i * 2))
zt = 0.18 + tang * H
if mai_bang:
    PARTS.append((hop("MaiBang", (R + 0.3, S_ + 0.3, 0.14), (0, 0, zt + 0.07), M_MAI), "roi", 2 * tang + 1))
    PARTS.append((hop("LanCan", (R, 0.04, 0.4), (0, -S_ / 2, zt + 0.34), M_KINH), "bat", 2 * tang + 2))
else:
    bm = bmesh.new()
    w2, d2, h2 = (R + 0.45) / 2, (S_ + 0.5) / 2, 1.2
    vs = [bm.verts.new(p) for p in ((-w2, -d2, 0), (w2, -d2, 0), (0, -d2, h2), (-w2, d2, 0), (w2, d2, 0), (0, d2, h2))]
    for f in ((0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (0, 2, 5, 3)):
        bm.faces.new([vs[i] for i in f])
    me = bpy.data.meshes.new("Mai")
    bm.to_mesh(me)
    bm.free()
    mai = bpy.data.objects.new("Mai", me)
    s.collection.objects.link(mai)
    mai.location = (0, 0, zt)
    mai.parent = goc
    me.materials.append(M_MAI)
    so_ = mai.modifiers.new("Day", "SOLIDIFY")
    so_.thickness = 0.08
    PARTS.append((mai, "roi", 2 * tang + 1))

for c in range(int(D.get("cay", 2))):
    x = (R / 2 + 0.75) * (1 if c % 2 else -1)
    y = -S_ / 2 + 0.3 + (c // 2) * 1.6
    hc = rng.uniform(1.4, 2.1)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.07, depth=hc * 0.4, location=(x, y, 0.18 + hc * 0.2))
    th = bpy.context.object
    th.data.materials.append(M_THAN)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=hc * 0.32, location=(0, 0, hc * 0.35))
    la = bpy.context.object
    la.data.materials.append(M_CAY)
    la.parent = th
    bpy.ops.object.shade_smooth()
    th.parent = goc
    PARTS.append((th, "moc", 2 * tang + 2 + c * 0.5))

# đế tròn mờ dần ở mép (đặt mô hình như sa bàn)
bpy.ops.mesh.primitive_circle_add(vertices=64, radius=R * 1.25, fill_type="TRIFAN", location=(0, 0, 0.001))
de = bpy.context.object
de.parent = goc
md = bpy.data.materials.new("De")
md.use_nodes = True
nt = md.node_tree
b = nt.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.42, 0.41, 0.4, 1)
b.inputs["Roughness"].default_value = 0.95
gr = nt.nodes.new("ShaderNodeTexGradient")
gr.gradient_type = "SPHERICAL"
mp = nt.nodes.new("ShaderNodeMapping")
mp.inputs["Scale"].default_value = (1 / (R * 1.25),) * 3
tc = nt.nodes.new("ShaderNodeTexCoord")
nt.links.new(tc.outputs["Object"], mp.inputs[0])
nt.links.new(mp.outputs[0], gr.inputs[0])
cr = nt.nodes.new("ShaderNodeMapRange")
cr.inputs[1].default_value, cr.inputs[2].default_value = 0.0, 0.5
nt.links.new(gr.outputs[0], cr.inputs[0])
mu = nt.nodes.new("ShaderNodeMath")
mu.operation = "MULTIPLY"
mu.inputs[1].default_value = float(D.get("de", 0.35))  # độ đậm đế (0 = không đế)
nt.links.new(cr.outputs[0], mu.inputs[0])
nt.links.new(mu.outputs[0], b.inputs["Alpha"])
try:
    md.surface_render_method = "BLENDED"
except Exception:
    pass
de.data.materials.append(md)
PARTS.append((de, "no", 0))

# ---- ánh sáng
sun = bpy.data.lights.new("MatTroi", "SUN")
sun.energy, sun.angle = 2.6, math.radians(8)
so = bpy.data.objects.new("MatTroi", sun)
s.collection.objects.link(so)
so.rotation_euler = (math.radians(48), math.radians(-18), math.radians(-35))
den("AREA", (-6, -8, 5), 250, (0.95, 0.97, 1), 8)

# ---- máy quay: canh khung theo bề rộng mô hình
cao_mh = zt + (0.4 if mai_bang else 1.2)
bpy.context.view_layer.update()
DIST = 14.0
vis_h = DIST * 24 / 50
vis_w = vis_h * J["w"] / J["h"]
k = vis_w * float(D.get("rong", 0.8)) / (R * 1.75)
goc.scale = (k, k, k)
y_px = float(D.get("y", 1080))
zc = (J["h"] / 2 - y_px) / J["h"] * vis_h
goc.location = (0, 0, zc - cao_mh * k * 0.45)
cam, tgt = camera((0, -DIST, 0), (0, 0, zc), 50)
cam.constraints.clear()
xoay = math.radians(float(D.get("xoay", 40)))
truc = bpy.data.objects.new("Truc", None)
s.collection.objects.link(truc)
truc.location = (0, 0, zc)
cam.parent = truc
cam.location = (0, -DIST, DIST * 0.42)
cam.rotation_euler = (math.radians(90 - math.degrees(math.atan2(DIST * 0.42, DIST))), 0, 0)
key(truc, "rotation_euler", 1, (0, 0, -xoay * 0.6))
key(truc, "rotation_euler", N, (0, 0, xoay * 0.4))
for fc in truc.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = "SINE"
        kp.easing = "EASE_IN_OUT"

# ---- lắp ráp theo thứ tự
xong = float(D.get("xong", dur * 0.7))
mx = max(p[2] for p in PARTS) or 1
buoc = (xong - 0.45) / mx
for o, kieu, th in PARTS:
    f0 = giay(J, 0.05 + th * buoc)
    f1 = f0 + round(fps * (0.45 if kieu == "roi" else 0.35))
    sc = o.scale.copy()
    if kieu == "roi":
        lc = o.location.copy()
        key(o, "location", 1, lc + Vector((0, 0, 7)))
        key(o, "location", f0, lc + Vector((0, 0, 7)))
        key(o, "location", f1, lc)
        fcs = [fc for fc in o.animation_data.action.fcurves if fc.data_path == "location"]
        for fc in fcs:
            for kp in fc.keyframe_points:
                if int(kp.co[0]) == f1:
                    pass
            fc.keyframe_points[-2].interpolation = "BOUNCE"
            fc.keyframe_points[-2].easing = "EASE_OUT"
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=f0 - 1)
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=f0)
    else:
        key(o, "scale", 1, (sc.x * 0.001, sc.y * 0.001, sc.z * 0.001))
        key(o, "scale", f0, (sc.x * 0.001, sc.y * 0.001, sc.z * 0.001))
        key(o, "scale", f1, sc)
        for fc in o.animation_data.action.fcurves:
            if fc.data_path == "scale":
                fc.keyframe_points[-2].interpolation = "BACK"
                fc.keyframe_points[-2].easing = "EASE_OUT"

if dem:
    phat_sang(s, muc=0.5, nguong=0.95, co=5)
xuat(J)
