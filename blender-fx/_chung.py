"""Phần dùng chung cho mọi hiệu ứng Blender của Nhamoi AI Edit.

Mỗi hiệu ứng là 1 file blender-fx/<ten>.py, chạy bằng:
    blender -b --factory-startup -P blender-fx/<ten>.py -- <job.json>
job.json do scripts/blender_fx.py ghi: {fx, out, w, h, fps, frames, samples, scale, data, font, frames_only, fmt, screen}
Hiệu ứng chỉ cần: J = job(); scene_moi(J); ...dựng cảnh...; xuat(J)
"""
import bpy, sys, json, math, os, random

DONG_TRAI = "\u0000"


def job():
    argv = sys.argv[sys.argv.index("--") + 1:]
    with open(argv[0], encoding="utf-8") as f:
        J = json.load(f)
    random.seed(J.get("seed", 7))
    return J


def giay(J, s):
    """giây -> số khung (khung đầu = 1)"""
    return 1 + round(float(s) * J["fps"])


def scene_moi(J, nen_den=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE_NEXT"
    s.render.resolution_x, s.render.resolution_y = int(J["w"]), int(J["h"])
    s.render.resolution_percentage = int(J.get("scale", 100))
    s.render.fps = int(J["fps"])
    s.frame_start, s.frame_end = 1, int(J["frames"])
    s.render.film_transparent = not nen_den
    s.eevee.taa_render_samples = int(J.get("samples", 32))
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    s.render.use_motion_blur = bool(J.get("motion_blur", True))
    s.render.motion_blur_shutter = 0.5
    # thế giới: ảnh môi trường có sẵn trong Blender (để kim loại có gì phản chiếu), nền vẫn trong suốt
    w = bpy.data.worlds.new("TheGioi")
    s.world = w
    w.use_nodes = True
    nt = w.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    hdr = J.get("data", {}).get("moiTruong", "city")
    p = os.path.join(bpy.utils.system_resource("DATAFILES", path="studiolights/world"), f"{hdr}.exr")
    if os.path.exists(p):
        env.image = bpy.data.images.load(p)
        nt.links.new(env.outputs[0], nt.nodes["Background"].inputs[0])
    nt.nodes["Background"].inputs[1].default_value = float(J.get("data", {}).get("sangMoiTruong", 1.0))
    if nen_den:  # chế độ "screen": nền đen tuyệt đối, chỉ giữ ánh sáng của vật
        lp = nt.nodes.new("ShaderNodeLightPath")
        mix = nt.nodes.new("ShaderNodeMixShader")
        blk = nt.nodes.new("ShaderNodeBackground")
        blk.inputs[0].default_value = (0, 0, 0, 1)
        out = nt.nodes["World Output"]
        nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
        nt.links.new(nt.nodes["Background"].outputs[0], mix.inputs[1])
        nt.links.new(blk.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
    return s


def camera(loc=(0, -12, 0), nhin=(0, 0, 0), lens=50, dof=None):
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    cam.location = loc
    cam.data.lens = lens
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 24
    tgt = bpy.data.objects.new("Nhin", None)
    bpy.context.scene.collection.objects.link(tgt)
    tgt.location = nhin
    c = cam.constraints.new("TRACK_TO")
    c.target = tgt
    c.track_axis, c.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
    if dof:
        cam.data.dof.use_dof = True
        cam.data.dof.focus_object = tgt
        cam.data.dof.aperture_fstop = dof
    return cam, tgt


def den(kieu="AREA", loc=(0, -6, 6), nang=800, mau=(1, 1, 1), co=6):
    l = bpy.data.lights.new("Den", kieu)
    l.energy, l.color = nang, mau
    if kieu == "AREA":
        l.size = co
    o = bpy.data.objects.new("Den", l)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    c = o.constraints.new("TRACK_TO")
    t = bpy.data.objects.new("DenNhin", None)
    bpy.context.scene.collection.objects.link(t)
    c.target = t
    c.track_axis, c.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
    return o


def hex_rgb(h):
    h = str(h).lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4  # sRGB -> tuyến tính
    return (f(r), f(g), f(b), 1.0)


KIM_LOAI = {  # màu nền tuyến tính, độ nhám
    "vang": ("#E8B04A", 0.22), "vang-hong": ("#E9A98B", 0.24), "bac": ("#D9DDE2", 0.18),
    "chrome": ("#F2F4F7", 0.06), "champagne": ("#EBD9B4", 0.16), "vang-nhat": ("#F0CF86", 0.14), "ngoc-trai": ("#F4EEE6", 0.3), "dong": ("#C97A44", 0.28), "den-bong": ("#1A1C20", 0.12),
}


def vat_lieu(ten, mau="vang", kim_loai=None, nham=None, phat_sang=0.0, sang_mau=None, alpha=1.0):
    m = bpy.data.materials.new(ten)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    if mau in KIM_LOAI:
        hx, r = KIM_LOAI[mau]
        b.inputs["Base Color"].default_value = hex_rgb(hx)
        b.inputs["Metallic"].default_value = 1.0 if kim_loai is None else kim_loai
        b.inputs["Roughness"].default_value = r if nham is None else nham
    else:
        b.inputs["Base Color"].default_value = hex_rgb(mau)
        b.inputs["Metallic"].default_value = 0.0 if kim_loai is None else kim_loai
        b.inputs["Roughness"].default_value = 0.45 if nham is None else nham
    if phat_sang:
        b.inputs["Emission Color"].default_value = hex_rgb(sang_mau or (mau if mau not in KIM_LOAI else KIM_LOAI[mau][0]))
        b.inputs["Emission Strength"].default_value = phat_sang
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
    return m


def font(J):
    p = J.get("font")
    if p and os.path.exists(p):
        return bpy.data.fonts.load(p)
    return None  # font mặc định của Blender (KHÔNG đủ dấu tiếng Việt) — blender_fx.py luôn đưa font


def phat_sang(s, muc=0.6, nguong=0.8, co=6, giu_alpha=True, san_den=0.0):
    """lớp sáng loá (bloom) bằng compositor; giu_alpha: quầng sáng cũng có alpha để đè lên video"""
    s.use_nodes = True
    nt = s.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    rl = nt.nodes.new("CompositorNodeRLayers")
    g = nt.nodes.new("CompositorNodeGlare")
    g.glare_type = "BLOOM"
    for k, v in (("threshold", nguong), ("mix", 0.0), ("size", co), ("quality", "HIGH")):
        try:
            setattr(g, k, v)
        except Exception:
            pass
    for nm, v in (("Threshold", nguong), ("Strength", muc), ("Size", co / 9)):
        if nm in g.inputs:
            g.inputs[nm].default_value = v
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], g.inputs["Image"])
    if not giu_alpha:
        src = g.outputs["Image"]
        if san_den:  # chế độ screen: kéo nền về đen tuyệt đối (quầng mờ lan rộng không làm sáng cả video)
            sub = nt.nodes.new("CompositorNodeMixRGB")
            sub.blend_type = "SUBTRACT"
            sub.inputs[0].default_value = 1.0
            sub.inputs[2].default_value = (san_den, san_den, san_den, 1)
            sub.use_clamp = True
            nt.links.new(src, sub.inputs[1])
            src = sub.outputs[0]
        nt.links.new(src, comp.inputs["Image"])
        return
    # alpha mới = max(alpha cũ, độ sáng quầng) — ảnh vẫn là premultiplied nên màu giữ nguyên khi đè
    sep = nt.nodes.new("CompositorNodeSeparateColor")
    nt.links.new(g.outputs["Image"], sep.inputs[0])
    m1 = nt.nodes.new("CompositorNodeMath"); m1.operation = "MAXIMUM"
    m2 = nt.nodes.new("CompositorNodeMath"); m2.operation = "MAXIMUM"
    m3 = nt.nodes.new("CompositorNodeMath"); m3.operation = "MAXIMUM"; m3.use_clamp = True
    nt.links.new(sep.outputs[0], m1.inputs[0]); nt.links.new(sep.outputs[1], m1.inputs[1])
    nt.links.new(m1.outputs[0], m2.inputs[0]); nt.links.new(sep.outputs[2], m2.inputs[1])
    nt.links.new(m2.outputs[0], m3.inputs[0]); nt.links.new(rl.outputs["Alpha"], m3.inputs[1])
    sa = nt.nodes.new("CompositorNodeSetAlpha")
    sa.mode = "REPLACE_ALPHA"
    nt.links.new(g.outputs["Image"], sa.inputs["Image"])
    nt.links.new(m3.outputs[0], sa.inputs["Alpha"])
    nt.links.new(sa.outputs[0], comp.inputs["Image"])


def ease(x, kieu="out"):
    x = max(0.0, min(1.0, x))
    if kieu == "out":
        return 1 - (1 - x) ** 3
    if kieu == "in":
        return x ** 3
    if kieu == "back":  # vượt rồi về
        c = 1.70158
        return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
    return 3 * x * x - 2 * x ** 3


def key(o, prop, frame, val, interp="BEZIER"):
    setattr(o, prop, val)
    o.keyframe_insert(prop, frame=frame)
    if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                if int(kp.co[0]) == int(frame):
                    kp.interpolation = interp


def xuat(J):
    s = bpy.context.scene
    out = J["out"]
    os.makedirs(out, exist_ok=True)
    fmt = J.get("fmt", "WEBP")
    s.render.image_settings.file_format = fmt
    s.render.image_settings.color_mode = "RGB" if J.get("screen") else "RGBA"
    if fmt == "WEBP":
        s.render.image_settings.quality = int(J.get("quality", 90))
    else:
        s.render.image_settings.compression = 15
    ext = {"WEBP": "webp", "PNG": "png", "JPEG": "jpg"}.get(fmt, "png")
    only = J.get("frames_only")
    ds = only if only else range(s.frame_start, s.frame_end + 1)
    for f in ds:
        s.frame_set(int(f))
        s.render.filepath = os.path.join(out, f"{int(f):04d}.{ext}")
        bpy.ops.render.render(write_still=True)
        print(f"KHUNG {int(f)}/{s.frame_end}", flush=True)
    print("XONG", flush=True)
