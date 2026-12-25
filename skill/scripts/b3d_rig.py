"""b3d_rig.py — 骨骼绑定 · 姿态库 · 关键帧姿态动画（自有 MIT；Blender 内运行）

用法（scripts 目录需在 sys.path；run_build 会自动注入）：
    import b3d_rig as R
    arm = R.skeleton("Rig", R.humanoid_bones(height=1.0))     # 建骨架
    R.bind_bone(part_obj, arm, "UpperArm.L")                  # 刚体：整件挂到骨头（机械/积木角色）
    R.bind_skin(mesh_obj, arm)                                # 蒙皮：自动权重，失败回退最近骨权重 + Armature 修改器
    R.pose(arm, {"UpperArm.L": (60, 0, 0)})                   # 角度制 XYZ 欧拉（pose bone 局部轴）；clear=True 先归零
    R.apply_pose(arm, "wave")                                 # 姿态库（内置 POSES + ~/.blender-3d-builder/poses.json）
    R.key_pose(arm, 12, "wave")                               # 在帧上打姿态关键帧（可传名字/字典；骨名同 humanoid_bones）
    R.animate(arm, [(1, "rest"), (12, "wave"), (24, "rest")], fps=24)   # 多帧序列 → 动作/GLB 动画
    R.save_pose(arm, "my_pose")                               # 把当前姿态记进用户姿态库
    R.list_poses()                                            # 列出全部姿态名
    R.probe(arm)                                              # 打印若干骨骼尾端世界坐标（验证姿态/绑定用）

注：骨骼朝向（T-pose）：人体朝 -Y（面向相机），左臂沿 +X、右臂沿 -X；腿骨沿 -Z、脊柱沿 +Z。
姿态角度约定（实测校准）：rx 正 = 手臂上抬 / 脊柱前倾低头 / 腿后摆；rz 正 = 左臂后摆、右臂前摆。
"""
import json
import math
import os

try:
    import bpy
    from mathutils import Vector
except Exception:  # noqa: BLE001  # 纯 Python 测试/文档场景：仅数据函数（humanoid_bones/POSES/list_poses）可用
    bpy = None
    Vector = None

USER_POSES = os.path.join(os.path.expanduser("~"), ".blender-3d-builder", "poses.json")


# --------------------------------------------------------------------------- data / pose library
def humanoid_bones(height=1.0):
    """标准人形骨架（16 骨，T-pose，朝 -Y，脚底 z≈0.02*height）。返回可传给 skeleton() 的 bones 列表。"""
    k = float(height)

    def P(x, y, z):
        return (x * k, y * k, z * k)

    out = []

    def add(name, head, tail, parent=None):
        out.append({"name": name, "head": P(*head), "tail": P(*tail), "parent": parent})

    add("Hips", (0, 0, 0.50), (0, 0, 0.58))
    add("Spine", (0, 0, 0.58), (0, 0, 0.70), "Hips")
    add("Chest", (0, 0, 0.70), (0, 0, 0.84), "Spine")
    add("Neck", (0, 0, 0.84), (0, 0, 0.90), "Chest")
    add("Head", (0, 0, 0.90), (0, 0, 1.00), "Neck")
    for side, sx in (("L", 1.0), ("R", -1.0)):
        add("Shoulder." + side, (0.03 * sx, 0, 0.82), (0.17 * sx, 0, 0.82), "Chest")
        add("UpperArm." + side, (0.17 * sx, 0, 0.82), (0.40 * sx, 0, 0.82), "Shoulder." + side)
        add("ForeArm." + side, (0.40 * sx, 0, 0.82), (0.60 * sx, 0, 0.82), "UpperArm." + side)
        add("Hand." + side, (0.60 * sx, 0, 0.82), (0.68 * sx, 0, 0.82), "ForeArm." + side)
        add("Thigh." + side, (0.09 * sx, 0, 0.50), (0.09 * sx, 0, 0.28), "Hips")
        add("Shin." + side, (0.09 * sx, 0, 0.28), (0.09 * sx, 0, 0.06), "Thigh." + side)
        add("Foot." + side, (0.09 * sx, 0, 0.06), (0.09 * sx, -0.08, 0.02), "Shin." + side)
    return out


# 内置姿态库：{姿态名: {骨名: (rx, ry, rz) 度}}；未列出的骨骼归零（pose(clear=True)）。
# 方向已用 R.probe(arm) 实测校准（见 CHANGELOG .14）：rx+ 抬臂 / 脊柱前倾；rz+ 左臂后摆、右臂前摆；腿 rx+ 后摆。
POSES = {
    "rest": {},
    "wave": {
        "UpperArm.L": (78, 0, 0), "ForeArm.L": (48, 0, 0), "Hand.L": (14, 0, 0),
        "UpperArm.R": (-64, 0, 0), "ForeArm.R": (-8, 0, 0),
        "Head": (0, 0, 8), "Spine": (0, 0, -4),
    },
    "relaxed": {
        "UpperArm.L": (-68, 0, -6), "UpperArm.R": (-68, 0, 6),
        "ForeArm.L": (-6, 0, 0), "ForeArm.R": (-6, 0, 0),
    },
    "cheer": {
        "UpperArm.L": (98, 0, 0), "UpperArm.R": (98, 0, 0),
        "ForeArm.L": (18, 0, 0), "ForeArm.R": (18, 0, 0),
        "Head": (-8, 0, 0), "Chest": (-4, 0, 0),
    },
    "point": {
        "UpperArm.R": (8, 0, 82), "ForeArm.R": (0, 0, 8), "Hand.R": (0, 0, 6),
        "UpperArm.L": (-62, 0, 0), "ForeArm.L": (-12, 0, 0),
        "Chest": (0, 0, 6), "Head": (0, 0, -6),
    },
    "bow": {
        "Spine": (24, 0, 0), "Chest": (16, 0, 0), "Neck": (8, 0, 0), "Head": (10, 0, 0),
        "UpperArm.L": (-58, 0, -18), "UpperArm.R": (-58, 0, 18),
        "ForeArm.L": (-14, 0, 0), "ForeArm.R": (-14, 0, 0),
    },
    "run": {
        "UpperArm.L": (6, 0, -42), "ForeArm.L": (72, 0, 0),
        "UpperArm.R": (6, 0, -42), "ForeArm.R": (72, 0, 0),
        "Thigh.L": (-34, 0, 0), "Shin.L": (28, 0, 0), "Foot.L": (-10, 0, 0),
        "Thigh.R": (26, 0, 0), "Shin.R": (38, 0, 0), "Foot.R": (16, 0, 0),
        "Spine": (8, 0, 0), "Chest": (4, 0, 0),
    },
}


def load_poses(path=None):
    """内置 POSES + 用户姿态库（默认 ~/.blender-3d-builder/poses.json，同名覆盖内置）。"""
    d = {k: dict(v) for k, v in POSES.items()}
    p = path or USER_POSES
    try:
        if os.path.isfile(p):
            with open(p, "r", encoding="utf-8") as fh:
                u = json.load(fh)
            if isinstance(u, dict):
                for k, v in u.items():
                    if isinstance(v, dict):
                        d[k] = v
    except Exception as e:  # noqa: BLE001
        print("pose lib user file skipped:", e)
    return d


def list_poses(path=None):
    return sorted(load_poses(path).keys())


# --------------------------------------------------------------------------- armature
def _select_only(ob):
    for o in list(bpy.context.scene.objects):
        if o is not None:
            try:
                o.select_set(False)
            except Exception:  # noqa: BLE001
                pass
    try:
        for o in list(bpy.context.selected_objects):
            o.select_set(False)
    except Exception:  # noqa: BLE001
        pass
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def skeleton(name, bones):
    """按 bones=[{name, head, tail, parent?, roll?}] 建骨架（EDIT 模式建骨 → 回 OBJECT）。返回 armature 对象。"""
    arm = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, arm)
    bpy.context.scene.collection.objects.link(ob)
    _select_only(ob)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.edit_bones
    for b in bones:
        e = eb.new(b["name"])
        e.head = Vector(b["head"])
        e.tail = Vector(b["tail"])
        e.roll = math.radians(float(b.get("roll", 0.0)))
    for b in bones:
        par = b.get("parent")
        if par:
            eb[b["name"]].parent = eb[par]
            eb[b["name"]].use_connect = bool(b.get("connect", False))
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in ob.pose.bones:
        pb.rotation_mode = 'XYZ'
    print("RIG_SKELETON " + json.dumps({"name": name, "bones": len(arm.bones), "names": [b.name for b in arm.bones][:24]}, ensure_ascii=False))
    return ob


# --------------------------------------------------------------------------- binding
def bind_bone(obj, arm, bone):
    """刚体绑定：把整个对象挂到骨骼上（bone parent，保持世界位置/旋转不变）。适合积木/机械角色各部件。"""
    if bone not in arm.data.bones:
        raise KeyError("no bone: " + str(bone))
    mw = obj.matrix_world.copy()
    obj.parent = arm
    obj.parent_type = 'BONE'
    obj.parent_bone = bone
    bpy.context.view_layer.update()
    obj.matrix_world = mw
    bpy.context.view_layer.update()
    return obj


def _seg_dist(p, a, b):
    ab = b - a
    L2 = ab.length_squared
    t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, (p - a).dot(ab) / L2))
    return (p - (a + ab * t)).length


def bind_nearest(obj, arm, power=3.0, max_infl=2, names=None):
    """手工蒙皮：每个顶点按「到各骨骼线段的距离」取最近 max_infl 根（权重 ∝ 1/d^power，归一化）→ 顶点组 + Armature 修改器。"""
    mw = obj.matrix_world.copy()
    segs = []
    for b in arm.data.bones:
        if not b.use_deform or (names and b.name not in names):
            continue
        segs.append((b.name, arm.matrix_world @ b.head_local, arm.matrix_world @ b.tail_local))
    if not segs:
        raise ValueError("armature has no deform bones")
    groups = {}
    for nm, _, _ in segs:
        groups[nm] = obj.vertex_groups.get(nm) or obj.vertex_groups.new(name=nm)
    for v in obj.data.vertices:
        p = mw @ v.co
        ds = sorted((_seg_dist(p, a, b), nm) for nm, a, b in segs)[:max_infl]
        ws = [(1.0 / (d ** power + 1e-12), nm) for d, nm in ds]
        tot = sum(w for w, _ in ws)
        for w, nm in ws:
            groups[nm].add([v.index], w / tot, 'REPLACE')
    mod = next((m for m in obj.modifiers if m.type == 'ARMATURE'), None)
    if mod is None:
        mod = obj.modifiers.new("Armature", 'ARMATURE')
    mod.object = arm
    if obj.parent is None:
        obj.parent = arm
        obj.matrix_parent_inverse = arm.matrix_world.inverted()
    print("RIG_SKIN " + json.dumps({"object": obj.name, "mode": "nearest", "verts": len(obj.data.vertices), "bones": len(segs)}, ensure_ascii=False))
    return obj


def bind_skin(obj, arm, mode="auto", power=3.0, max_infl=2):
    """蒙皮绑定单个网格：mode="auto" 先试 Blender 自动权重（ARMATURE_AUTO），失败/无顶点组 → 回退 bind_nearest；
    mode="nearest" 直接用最近骨权重。返回 obj。"""
    if mode == "nearest":
        return bind_nearest(obj, arm, power=power, max_infl=max_infl)
    mw = obj.matrix_world.copy()
    ok = False
    try:
        _select_only(arm)
        obj.select_set(True)
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.parent_set(type='ARMATURE_AUTO')
        ok = any(len(o.vertex_groups) > 0 for o in (obj,))
    except Exception as e:  # noqa: BLE001
        print("auto weights failed, fallback nearest:", e)
    if ok and any(v.groups for v in obj.data.vertices):
        bpy.context.view_layer.update()
        print("RIG_SKIN " + json.dumps({"object": obj.name, "mode": "auto", "verts": len(obj.data.vertices),
                                         "groups": len(obj.vertex_groups)}, ensure_ascii=False))
        return obj
    # 回退：清掉半成品
    for vg in list(obj.vertex_groups):
        obj.vertex_groups.remove(vg)
    for m in [m for m in obj.modifiers if m.type == 'ARMATURE']:
        obj.modifiers.remove(m)
    obj.parent = None
    obj.matrix_world = mw
    return bind_nearest(obj, arm, power=power, max_infl=max_infl)


def bind(obj, arm, bone=None, **kw):
    """统一入口：给了 bone → bind_bone（刚体）；否则 bind_skin（蒙皮）。"""
    return bind_bone(obj, arm, bone) if bone else bind_skin(obj, arm, **kw)


# --------------------------------------------------------------------------- pose / keyframes
def pose(arm, rots=None, clear=True):
    """设置姿态：rots={骨名: (rx,ry,rz) 度} 或 {骨名: {"rot": (..), "loc": (x,y,z)}}；clear=True 先把全部 pose bone 归零。"""
    pbs = arm.pose.bones
    if clear:
        for pb in pbs:
            pb.rotation_mode = 'XYZ'
            pb.rotation_euler = (0.0, 0.0, 0.0)
            pb.location = (0.0, 0.0, 0.0)
            pb.scale = (1.0, 1.0, 1.0)
    for name, val in (rots or {}).items():
        pb = pbs.get(name)
        if pb is None:
            raise KeyError("no bone: %s (have: %s)" % (name, ", ".join(p.name for p in pbs)[:160]))
        pb.rotation_mode = 'XYZ'
        if isinstance(val, dict):
            if "rot" in val:
                pb.rotation_euler = [math.radians(a) for a in val["rot"]]
            if "loc" in val:
                pb.location = val["loc"]
        else:
            pb.rotation_euler = [math.radians(a) for a in val]
    bpy.context.view_layer.update()
    return arm


def apply_pose(arm, name, path=None):
    """按姿态库里的名字摆姿势（内置 + 用户库）。"""
    lib = load_poses(path)
    if name not in lib:
        raise KeyError("pose not in library: %s (have: %s)" % (name, ", ".join(sorted(lib))))
    return pose(arm, lib[name])


def save_pose(arm, name, path=None):
    """把 arm 当前姿态（非零的 pose bone 欧拉角，度）存进用户姿态库 JSON（默认 ~/.blender-3d-builder/poses.json）。"""
    snaps = {}
    for pb in arm.pose.bones:
        if pb.rotation_mode != 'XYZ':
            pb.rotation_mode = 'XYZ'
        r = [round(math.degrees(a), 2) for a in pb.rotation_euler]
        if any(abs(a) > 1e-4 for a in r):
            snaps[pb.name] = r
    p = path or USER_POSES
    cur = {}
    try:
        if os.path.isfile(p):
            with open(p, "r", encoding="utf-8") as fh:
                cur = json.load(fh) or {}
    except Exception:  # noqa: BLE001
        cur = {}
    cur[name] = snaps
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(cur, fh, ensure_ascii=False, indent=1)
    print("POSE_SAVED " + json.dumps({"name": name, "bones": len(snaps), "path": p}, ensure_ascii=False))
    return snaps


def key_pose(arm, frame, rots=None, locs=None, clear=True):
    """在 frame 上打姿态关键帧：rots 同 pose()，也可直接传姿态库名字符串；locs={骨名:(x,y,z)} 可选（局部位移）。"""
    if isinstance(rots, str):
        lib = load_poses()
        if rots not in lib:
            raise KeyError("pose not in library: " + rots)
        rots = lib[rots]
    pose(arm, rots, clear=clear)
    for pb in arm.pose.bones:
        pb.keyframe_insert("rotation_euler", frame=int(frame))
    for name, loc in (locs or {}).items():
        pb = arm.pose.bones.get(name)
        if pb is None:
            raise KeyError("no bone: " + name)
        pb.location = loc
        pb.keyframe_insert("location", frame=int(frame))
    return arm


def animate(arm, seq, fps=24, frame_end=None, start=1):
    """多帧姿态序列：seq=[(frame, 姿态名 或 字典), ...] → 逐帧 key_pose（所有骨都打旋转键→帧间干净插值）。设 frame_start/end/fps。"""
    scene = bpy.context.scene
    last = 1
    for frame, p in seq:
        key_pose(arm, int(frame), p)
        last = max(last, int(frame))
    scene.frame_start = int(start)
    scene.frame_end = int(frame_end or last)
    if fps:
        scene.render.fps = int(fps)
    scene.frame_set(int(start))
    print("RIG_ANIM " + json.dumps({"armature": arm.name, "keys": len(seq), "frames": [scene.frame_start, scene.frame_end],
                                    "fps": scene.render.fps}, ensure_ascii=False))
    return arm


def probe(arm, bones=None, label=""):
    """打印若干骨骼尾端的世界坐标（验证绑定/姿态方向用）→ RIG_PROBE {label: {bone: [x,y,z]}}"""
    names = bones or ["Hand.L", "Hand.R", "Head", "Foot.L", "Foot.R"]
    out = {}
    for nm in names:
        pb = arm.pose.bones.get(nm)
        if pb is not None:
            w = arm.matrix_world @ pb.tail
            out[nm] = [round(w.x, 3), round(w.y, 3), round(w.z, 3)]
    print("RIG_PROBE " + json.dumps({"label": label, "bones": out}, ensure_ascii=False))
    return out
