# 建模代码配方（Blender 5.3 实测，EEVEE）

> 新版优先用 `scripts/b3d_lib.py` 公共库（用法见 `references/playbook.md` §5）；本文件保留逐函数写法、已验证坑位与常见问题速查。

全部代码放在**一段 `execute_code` 脚本**里（`import bpy, math, os, json, traceback` + `from mathutils import Vector`）。
下面按“开场 → 辅助函数 → 材质 → 特色部件 → 影棚 → 输出 → 常见问题”排列。

## 1. 开场：复位与输出目录

```python
OUT_DIR = r"<工作区>\<name>-demo"      # 每次新建独立目录
os.makedirs(OUT_DIR, exist_ok=True)
scene = bpy.context.scene

# 每轮重跑都用同一段“手动复位”：删掉全部对象 → 清理孤儿数据 → 重建（Blender 5.3 实测）
# 不要在 execute_code 里调用 bpy.ops.wm.read_homefile(use_empty=True)：它会让本次调用的 bpy.context 失效，
# 之后 bpy.context.active_object 直接报 AttributeError: 'Context' object has no attribute 'active_object'
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
try:
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
except Exception as e:
    print("orphans_purge:", e)
```
> 只用 `b.users == 0` 手动清 coll 实测不干净（网格/材质会以 `.001` 残留重名）；`orphans_purge(..., do_recursive=True)` 才能清掉。

> 如果当前文件是用户自己的 .blend（不是本技能产物）：单独发一次 `execute_code` 只做
> `bpy.ops.wm.read_homefile(use_empty=True)`（该调用到此结束，别在同一段里继续建对象），下一段再跑建模脚本；**不要**覆盖用户文件路径。

调用与回执（Windows/PowerShell 实测，踩过的坑）：
- 一律 `python scripts/blender_rpc.py execute_code --code-file build_<name>.py --timeout 420 --summary`；`--summary` 只返回 `BUILD_SUMMARY` 行或报错尾行，避免满屏 glTF 日志把回执淹没
- 不要在 PowerShell 里拼 `--params "{\"code\": ...}"`（引号转义直接报“缺少表达式”）；也不要用 `python -c` 传多行代码
- 脚本文件用**无 BOM UTF-8** 写入（用写文件工具；PowerShell 5 的 `Set-Content -Encoding UTF8` 会带 BOM → Blender 报 `SyntaxError: invalid non-printable character U+FEFF`，新版 `blender_rpc.py` 已按 `utf-8-sig` 读兜底）
- 回执为空/没解析出来 ≠ 失败：先看输出文件的修改时间，再 `ping` / `get_scene_info` 复核，别凭猜测汇报
- 每轮先核对数字：`meshes`、`materials` 比上一轮翻倍 = 上一轮孤儿数据没清掉（见上）；`objects` 明显偏少 = 有段脚本异常被吞

## 2. 几何辅助函数

```python
def finish_obj(o, mat, bevel=0.0, segs=3, smooth=True):
    o.data.materials.append(mat)
    if bevel > 0:
        b = o.modifiers.new("Bevel", 'BEVEL'); b.width = bevel; b.segments = segs
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
        try: bpy.ops.object.shade_auto_smooth(angle=math.radians(40))
        except Exception as e: print("auto smooth skipped:", e)
    return o

def add_box(name, center, size, mat, bevel=0.02, segs=3, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish_obj(o, mat, bevel, segs)

def add_sphere(name, center, scale, mat):        # scale = 三轴半径
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.0, location=center)
    o = bpy.context.active_object; o.name = name; o.scale = scale
    return finish_obj(o, mat, 0.0)

def add_limb(name, p1, p2, radius, mat, bevel=0.012, segs=2):   # 两点之间的圆杆（关节/肢体）
    p1, p2 = Vector(p1), Vector(p2); v = p2 - p1
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=radius, depth=v.length, location=(p1+p2)/2.0)
    o = bpy.context.active_object; o.name = name
    o.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()
    return finish_obj(o, mat, bevel, segs)

def add_cyl(name, center, radius, depth, mat, rot=(0,0,0), bevel=0.0, segs=2, vertices=48): ...
def add_cone(name, center, r1, r2, depth, mat, rot=(0,0,0), scale=(1,1,1), bevel=0.02, segs=3): ...
def add_torus(name, center, major, minor, mat, rot=(0,0,0)): ...
```

`add_cone` 要 `scale` 后 `transform_apply(scale=True)` 再上 Bevel，否则倒角被缩放拉歪。

### 贝塞尔曲线 → 圆管（用于尾巴、毛簇等带渐细的柔顺造型）

```python
def add_tube(name, pts, mat, bevel_res=8, res_u=24):
    """pts = [(x,y,z,radius), ...]；曲线按半径自动渐细，端面封口。"""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = 1.0; cu.bevel_resolution = bevel_res; cu.resolution_u = res_u
    cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for i, (x, y, z, r) in enumerate(pts):
        bp = sp.bezier_points[i]; bp.co = (x, y, z)
        bp.handle_left_type = 'AUTO'; bp.handle_right_type = 'AUTO'; bp.radius = r
    ob = bpy.data.objects.new(name, cu); scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    for o in bpy.context.view_layer.objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.convert(target='MESH')
    ob = bpy.context.view_layer.objects.active or ob
    for p in ob.data.polygons: p.use_smooth = True
    bpy.ops.object.shade_auto_smooth(angle=math.radians(60))
    return ob
```

- 尾巴末端平切 → 末点半径别太小（约 0.010），再补一颗同色小球盖住端面。
- 毛簇曾是“尖刺”被差评 → 改用**圆润毛球**（小椭球簇），尖刺只留极小用量。

## 3. 材质工厂（兼容中文界面）

```python
def make_mat(name, color=None, rough=0.5, metal=0.0, emission=None, strength=0.0,
             sheen=None, bump=None, rim_color=None):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'), None)
    if bsdf is None:
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        outn = next((n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'), None)
        if outn is not None: nt.links.new(bsdf.outputs[0], outn.inputs[0])
    if color is not None: bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emission is not None:
        for key in ("Emission Color", "Emission"):
            if key in bsdf.inputs: bsdf.inputs[key].default_value = (*emission, 1.0); break
        if "Emission Strength" in bsdf.inputs: bsdf.inputs["Emission Strength"].default_value = strength
    if sheen is not None and "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = sheen
        if "Sheen Roughness" in bsdf.inputs: bsdf.inputs["Sheen Roughness"].default_value = 0.5
    if rim_color is not None and color is not None:          # 毛绒边缘：掠射角变浅色
        lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.30
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        els = ramp.color_ramp.elements
        els[0].position = 0.35; els[0].color = (*color, 1.0)
        els[1].position = 1.0;  els[1].color = (*rim_color, 1.0)
        nt.links.new(lw.outputs['Facing'], ramp.inputs['Fac'])
        nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    if bump is not None:                                     # 表面颗粒（植绒/毛毡感）
        tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs["Scale"].default_value = bump[0]; nz.inputs["Detail"].default_value = 4.0
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs["Strength"].default_value = bump[1]
        bp.inputs["Distance"].default_value = 0.004
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat
```

线性 RGB 参考：奶油毛 (0.90, 0.82, 0.71)、巧克力毛 (0.165, 0.075, 0.038)、珊瑚橙 (0.75, 0.17, 0.085)、
石墨 (0.035, 0.037, 0.042)、白壳 (0.80, 0.79, 0.76)、发光青 (0.16, 0.95, 0.85)。

## 4. 特色部件

### 放样躯干（服装人台）

```python
SEG = 64
profile = [   # (z, rx, ry, y_offset) 由下往上
    (0.700, 0.045, 0.038, 0.000), (0.716, 0.112, 0.086, 0.000), (0.742, 0.156, 0.113, 0.000),
    (0.800, 0.184, 0.131, 0.004), (0.960, 0.150, 0.105, 0.005), (1.060, 0.126, 0.090, 0.005),
    (1.130, 0.132, 0.096, 0.010), (1.210, 0.152, 0.112, 0.016), (1.290, 0.172, 0.128, 0.020),
    (1.360, 0.180, 0.112, 0.012), (1.410, 0.178, 0.096, 0.005), (1.455, 0.150, 0.082, 0.000),
    (1.490, 0.085, 0.062, 0.000), (1.520, 0.058, 0.052, 0.000), (1.565, 0.054, 0.050, 0.000),
    (1.585, 0.040, 0.038, 0.000),
]
bm = bmesh.new(); rings = []
for z, rx, ry, yoff in profile:
    rings.append([bm.verts.new((rx*math.cos(2*math.pi*i/SEG), yoff + ry*math.sin(2*math.pi*i/SEG), z)) for i in range(SEG)])
for r in range(len(rings) - 1):
    for i in range(SEG):
        j = (i + 1) % SEG
        bm.faces.new((rings[r][i], rings[r][j], rings[r+1][j], rings[r+1][i]))
# 上下封口（扇形三角）+ bmesh.ops.recalc_face_normals + to_mesh + smooth + Subsurf(2)
```

站杆/底座用 `add_cyl` + Bevel；人台材质加 Noise→Bump 做亚麻颗粒；整体约 20 秒内出图。

### 长毛：程序化毛发曲线（Curves 对象）

思路：对每个“长毛”网格做**面积加权三角面采样**取毛根与法线 → 每根生成 K 个点的弯曲下垂发丝 → 写入一个 `hair_curves` 数据块并挂材质。

```python
hc = bpy.data.hair_curves.new("KIT_Fur_Cream")
hc.add_curves(sizes)                      # sizes: 每根毛的点数，如 [6, 6, ...]
pa = hc.attributes.get("position") or hc.attributes.new("position", 'FLOAT_VECTOR', 'POINT')
ra = hc.attributes.get("radius")   or hc.attributes.new("radius", 'FLOAT', 'POINT')
pa.data.foreach_set("vector", flat_positions)   # 展平的 xyz
ra.data.foreach_set("value", radii)             # 根部 0.0007 → 尖端 0.00012
hc.materials.append(fur_mat)
ob = bpy.data.objects.new("KIT_Fur_Cream", hc); scene.collection.objects.link(ob)
```

单根走向（实测好看的一组参数）：

```python
K = 6; droop = 1.5; jitter = 0.3; wave_amp = 0.32
# 每根：长度 L = length * (1 ± 0.3)；随机相位 ph、频率 fq∈[3,6]、摆幅 amp∈[0.08,wave_amp]
for i in range(1, K):
    t = i / (K - 1)
    wob = Vector((math.cos(ph + t*fq), math.sin(ph + t*fq), 0.0)) * (amp * t)
    d = n*(1.0 - 0.9*t) + Vector((jx*t, jy*t, 0.0)) + wob + Vector((0.0, 0.0, -droop*(t**1.35)))
    d.normalize(); cur = cur + d * (L/(K-1))
```

采样与排除（保护五官）：

```python
mesh.calc_loop_triangles(); mw = obj.matrix_world
# 世界坐标顶点 + 三角面面积前缀和 → bisect 随机取面 → 重心采样取点
# 法线：nrm_mat = mw.to_3x3().inverted().transposed(); lt.normal 变换后归一化
```

- 脸部留空：头球上 `p.y < -0.105 and p.z < 0.52 and abs(p.x) < 0.16` 的根不要
- 面罩（Mask）短毛：排除眼睛椭圆 `((x∓0.078)/0.062)^2 + ((z-0.437)/0.066)^2 < 1`、鼻嘴区 `abs(x)<0.055 and z<0.392`
- 耳朵外毛只取后半：`p.y < -0.045` 跳过；尾巴底部 `p.z < 0.018 and n.z < 0` 跳过
- 数量参考：Body 9000 / Head 7500 / 脸颊毛团每个 900 / 胸口毛团每个 900 / 尾巴 6500 / 尾巴毛球每个 700 /
  耳 700 / 爪 550 / 后爪 750；合计约 45,000 根（本机 16G 显存 EEVEE 3–4 秒渲完）
- 毛长：身体 0.055 / 头 0.042 / 毛团 0.052–0.060 / 尾巴 0.070 / 耳 0.018 / 爪 0.024 / 面罩短毛 0.014
- 材质：`KIT_FurCream (0.93,0.86,0.76)`、`KIT_FurChoc (0.17,0.08,0.042)`、`KIT_FurMocha (0.30,0.17,0.10)`，
  rough≈0.7、sheen 0.4–0.6
- 毛发是 Curves 数据：`.blend` 里完整保留；**GLB 里没有**（导出时忽略）

## 5. 影棚、相机、渲染与输出

```python
def look_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()

def add_area_light(name, loc, target, energy, size, color):
    data = bpy.data.lights.new(name, 'AREA'); data.energy = energy
    data.shape = 'SQUARE'; data.size = size; data.color = color
    obj = bpy.data.objects.new(name, data); scene.collection.objects.link(obj)
    obj.location = loc; look_at(obj, target); return obj

# 地面：size 18–30 的平面；世界色 (0.80,0.83,0.88)*0.45（卡通浅色）或 (0.36,0.38,0.42)*0.55（深色对比）
# 主光 ~420–550W / 1.0–1.8m，在 (1.1,-1.5,1.9) 方向；辅光 ~60–180W / 2.0–2.5m；轮廓光 ~170–520W 在后上方
# 相机：cam_data.lens = 60–70；cam.location=(0.42,-1.50,0.44) → look_at(cam,(0,0,0.315))（小猫尺度示例）
scene.render.resolution_x, scene.render.resolution_y = 1080, 1350   # 或 1200×1200
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.exposure = 0.0–0.2
scene.render.filepath = png_path

scene.render.engine = "BLENDER_EEVEE"          # 用 try 顺序候选：BLENDER_EEVEE_NEXT → BLENDER_EEVEE → CYCLES 兜底
bpy.ops.wm.save_as_mainfile(filepath=blend_path)        # 先存工程
bpy.ops.render.render(write_still=True)                 # 再渲染
bpy.ops.export_scene.gltf(filepath=glb_path, export_format='GLB', export_apply=True, use_selection=False)
print("BUILD_SUMMARY " + json.dumps({...}))            # 对象数/部件数/引擎/三文件大小/耗时
```

视口摆位（给用户看的状态）：先取消所有选择并 `view_layer.objects.active = None`，然后对每个 `VIEW_3D` 区域：
`sp.shading.type='MATERIAL'`、`sp.overlay.show_extras=False`（隐藏灯/相机线框）、`r3d.view_location/view_distance`
和 `r3d.view_rotation = cam.matrix_world.to_quaternion()`，最后 `area.tag_redraw()`。

## 6. 常见问题速查（渲染检查后对症下药）

| 检查看到的问题 | 改法 |
|---|---|
| 毛簇像硬刺、像角 | 改圆润毛球（小椭球簇）或把尖刺改成粗而圆的卷曲管 |
| 尾巴像一串珠子 / 末端平切 | 用 `add_tube`（贝塞尔渐细）+ 尖端补小球 |
| 嘴型呆板、像倒 V | 嘴线用 `add_tube` 画“w”微笑弧（两侧嘴角端点 z 要高于弧底） |
| 整体偏灰发平、阴影弱 | 世界光降到 0.45、主光缩面积提亮、曝光归 0；基坑加一点对比 |
| 白色主体与浅背景糊在一起 | 地面换冷调浅灰 (0.78,0.80,0.84) 拉开分离度 |
| 胡须漂浮/打架 | 根部移到嘴侧胡须垫（muzzle 侧面），两段式微弯，前伸不要穿进脸颊毛团 |
| 眼睛像玻璃珠、高光杂 | 主高光一大一小两颗 + 少量星点；减少散点个数 |
| 前后脚“袜套”边界硬 | 中间加一圈过渡色（mocha 扁球）、或用毛簇遮住交界 |
| 毛发稀疏、毛量不均 | 棕色区比白色区再+50%~80% 根数，长度 +15%；按面积设 strands |
| 毛发盖住五官 | 脸区根点排除；头球前脸 `p.y < -0.105 and p.z < 0.52` 不扎根 |
| 对象重名 `.001` / 网格·材质数翻倍 | 删全部对象后 `bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)` 再整份重跑（勿用 `read_homefile`，见 §1） |
| `AttributeError: 'Context' object has no attribute 'active_object'` | 在 `execute_code` 里调了 `read_homefile()` → 改用 §1 手动复位 |
| `SyntaxError: invalid non-printable character U+FEFF` | 脚本带 BOM → 用无 BOM UTF-8 写入（`blender_rpc.py --code-file` 现已 `utf-8-sig` 读取兜底） |
| PowerShell 报“缺少表达式 / 引号未闭合” | 别内联 `--params "{...}"` JSON，一律 `--code-file` |
| 回执被数百行 glTF 日志淹没 | 加 `--summary`，只打印 `BUILD_SUMMARY` 或错误尾行 |
| 白色雪地/糖霜一片死白、无层次 | 主光缩小面积（size 2.2 左右）提能量、辅光/正面光减半、`scene.eevee.use_raytracing = True`；白雪与纯白物体用色差 + 贴地浅灰蓝椭圆影（见 §7）拉开 |
| 窗户发光过曝成白色 | Emission Strength × 颜色 > 1 会被 Standard 视图裁成白：降到 1.0–1.3 并把 G 通道压到 0.4 左右得到暖橙黄；窗框用深棕（与黄墙拉开对比） |
| 深色地面圆盘在背景里露出一条硬边地平线 | 参考图是纯色夜空就直接**不放地面**（世界色即背景）；要接影就放贴地椭圆影 |
| 小碎件（散落小纸片、小邮票、小点）看起来像脏点 | 尺寸 < 0.03 m 的随机小物在 1200 px 下会读成噪点：要么删掉，要么放大并给足对比/阴影 |
| 小物贴地“发飘” | 在底部垫一片 `(r, r, 0.004)` 的浅灰蓝扁椭球当接触阴影（`z = 地面 + 0.002`） |
| 渲染报错 | 引擎回退 CYCLES（48 采样）并打印错误；检查 modifiers 是否被 `export_apply` 处理 |

## 7. 本次新增已验证配方（Xmas cake 场景实测，486 对象 / 29 s 建完）

### 7.1 放样 loft：任意环序列 → 闭合曲面（滴落糖霜裙边、波浪裙边圣诞树层）

```python
def loft(name, rings, mat, cap_top=False, cap_bottom=False, angle=50):
    """rings = [[Vector, ...], ...] 每环点数相同；cap 用扇形三角封口 + recalc_face_normals"""
    bm = bmesh.new()
    vr = [[bm.verts.new(v) for v in ring] for ring in rings]
    n = len(rings[0])
    for a, b in zip(vr[:-1], vr[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    def fan(ring, flip):
        c = sum((v.co for v in ring), Vector()) / len(ring)
        cv = bm.verts.new(c)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((ring[j], ring[i], cv) if flip else (ring[i], ring[j], cv))
    if cap_top: fan(vr[0], False)
    if cap_bottom: fan(vr[-1], True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat)
    for ob in bpy.context.view_layer.objects: ob.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    try: bpy.ops.object.shade_auto_smooth(angle=math.radians(angle))
    except Exception as e: print("loft smooth:", e)
    return o

# 滴落糖霜：z(θ) = z_top - s*(z_top - (z_base - 0.02 - Σ L_k*exp(-(Δθ/σ_k)^2)))，r(s)=R + 0.036*sin(pi*s) - 0.027*s^4
# 波浪裙边锥：r = R*(0.10+0.90*s^0.9)*(1+amp*s*cos(9θ))，z = z_top - h*s - 0.018*s*cos(9θ)
```

### 7.2 三棱柱 / 山墙 `add_prism`（沿 Y 拉伸的 XZ 多边形）

```python
def add_prism(name, pts_xz, y0, y1, mat, bevel=0.0, segs=2):
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in pts_xz]
    b = [bm.verts.new((x, y1, z)) for x, z in pts_xz]
    bm.faces.new(a); bm.faces.new(list(reversed(b)))
    for i in range(len(pts_xz)):
        j = (i + 1) % len(pts_xz)
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    me.materials.append(mat)
    if bevel > 0:
        m = o.modifiers.new("Bevel", 'BEVEL'); m.width = bevel; m.segments = segs
    return o
```

### 7.3 局部坐标建组 → 整体摆放（木屋/雪橇先按本地坐标搭，再一次平移+偏航）

```python
def place_group(objs, origin, yaw_deg):
    M = Matrix.Translation(Vector(origin)) @ Matrix.Rotation(math.radians(yaw_deg), 4, 'Z')
    for o in objs:
        o.matrix_basis = M @ o.matrix_basis   # 用 matrix_basis：新建对象刚设置完 loc/rot 时 matrix_world 可能还没刷新
```

- 带旋转的椭球做贴地影：`s = add_sphere(...); s.rotation_euler = (0, 0, yaw)`
- 悬挂小件（花环/雪橇雪花纹/窗格）用 3 根旋转 0°/60°/120° 的细长圆角盒交叉即成雪花；圆环 `add_torus(rot=(pi/2,0,0))` 贴门面
- 场景 486 对象（含 96 段圆柱、72 段 loft、每件带 Bevel + Smooth by Angle）整份脚本含渲染/GLB 导出约 30 s；EEVEE 1200×1200 约 1–2 s
