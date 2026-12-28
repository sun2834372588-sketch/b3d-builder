"""blender-3d-builder 公共建模库（被 build_*.py 在 Blender 的 execute_code 里 import）

用法（build_*.py 开头）：
    import sys
    sys.path.insert(0, r"<技能目录>/scripts")
    import b3d_lib as B

    B.reset()
    m = B.material("Red", B.srgb("d8262c"), rough=0.45)
    B.box("Wall", (0, 0, 0.5), (2, 1.5, 1), m, bevel=0.05)
    B.progress(1, 3, "墙体")
    B.studio_lights((0, 0, 0.6), scale=1.0)
    B.frame_scene()                      # 自动按场景包围盒取景
    B.finish("my_scene", r"C:\\path\\to\\my-model-demo", views="three")

要点
- 场景脚本只写「部件 + 参数」，目标 ≤ 150 行（防单次输出触顶）
- finish() 自动：写状态页（渲染→导出→交付）→ 存 .blend → 渲染 PNG → 导出 GLB → 生成 vN 版本图
  → 清 .blend1 → 打包 zip →（可选）多视角图 → 打印 BUILD_SUMMARY
- 状态页文件：~/.blender-3d-builder/status.json（与 scripts/status_page.py 共用）
"""
import bpy
import bmesh
import contextlib
import json
import math
import sys as _sys
_sys.dont_write_bytecode = True  # 不写 __pycache__（桌面端会把新增 .pyc 当本地修改）
import os
import shutil
import time
import zipfile
from mathutils import Vector, Matrix

STATUS_FILE = os.path.join(os.path.expanduser("~"), ".blender-3d-builder", "status.json")
_STATUS_ENABLED = {"on": True}


def set_status_enabled(flag):
    """False = 本次调用不写 status.json（冒烟测试/演示用，避免覆盖用户当前任务）"""
    _STATUS_ENABLED["on"] = bool(flag)
    return _STATUS_ENABLED["on"]


# --------------------------------------------------------------------------- status bridge
def _read_status():
    try:
        with open(STATUS_FILE, "r", encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


_SNAP_KEYS = ("state", "stage", "total", "label", "detail", "name", "startedAt", "updated",
              "elapsed", "sub", "summary", "review", "outDir", "owner")


def _write_status(d):
    try:
        # 多会话（status_page st-1.2）：同步刷新本会话在 tasks 注册表里的快照 → 别的会话 reset 后本会话任务还能顶回「当前任务」
        if isinstance(d, dict) and d.get("owner"):
            try:
                tasks = dict(d.get("tasks") or {})
                snap = {k: d.get(k) for k in _SNAP_KEYS if k in d}
                snap["log"] = list(d.get("log") or [])
                tasks[d["owner"]] = snap
                d["tasks"] = tasks
            except Exception:  # noqa: BLE001
                pass
        os.makedirs(os.path.dirname(STATUS_FILE), exist_ok=True)
        tmp = STATUS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(d, fh, ensure_ascii=False)
        os.replace(tmp, STATUS_FILE)
    except Exception as e:  # noqa: BLE001
        print("status write skipped:", e)


def status(stage=None, state=None, label=None, detail=None, name=None, log=None, sub="__keep__", summary=None):
    """从 Blender 内部写状态页（与 status_page.py set 同一份 status.json）"""
    if not _STATUS_ENABLED["on"]:
        return {}
    d = _read_status()
    d.setdefault("total", 6)
    d.setdefault("log", [])
    d.setdefault("state", "idle")
    if name is not None:
        d["name"] = name
    if stage is not None:
        d["stage"] = stage
    if state is not None:
        d["state"] = state
        if state == "running" and not d.get("startedAt"):
            d["startedAt"] = time.time()
        if state in ("done", "error") and d.get("startedAt"):
            d["elapsed"] = round(time.time() - d["startedAt"], 1)
    if label is not None:
        d["label"] = label
    if detail is not None:
        d["detail"] = detail
    if sub != "__keep__":
        d["sub"] = sub or None
    if summary is not None:
        d["summary"] = summary
    if log:
        d["log"].append({"t": time.strftime("%H:%M:%S"), "text": log})
        d["log"] = d["log"][-14:]
    d["updated"] = time.time()
    _write_status(d)
    return d


def progress(done, total, text=""):
    """单次 execute_code 内的细粒度进度：状态页显示「3 / 10 · 贴窗格」"""
    if not _STATUS_ENABLED["on"]:
        return {}
    d = _read_status()
    d["sub"] = {"done": int(done), "total": int(total), "text": text}
    d["updated"] = time.time()
    _write_status(d)
    return d


_AUTO = {"label": "", "count": 0, "total": 0, "every": 1}


def _tick():
    """几何创建函数末尾自动调用：在 B.stage(...) 上下文里时，按对象数自动写细进度"""
    if not _AUTO["label"]:
        return
    _AUTO["count"] += 1
    if _AUTO["count"] % max(1, _AUTO["every"]) == 0:
        _push_auto()


def _push_auto(force=False):
    if not _AUTO["label"] or not _STATUS_ENABLED["on"]:
        return
    n, tot, lab = _AUTO["count"], _AUTO["total"], _AUTO["label"]
    sub = {"done": n, "total": tot, "text": lab} if tot else {"done": n, "total": 0, "text": "%s × %d" % (lab, n)}
    try:
        d = _read_status()
        d["sub"] = sub
        d["updated"] = time.time()
        _write_status(d)
    except Exception:  # noqa: BLE001
        pass


@contextlib.contextmanager
def stage(label, total=None, every=1):
    """细进度自动化：B.stage("墙体", total=8) 期间，每建 every 个对象自动写一次状态页细进度（不用手动 B.progress）。
        with B.stage("底座", total=4): B.box(...); B.cyl(...); ...
        with B.stage("装饰"): ...        # total 未知 → 状态页显示「细进度 · 装饰 × N」
    """
    prev = dict(_AUTO)
    _AUTO.update({"label": str(label), "count": 0, "total": int(total or 0), "every": max(1, int(every or 1))})
    try:
        yield
    finally:
        _push_auto(force=True)
        _AUTO.update(prev)


# --------------------------------------------------------------------------- basics
def srgb(h):
    """#rrggbb → 线性 RGB 元组"""
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def reset():
    """清空当前场景：删掉全部对象 + 清孤儿数据。勿用 read_homefile（会让 bpy.context 失效）。"""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    try:
        bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    except Exception as e:  # noqa: BLE001
        print("orphans_purge:", e)
    return bpy.context.scene


def _select_only(o):
    for ob in bpy.context.view_layer.objects:
        ob.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def finish_obj(o, mat, bevel=0.0, segs=3, smooth=True, angle=40):
    if mat is not None:
        o.data.materials.append(mat)
    if bevel > 0:
        b = o.modifiers.new("Bevel", 'BEVEL')
        b.width = bevel
        b.segments = segs
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
        _select_only(o)
        try:
            bpy.ops.object.shade_auto_smooth(angle=math.radians(angle))
        except Exception as e:  # noqa: BLE001
            print("auto smooth skipped:", e)
    _tick()
    return o


# --------------------------------------------------------------------------- geometry
def box(name, center, size, mat, bevel=0.02, segs=3, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish_obj(o, mat, min(bevel, min(size) * 0.45), segs)


def sphere(name, center, scale, mat, seg=32, ring=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=1.0, location=center)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    return finish_obj(o, mat, 0.0)


def cyl(name, center, radius, depth, mat, rot=(0, 0, 0), bevel=0.0, segs=2, vertices=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=center, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    return finish_obj(o, mat, bevel, segs)


def cone(name, center, r1, r2, depth, mat, rot=(0, 0, 0), scale=(1, 1, 1), bevel=0.0, segs=3, vertices=48):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=r1, radius2=r2, depth=depth, location=center, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    if tuple(scale) != (1, 1, 1):
        o.scale = scale
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish_obj(o, mat, bevel, segs)


def torus(name, center, major, minor, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(location=center, rotation=rot, major_radius=major, minor_radius=minor,
                                     major_segments=48, minor_segments=16)
    o = bpy.context.active_object
    o.name = name
    return finish_obj(o, mat, 0.0)


def limb(name, p1, p2, radius, mat, bevel=0.0, segs=2, vertices=20):
    p1, p2 = Vector(p1), Vector(p2)
    v = p2 - p1
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=v.length, location=(p1 + p2) / 2.0)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()
    return finish_obj(o, mat, bevel, segs)


def tube(name, pts, mat, bevel_res=8, res_u=24):
    """pts = [(x, y, z, r), ...] 贝塞尔变细圆管"""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = 1.0
    cu.bevel_resolution = bevel_res
    cu.resolution_u = res_u
    cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(pts) - 1)
    for i, (x, y, z, r) in enumerate(pts):
        bp = sp.bezier_points[i]
        bp.co = (x, y, z)
        bp.handle_left_type = 'AUTO'
        bp.handle_right_type = 'AUTO'
        bp.radius = r
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    _select_only(ob)
    bpy.ops.object.convert(target='MESH')
    ob = bpy.context.view_layer.objects.active or ob
    for p in ob.data.polygons:
        p.use_smooth = True
    try:
        bpy.ops.object.shade_auto_smooth(angle=math.radians(60))
    except Exception:  # noqa: BLE001
        pass
    _tick()
    return ob


def loft(name, rings, mat, cap_top=False, cap_bottom=False, angle=50):
    """rings = [[Vector, ...], ...] 每环点数相同；放样成曲面（糖霜滴落、波浪裙边、屋顶收分等）"""
    bm = bmesh.new()
    vr = [[bm.verts.new(v) for v in ring] for ring in rings]
    n = len(rings[0])
    for a, b in zip(vr[:-1], vr[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))

    def fan(ring, flip):
        c = Vector((0, 0, 0))
        for v in ring:
            c += v.co
        c /= len(ring)
        cv = bm.verts.new(c)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((ring[j], ring[i], cv) if flip else (ring[i], ring[j], cv))

    if cap_top:
        fan(vr[0], False)
    if cap_bottom:
        fan(vr[-1], True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    _select_only(o)
    try:
        bpy.ops.object.shade_auto_smooth(angle=math.radians(angle))
    except Exception:  # noqa: BLE001
        pass
    _tick()
    return o


def prism(name, pts_xz, y0, y1, mat, bevel=0.0, segs=2):
    """沿 Y 拉伸的 XZ 多边形（山墙三角形等）"""
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in pts_xz]
    b = [bm.verts.new((x, y1, z)) for x, z in pts_xz]
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    _select_only(o)
    try:
        bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    except Exception:  # noqa: BLE001
        pass
    if bevel > 0:
        bm2 = o.modifiers.new("Bevel", 'BEVEL')
        bm2.width = bevel
        bm2.segments = segs
    _tick()
    return o


_CJK_FONTS = (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf",
              "/System/Library/Fonts/PingFang.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")


def text(name, body, center, size=0.2, mat=None, extrude=0.02, rot=(math.pi / 2, 0, 0), align='CENTER', font_path=None):
    """立体文字。含中文时自动加载系统 CJK 字体（Windows msyh / simhei；也可传 font_path 指定）"""
    bpy.ops.object.text_add(location=center, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.body = body
    o.data.size = size
    o.data.extrude = extrude
    o.data.align_x = align
    if font_path is None and any(ord(ch) > 127 for ch in body):
        for cand in _CJK_FONTS:
            if os.path.isfile(cand):
                font_path = cand
                break
    if font_path:
        try:
            o.data.font = bpy.data.fonts.load(font_path)
        except Exception as e:  # noqa: BLE001
            print("text font load skipped:", e)
    _select_only(o)
    bpy.ops.object.convert(target='MESH')
    o = bpy.context.view_layer.objects.active or o
    if mat is not None:
        o.data.materials.append(mat)
    _tick()
    return o


def place_group(objs, origin, yaw_deg=0.0):
    """局部坐标建组 → 整体平移 + 绕 Z 偏航（用 matrix_basis，新对象刚建好也可靠）"""
    M = Matrix.Translation(Vector(origin)) @ Matrix.Rotation(math.radians(yaw_deg), 4, 'Z')
    for o in objs:
        o.matrix_basis = M @ o.matrix_basis
    return objs


# --------------------------------------------------------------------------- arrays / layout
def around(n, radius=1.0, start_deg=0.0, cx=0.0, cy=0.0):
    """环形阵列位置：返回 [(x, y, angle), ...]（围绕 cx,cy）"""
    out = []
    for i in range(n):
        a = math.radians(start_deg) + 2 * math.pi * i / n
        out.append((cx + radius * math.cos(a), cy + radius * math.sin(a), a))
    return out


def grid(nx, ny, dx, dy, cx=0.0, cy=0.0):
    """窗格/排布阵列：返回 [(x, y), ...]（nx 列、ny 行，居中）"""
    out = []
    for i in range(nx):
        for j in range(ny):
            out.append((cx + (i - (nx - 1) / 2.0) * dx, cy + (j - (ny - 1) / 2.0) * dy))
    return out


# --------------------------------------------------------------------------- materials / scene
def material(name, color=None, rough=0.5, metal=0.0, emission=None, strength=0.0, sheen=None, bump=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'), None)
    if bsdf is None:
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        outn = next((n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'), None)
        if outn is not None:
            nt.links.new(bsdf.outputs[0], outn.inputs[0])
    if color is not None:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emission is not None:
        for key in ("Emission Color", "Emission"):
            if key in bsdf.inputs:
                bsdf.inputs[key].default_value = (*emission, 1.0)
                break
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = strength
    if sheen is not None and "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = sheen
    if bump is not None:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs["Scale"].default_value = bump[0]
        nz.inputs["Detail"].default_value = 3.0
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs["Strength"].default_value = bump[1]
        bp.inputs["Distance"].default_value = 0.004
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def image_material(name, img_path, rough=0.6, sheen=None):
    """把一张本地图片贴到材质 Base Color（UV 需要模型自带或用 box 投影不了——基本用于平面/盒面）"""
    mat = material(name, None, rough=rough, sheen=sheen)
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'), None)
    try:
        img = bpy.data.images.load(img_path)
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = img
        nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    except Exception as e:  # noqa: BLE001
        print("image_material:", e)
    return mat


def preset_materials():
    """常用材质预设字典：wood / wood_dark / snow / stone / gold / glow / glass / red / green / blue / white / black"""
    P = {}
    P['wood'] = material("preset_wood", srgb('c8853f'), rough=0.70, bump=(30, 0.10))
    P['wood_dark'] = material("preset_wood_dark", srgb('7a4a22'), rough=0.72, bump=(30, 0.10))
    P['snow'] = material("preset_snow", srgb('f6f8fb'), rough=0.60, sheen=0.35)
    P['stone'] = material("preset_stone", srgb('5b6272'), rough=0.85)
    P['gold'] = material("preset_gold", (0.83, 0.55, 0.13), rough=0.30, metal=1.0)
    P['glow'] = material("preset_glow", (0.85, 0.40, 0.05), rough=0.5, emission=(1.0, 0.42, 0.03), strength=1.30)
    P['glass'] = material("preset_glass", srgb('bfe4ff'), rough=0.08, sheen=0.2)
    P['red'] = material("preset_red", srgb('d8262c'), rough=0.45)
    P['green'] = material("preset_green", srgb('2e9437'), rough=0.60)
    P['blue'] = material("preset_blue", srgb('2f6fe4'), rough=0.50)
    P['white'] = material("preset_white", srgb('fafafa'), rough=0.55)
    P['black'] = material("preset_black", (0.015, 0.015, 0.018), rough=0.35)
    return P


def look_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()
    return obj


def area_light(name, loc, target, energy=800, size=2.5, color=(1.0, 1.0, 1.0)):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy = energy
    data.shape = 'SQUARE'
    data.size = size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    look_at(obj, target)
    return obj


def studio_lights(center=(0.0, 0.0, 0.6), scale=1.0, key=1400, fill=420, rim=900, world_color=(0.0045, 0.012, 0.052), world_strength=0.8):
    """三灯影棚 + 世界色（按主体中心/尺度自动摆位）；返回 [key, fill, rim]"""
    cx, cy, cz = center
    s = scale
    k = area_light("Light_Key", (cx + 1.9 * s, cy - 2.7 * s, cz + 3.1 * s), center, energy=key, size=2.2 * s, color=(1.0, 0.965, 0.91))
    f = area_light("Light_Fill", (cx - 2.6 * s, cy - 2.0 * s, cz + 1.3 * s), center, energy=fill, size=3.0 * s, color=(0.78, 0.86, 1.0))
    r = area_light("Light_Rim", (cx - 0.8 * s, cy + 2.8 * s, cz + 2.3 * s), center, energy=rim, size=2.2 * s, color=(0.62, 0.76, 1.0))
    world(world_color, world_strength)
    return [k, f, r]


def world(color=(0.0045, 0.012, 0.052), strength=0.8):
    scene = bpy.context.scene
    w = scene.world or bpy.data.worlds.new("World")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = next((n for n in nt.nodes if n.bl_idname == 'ShaderNodeBackground'), None)
    if bg is None:
        bg = nt.nodes.new('ShaderNodeBackground')
        out = next((n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputWorld'), None) or nt.nodes.new('ShaderNodeOutputWorld')
        nt.links.new(bg.outputs[0], out.inputs[0])
    bg.inputs['Color'].default_value = (*color, 1.0)
    bg.inputs['Strength'].default_value = strength
    return w


def camera(loc, target, lens=60.0):
    data = bpy.data.cameras.new("Cam")
    data.lens = lens
    cam = bpy.data.objects.new("Cam", data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = loc
    look_at(cam, target)
    bpy.context.scene.camera = cam
    return cam


def scene_bounds():
    """所有 mesh 的世界包围盒 → ((min), (max))"""
    mn = Vector((1e18, 1e18, 1e18))
    mx = Vector((-1e18, -1e18, -1e18))
    for o in bpy.context.scene.objects:
        if o.type != 'MESH':
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn.x, mn.y, mn.z = min(mn.x, w.x), min(mn.y, w.y), min(mn.z, w.z)
            mx.x, mx.y, mx.z = max(mx.x, w.x), max(mx.y, w.y), max(mx.z, w.z)
    if mn.x > 1e17:
        return Vector((-1, -1, 0)), Vector((1, 1, 1))
    return mn, mx


def camera_at(center, radius, az_deg=-28.0, el_deg=24.0, lens=55.0, fits=1.12):
    """按「中心 + 半径 + 方位角(0=正前方 -Y)/仰角」摆相机（无相机则新建）"""
    cam = bpy.context.scene.camera
    if cam is None:
        cam = camera((0, -5, 2), center, lens=lens)
    cam.data.lens = lens
    fov = 2.0 * math.atan(18.0 / lens)
    dist = radius / math.tan(fov / 2.0) * fits
    az, el = math.radians(az_deg), math.radians(el_deg)
    d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    cam.location = Vector(center) + d * dist
    look_at(cam, center)
    return cam


def frame_scene(az_deg=-28.0, el_deg=24.0, lens=55.0, fits=1.12, pad=0.0):
    """按当前场景包围盒自动取景：camera_at(bbox 中心, bbox 半径)"""
    mn, mx = scene_bounds()
    center = (mn + mx) / 2.0
    radius = (mx - mn).length / 2.0 + pad
    return camera_at(center, radius, az_deg=az_deg, el_deg=el_deg, lens=lens, fits=fits)


# --------------------------------------------------------------------------- spec driven
def apply_spec(spec):
    """规格表（dict 或 .json 路径）→ 对象列表。格式见 references/playbook.md「规格驱动」
    支持 type: box / sphere / cyl / cone / torus / limb / tube / prism / text；
    spec 可含 materials{...} / parts[...] / group{origin,yaw} / lights / camera / world
    """
    if isinstance(spec, str):
        with open(spec, "r", encoding="utf-8") as fh:
            spec = json.load(fh)
    mats = {}
    for k, v in (spec.get("materials") or {}).items():
        col = srgb(v["color"]) if isinstance(v.get("color"), str) else tuple(v["color"]) if v.get("color") else None
        em = srgb(v["emission"]) if isinstance(v.get("emission"), str) else tuple(v["emission"]) if v.get("emission") else None
        mats[k] = material(k, col, rough=v.get("rough", 0.5), metal=v.get("metal", 0.0), emission=em,
                           strength=v.get("strength", 0.0), sheen=v.get("sheen"), bump=v.get("bump"))
    objs = []
    for i, p in enumerate(spec.get("parts") or []):
        t = p.get("type", "box")
        nm = p.get("name", "%s_%d" % (t, i))
        m = mats.get(p.get("mat"))
        c = p.get("center", (0, 0, 0))
        if t == "box":
            o = box(nm, c, p.get("size", (1, 1, 1)), m, bevel=p.get("bevel", 0.02), segs=p.get("segs", 3), rot=p.get("rot", (0, 0, 0)))
        elif t == "sphere":
            s = p.get("scale", 0.5)
            o = sphere(nm, c, (s, s, s) if isinstance(s, (int, float)) else s, m, seg=p.get("seg", 32), ring=p.get("ring", 16))
        elif t == "cyl":
            o = cyl(nm, c, p.get("radius", 0.5), p.get("depth", 1.0), m, rot=p.get("rot", (0, 0, 0)),
                    bevel=p.get("bevel", 0.0), segs=p.get("segs", 2), vertices=p.get("vertices", 32))
        elif t == "cone":
            o = cone(nm, c, p.get("r1", 0.5), p.get("r2", 0.05), p.get("depth", 1.0), m, rot=p.get("rot", (0, 0, 0)),
                     scale=p.get("scale", (1, 1, 1)), bevel=p.get("bevel", 0.0), segs=p.get("segs", 3), vertices=p.get("vertices", 48))
        elif t == "torus":
            o = torus(nm, c, p.get("major", 0.5), p.get("minor", 0.05), m, rot=p.get("rot", (0, 0, 0)))
        elif t == "limb":
            o = limb(nm, p["p1"], p["p2"], p.get("radius", 0.02), m, vertices=p.get("vertices", 20))
        elif t == "tube":
            o = tube(nm, [tuple(x) for x in p["pts"]], m)
        elif t == "prism":
            o = prism(nm, [tuple(x) for x in p["pts"]], p.get("y0", -0.1), p.get("y1", 0.1), m, bevel=p.get("bevel", 0.0))
        elif t == "loft":
            rings = [[tuple(v) for v in ring] for ring in p.get("rings", [])]
            o = loft(nm, rings, m, cap_top=p.get("cap_top", False), cap_bottom=p.get("cap_bottom", False),
                     angle=p.get("angle", 50))
        elif t == "text":
            o = text(nm, p.get("text", "Hi"), c, size=p.get("size", 0.2), mat=m, extrude=p.get("extrude", 0.02),
                     rot=p.get("rot", (math.pi / 2, 0, 0)), font_path=p.get("font_path"))
        else:
            print("apply_spec: unknown type", t)
            continue
        objs.append(o)
    g = spec.get("group")
    if g and objs:
        place_group(objs, g.get("origin", (0, 0, 0)), g.get("yaw", 0.0))
    w = None
    if spec.get("world"):
        w = world(tuple(spec["world"].get("color", (0.0045, 0.012, 0.052))), spec["world"].get("strength", 0.8))
    if spec.get("lights") == "studio" or spec.get("lights") is None and spec.get("auto_studio"):
        mn, mx = scene_bounds()
        studio_lights(tuple((mn + mx) / 2.0), scale=max(0.3, (mx - mn).length / 2.0))
    elif isinstance(spec.get("lights"), list):
        for L in spec["lights"]:
            area_light(L.get("name", "Light"), tuple(L["loc"]), tuple(L.get("target", (0, 0, 0))), energy=L.get("energy", 800), size=L.get("size", 2.5), color=tuple(L.get("color", (1, 1, 1))))
    if spec.get("camera"):
        cam = spec["camera"]
        if "loc" in cam:
            camera(tuple(cam["loc"]), tuple(cam.get("target", (0, 0, 0))), lens=cam.get("lens", 55))
        else:
            frame_scene(az_deg=cam.get("az", -28), el_deg=cam.get("el", 24), lens=cam.get("lens", 55), fits=cam.get("fits", 1.12))
    return objs


# --------------------------------------------------------------------------- output
def _next_version(out_dir, name):
    n = 0
    try:
        for f in os.listdir(out_dir):
            if f.startswith(name + "_preview_v") and f.endswith(".png"):
                try:
                    n = max(n, int(f[len(name) + len("_preview_v"):-4]))
                except ValueError:
                    pass
    except Exception:  # noqa: BLE001
        pass
    return n + 1


def render_views(name, out_dir, views="three"):
    """多视角出图（按场景包围盒自动取景）。views: "three" → 左 3/4、侧视、俯视；或 [(tag, az, el), ...]"""
    scene = bpy.context.scene
    if views == "three":
        views = [("left34", -42, 20), ("side", 90, 12), ("top", 0, 62)]
    old_cam = scene.camera
    old_path = scene.render.filepath
    mn, mx = scene_bounds()
    center = (mn + mx) / 2.0
    # 取景半径用水平最大跨度，避免侧视被裁
    radius = max((mx - mn).x, (mx - mn).y, (mx - mn).z) * 0.62
    outs = []
    for tag, az, el in views:
        cam = camera_at(center, radius, az_deg=az, el_deg=el, lens=50.0, fits=1.08)
        p = os.path.join(out_dir, "%s_view_%s.png" % (name, tag))
        scene.render.filepath = p
        try:
            bpy.ops.render.render(write_still=True)
            if os.path.isfile(p):
                outs.append(p)
        except Exception as e:  # noqa: BLE001
            print("view render skipped:", tag, e)
        if old_cam is not None and cam is not old_cam:
            bpy.data.objects.remove(cam, do_unlink=True)
    scene.camera = old_cam
    scene.render.filepath = old_path
    return outs


def finish(name, out_dir, res=(1200, 1200), samples=64, exposure=0.0, glb=True,
           version=True, package=True, views=None, update_status=True):
    """存 .blend → 渲染 _preview.png → 导出 .glb → 版本图 vN → 清 .blend1 → 打包 zip →（可选）多视角 → BUILD_SUMMARY
    并且：把「渲染预览 → 导出 GLB → 交付 · 完成」自动写进状态页（status.json），附 BUILD_SUMMARY 摘要。"""
    scene = bpy.context.scene
    if views is None:
        views = os.getenv("B3D_VIEWS") or None        # run_build --views three 会通过环境变量默认打开
        if views in ("0", "none", "off", ""):
            views = None
        elif views == "1":
            views = "three"
    os.makedirs(out_dir, exist_ok=True)
    blend = os.path.join(out_dir, name + "_scene.blend")
    png = os.path.join(out_dir, name + "_preview.png")
    glb_path = os.path.join(out_dir, name + ".glb")
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT', 'CYCLES'):
        try:
            scene.render.engine = eng
            break
        except Exception:  # noqa: BLE001
            pass
    try:
        scene.eevee.taa_render_samples = samples
    except Exception:  # noqa: BLE001
        pass
    try:
        scene.eevee.use_raytracing = True
    except Exception:  # noqa: BLE001
        pass
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.film_transparent = False
    scene.render.filepath = png
    try:
        scene.view_settings.view_transform = 'Standard'
        scene.view_settings.look = 'None'
    except Exception:  # noqa: BLE001
        pass
    scene.view_settings.exposure = exposure

    if update_status:
        status(stage=4, state="running", label="渲染预览", detail="%s_preview.png · %d×%d" % (name, res[0], res[1]),
               name=name, log="开始渲染预览", sub="")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    render_sec = round(time.time() - t0, 1)

    if update_status:
        status(stage=5, state="running", label="导出 GLB", detail="%s.glb" % name, log="渲染完成 %.1fs" % render_sec)

    glb_ok = True
    has_morph = any(o.type == 'MESH' and o.data.shape_keys for o in bpy.context.scene.objects)
    if glb:
        try:
            # 有形态键时不能 Apply Modifiers（会丢 morph target）；骨架/形态键动画随 GLB 一并导出
            bpy.ops.export_scene.gltf(filepath=glb_path, export_format='GLB', export_apply=not has_morph, use_selection=False,
                                      export_animations=True, export_morph=True)
        except Exception as e:  # noqa: BLE001
            glb_ok = False
            print("GLB export error:", e)

    # versioned preview copy: <name>_preview_vN.png
    ver = None
    version_png = None
    if version and os.path.isfile(png):
        try:
            ver = _next_version(out_dir, name)
            version_png = os.path.join(out_dir, "%s_preview_v%d.png" % (name, ver))
            shutil.copyfile(png, version_png)
            # 只保留最近 3 个版本图
            try:
                vfiles = []
                for f in os.listdir(out_dir):
                    if f.startswith(name + "_preview_v") and f.endswith(".png"):
                        try:
                            vfiles.append((int(f[len(name) + len("_preview_v"):-4]), f))
                        except ValueError:
                            pass
                vfiles.sort()
                for _, f in vfiles[:-3]:
                    try:
                        os.remove(os.path.join(out_dir, f))
                    except Exception:  # noqa: BLE001
                        pass
            except Exception:  # noqa: BLE001
                pass
        except Exception as e:  # noqa: BLE001
            print("version copy skipped:", e)
            version_png = None

    # drop .blend1 backup
    try:
        if os.path.isfile(blend + "1"):
            os.remove(blend + "1")
    except Exception:  # noqa: BLE001
        pass

    # extra views (optional) — after main render so main camera untouched
    view_files = []
    if views:
        try:
            view_files = render_views(name, out_dir, views)
        except Exception as e:  # noqa: BLE001
            print("views skipped:", e)

    def _sz(p):
        try:
            return os.path.getsize(p)
        except Exception:  # noqa: BLE001
            return -1

    summary = {
        "name": name, "objects": len(bpy.data.objects), "meshes": len(bpy.data.meshes),
        "materials": len(bpy.data.materials), "engine": scene.render.engine, "render_sec": render_sec,
        "res": list(res), "version": ver,
        "blend_bytes": _sz(blend), "png_bytes": _sz(png), "glb_bytes": _sz(glb_path), "glb_ok": glb_ok,
        "morph": bool(has_morph),
        "views": [os.path.basename(v) for v in view_files],
    }

    # package zip: README + blend + preview + glb + versioned preview + views
    zip_path = None
    readme_path = None
    if package:
        try:
            readme_path = os.path.join(out_dir, name + "_README.txt")
            lines = [
                "blender-3d-builder · %s" % name,
                "generated: %s" % time.strftime("%Y-%m-%d %H:%M:%S"),
                "objects=%s meshes=%s materials=%s engine=%s res=%s" % (
                    summary["objects"], summary["meshes"], summary["materials"], summary["engine"], summary["res"]),
                "version=%s render_sec=%s" % (ver, render_sec),
                "",
                "files:",
                "  %s_scene.blend" % name,
                "  %s_preview.png" % name,
            ]
            if ver:
                lines.append("  %s_preview_v%s.png" % (name, ver))
            lines.append("  %s.glb" % name)
            lines += ["  %s" % os.path.basename(v) for v in view_files]
            lines += ["", "BUILD_SUMMARY " + json.dumps(summary, ensure_ascii=False)]
            with open(readme_path, "w", encoding="utf-8") as fh:
                fh.write("\n".join(lines) + "\n")
            zip_path = os.path.join(out_dir, name + "_package.zip")
            with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
                for p in [readme_path, blend, png, glb_path if glb_ok else None, version_png] + view_files:
                    if p and os.path.isfile(p):
                        zf.write(p, os.path.basename(p))
            summary["zip_bytes"] = _sz(zip_path)
            summary["readme"] = os.path.basename(readme_path)
        except Exception as e:  # noqa: BLE001
            print("package skipped:", e)
            zip_path = None

    print("BUILD_SUMMARY " + json.dumps(summary, ensure_ascii=False))

    if update_status:
        status(stage=6, state="done", label="交付 · 完成", detail="预览图 + 文件清单 + 说明",
               log="✅ BUILD_SUMMARY objects=%d render=%.1fs v%s" % (summary["objects"], render_sec, ver if ver else "-"),
               summary=summary, sub="")

    return {"blend": blend, "png": png, "glb": glb_path, "version_png": version_png, "zip": zip_path,
            "views": view_files, "render_sec": render_sec, "summary": summary}


# --------------------------------------------------------------------------- incremental / checkpoint / import / turntable
def open_blend(path, reset_first=True):
    """增量修改入口：从已有 .blend append 全部对象（不用 open_mainfile，不破坏 bpy.context）。
    reset_first=True 先清空当前场景；False 则叠加到当前场景。返回载入的对象列表。"""
    path = os.path.abspath(path)
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    # Blender 不允许从「当前已打开的 .blend」append：先把当前文件指针切到临时副本（原文件内容不动）
    try:
        cur = os.path.normcase(os.path.abspath(bpy.data.filepath)) if bpy.data.filepath else ""
        if cur == os.path.normcase(os.path.abspath(path)):
            tmpdir = os.path.join(os.path.expanduser("~"), ".blender-3d-builder", "tmp")
            os.makedirs(tmpdir, exist_ok=True)
            tmp = os.path.join(tmpdir, "current_%s.blend" % time.strftime("%H%M%S"))
            bpy.ops.wm.save_as_mainfile(filepath=tmp)
    except Exception as e:  # noqa: BLE001
        print("open_blend switch-current skipped:", e)
    if reset_first:
        reset()
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o is not None]
    root = bpy.context.scene.collection
    for o in objs:
        try:
            if o.name not in root.objects:
                root.objects.link(o)
        except Exception as e:  # noqa: BLE001
            print("open_blend link skipped:", o.name, e)
    print("OPEN_BLEND " + json.dumps({"path": path, "objects": len(objs), "meshes": len(bpy.data.meshes)}, ensure_ascii=False))
    return objs


def find(objs_or_prefix):
    """按名字前缀/子串找对象（open_blend 后定位要改的部件）。返回列表。"""
    s = str(objs_or_prefix)
    return [o for o in bpy.data.objects if o.name == s or o.name.startswith(s) or s in o.name]


def checkpoint(name=None, tag="", out_dir=None):
    """断点快照：把当前场景 copy 存为 <dir>/<name>_<tag>.blend（不改变当前文件路径）。
    续做：run_build.py <edit.py> --from-blend <快照路径>。返回快照路径。"""
    d = out_dir or os.path.join(os.path.expanduser("~"), ".blender-3d-builder", "checkpoints")
    os.makedirs(d, exist_ok=True)
    tag = tag or time.strftime("%H%M%S")
    path = os.path.join(d, "%s_%s.blend" % (name or "ckpt", tag))
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    print("CHECKPOINT " + json.dumps({"path": path, "objects": len(bpy.data.objects)}, ensure_ascii=False))
    return path


def import_asset(path):
    """导入外部 3D 资产：.glb/.gltf、.obj、.fbx、.stl。返回新增对象列表（打印 IMPORT_ASSET 回执）。"""
    path = os.path.abspath(path)
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    before = {o.name for o in bpy.data.objects}
    ext = os.path.splitext(path)[1].lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext == ".stl":
        bpy.ops.wm.stl_import(filepath=path)
    else:
        raise ValueError("unsupported asset: " + ext)
    new = [o for o in bpy.data.objects if o.name not in before]
    print("IMPORT_ASSET " + json.dumps({"path": path, "objects": len(new), "names": [o.name for o in new[:8]]}, ensure_ascii=False))
    return new


def turntable_glb(name, out_dir=None, frames=72, fps=24, unparent_after=False):
    """转台动画：把全部顶层 mesh 挂到中心空物体 TT_Pivot，TT_Pivot 绕 Z 匀速转 360° → 导出带动画的
    <name>_turntable.glb（任意 glTF 查看器打开即看到模型自转，不依赖相机）。打印 TURNTABLE 回执。"""
    scene = bpy.context.scene
    mn, mx = scene_bounds()
    center = (mn + mx) / 2.0
    piv = bpy.data.objects.new("TT_Pivot", None)
    scene.collection.objects.link(piv)
    piv.location = center
    inv = Matrix.Translation(-Vector(center))
    kids = [o for o in scene.objects if o.type == 'MESH' and o.parent is None]
    for o in kids:
        o.parent = piv
        o.matrix_parent_inverse = inv
    old = None
    try:
        old = bpy.context.preferences.edit.keyframe_new_interpolation_type
        bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    except Exception:  # noqa: BLE001
        pass
    scene.frame_start, scene.frame_end = 1, frames + 1
    scene.render.fps = fps
    piv.rotation_euler = (0.0, 0.0, 0.0)
    piv.keyframe_insert("rotation_euler", index=2, frame=1)
    piv.rotation_euler = (0.0, 0.0, 2.0 * math.pi)
    piv.keyframe_insert("rotation_euler", index=2, frame=frames + 1)
    if old is not None:
        try:
            bpy.context.preferences.edit.keyframe_new_interpolation_type = old
        except Exception:  # noqa: BLE001
            pass
    scene.frame_set(1)
    out_dir = out_dir or os.path.join(os.path.expanduser("~"), "b3d_out", name or "model")
    os.makedirs(out_dir, exist_ok=True)
    glb = os.path.join(out_dir, "%s_turntable.glb" % (name or "model"))
    bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', export_apply=True, use_selection=False, export_animations=True)
    if unparent_after:
        for o in kids:
            mw = o.matrix_world.copy()
            o.parent = None
            o.matrix_world = mw
        bpy.data.objects.remove(piv, do_unlink=True)
    size = os.path.getsize(glb) if os.path.isfile(glb) else -1
    print("TURNTABLE " + json.dumps({"glb": glb, "frames": frames, "fps": fps, "seconds": round(frames / float(fps or 24), 2),
                                     "meshes": len(kids), "bytes": size}, ensure_ascii=False))
    return glb


# --------------------------------------------------------------------------- morph targets / shape key animation
def add_shape_key(obj, name, offset=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), center=None, radius=None, pick=None, value=0.0):
    """给 obj 加形态键（glTF morph target）：只变形「区域」内的顶点，世界坐标 w' = (w-center)*scale + center + offset。
    区域：pick(w)→bool（最灵活）或 center+radius（球）；都不传 = 全部顶点。center 缺省 = obj 世界包围盒中心（scale 基准）。
    自动补 Basis 键；value 为初始权重（0..1）。返回 key_block；打印 SHAPE_KEY {...}。"""
    mesh = obj.data
    if not mesh.shape_keys:
        obj.shape_key_add(name="Basis", from_mix=False)
    kb = obj.shape_key_add(name=name, from_mix=False)
    kb.value = float(value)
    mw = obj.matrix_world.copy()
    inv = mw.inverted()
    wco = [mw @ v.co for v in mesh.vertices]
    if center is None:
        xs = [p.x for p in wco]
        ys = [p.y for p in wco]
        zs = [p.z for p in wco]
        c = Vector(((min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0, (min(zs) + max(zs)) / 2.0))
    else:
        c = Vector(center)
    sx, sy, sz = scale
    ox, oy, oz = offset
    r2 = (radius * radius) if radius else None
    n = 0
    for i, w in enumerate(wco):
        if pick is not None and not pick(w):
            continue
        if r2 is not None and (w - c).length_squared > r2:
            continue
        nw = Vector(((w.x - c.x) * sx + c.x + ox, (w.y - c.y) * sy + c.y + oy, (w.z - c.z) * sz + c.z + oz))
        kb.data[i].co = inv @ nw
        n += 1
    print("SHAPE_KEY " + json.dumps({"object": obj.name, "key": name, "verts": n, "radius": radius}, ensure_ascii=False))
    return kb


def animate_shape_key(obj, key, keys, frame_end=None, fps=None):
    """给形态键 value 打关键帧：keys=[(frame, value), ...]；返回 key_block（glTF 导出为 morph weights 动画）。"""
    sk = obj.data.shape_keys
    kb = sk.key_blocks.get(key) if sk else None
    if kb is None:
        raise KeyError("no shape key %r on %s" % (key, obj.name))
    for f, v in keys:
        kb.value = float(v)
        kb.keyframe_insert("value", frame=int(f))
    scene = bpy.context.scene
    last = max(int(f) for f, _ in keys)
    first = min(int(f) for f, _ in keys)
    scene.frame_start = min(int(scene.frame_start or 1), first)
    scene.frame_end = int(frame_end or max(int(scene.frame_end or 1), last))
    if fps:
        scene.render.fps = int(fps)
    print("SHAPE_ANIM " + json.dumps({"object": obj.name, "key": key, "keys": len(keys), "frames": [first, last]}, ensure_ascii=False))
    return kb


def animate_shape_keys(obj, spec, frame_end=None, fps=None):
    """多形态键动画一次打：spec={键名: [(frame, value), ...], ...}。"""
    last = None
    out = {}
    for k, keys in spec.items():
        out[k] = animate_shape_key(obj, k, keys, frame_end=None, fps=fps)
        last = max(last or 1, max(int(f) for f, _ in keys))
    if frame_end or last:
        bpy.context.scene.frame_end = int(frame_end or max(int(bpy.context.scene.frame_end or 1), last))
    bpy.context.scene.frame_set(bpy.context.scene.frame_start or 1)
    return out
