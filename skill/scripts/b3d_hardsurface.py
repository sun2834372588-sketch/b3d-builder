"""b3d_hardsurface.py — reusable hard-surface detail builders (own code, MIT).

Use inside a build script in the running Blender process (b3d_bridge execute_code), e.g.:

    import b3d_lib as B, b3d_hardsurface as HS
    W = B.material("clay_white", (0.78, 0.78, 0.765), rough=0.50)
    # flat flange ring on the front of a dome (normal -Y), with 8 dome rivets on its face
    HS.flange_ring("PortFlange", center=(0, -0.47, 1.35), r_in=0.20, r_out=0.34,
                   thickness=0.06, rivets=8, rivet_r=0.05, mat=W, normal="-Y")
    # 6 radial bolt heads around the waist ring (axis Z, radial outward)
    HS.bolt_ring("WaistBolts", center=(0, 0, 0.80), axis="Z", radius=0.548, count=6,
                 bolt_r=0.066, bolt_h=0.06, mat=W, radial=True, start_deg=-60)
    # 4 raised collars on a leg tube (axis Z)
    HS.collar_stack("LegRings", center=(-0.2, 0, 0.30), axis="Z", radius=0.083, count=4,
                    pitch=0.123, ring_h=0.028, ring_extra=0.012, mat=W)
    # hexagonal crown / nut
    HS.hex_cap("CrownNut", center=(0, 0, 2.08), axis="Z", radius=0.23, depth=0.11, mat=W)

All helpers create real mesh objects linked to the scene root collection, append `mat`
(a bpy material, e.g. from B.material()), return the list of created objects, and
name children as "<name>_rivet_00" / "<name>_bolt_00" / "<name>_ring_00" so the
object counts are visible in BUILD_SUMMARY / scene stats.

Normals / shading: new meshes are flat-shaded by default; set `smooth=True` for round
parts (rivets are smooth). Bevel widths are metric and small by default; keep the
hard-surface guide: primary edges 0.005–0.02 m, panel lines 0.001–0.003 m.
"""
import math

import bmesh
import bpy
from mathutils import Vector

_AXIS_ROT = {
    "Z": (0.0, 0.0, 0.0),
    "-Z": (math.pi, 0.0, 0.0),
    "Y": (-math.pi / 2, 0.0, 0.0),
    "-Y": (math.pi / 2, 0.0, 0.0),
    "X": (0.0, math.pi / 2, 0.0),
    "-X": (0.0, -math.pi / 2, 0.0),
}


def _axis_rot(axis):
    key = str(axis).upper()
    if key not in _AXIS_ROT:
        raise ValueError("axis must be one of %s, got %r" % (sorted(_AXIS_ROT), axis))
    return _AXIS_ROT[key]


def _axis_vec(axis):
    key = str(axis).upper()
    sign = -1.0 if key.startswith("-") else 1.0
    base = key[-1]
    return Vector((sign if base == "X" else 0.0, sign if base == "Y" else 0.0, sign if base == "Z" else 0.0))


def _link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _finish(me, name, loc, rot, mat, bevel=0.0, bevel_segs=2, smooth=False):
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.rotation_euler = rot
    if mat is not None:
        try:
            me.materials.append(mat)
        except Exception:
            pass
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if bevel and bevel > 0:
        md = ob.modifiers.new("Bevel", "BEVEL")
        md.width = float(bevel)
        md.segments = int(bevel_segs)
        try:
            md.limit_method = "ANGLE"
            md.angle_limit = math.radians(30)
        except Exception:
            pass
    return _link(ob)


def _recalc(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()


# --------------------------------------------------------------------------- ring / flange
def annulus(name, center=(0, 0, 0), r_out=0.35, r_in=0.22, thickness=0.06, mat=None,
            axis="Z", segments=64, bevel=0.008, bevel_segs=2):
    """Flat ring (annulus) with thickness along `axis`; local Z is the ring axis."""
    if r_in <= 0 or r_out <= r_in:
        raise ValueError("annulus needs 0 < r_in < r_out")
    n = int(segments)
    half = thickness / 2.0
    verts = []
    for zs in (-half, half):
        for rr in (r_out, r_in):
            for i in range(n):
                a = 2.0 * math.pi * i / n
                verts.append((rr * math.cos(a), rr * math.sin(a), zs))
    faces = []
    # loop index helpers: rings laid out as [outer_bottom, inner_bottom, outer_top, inner_top]
    ob, ib, ot, it = 0, n, 2 * n, 3 * n
    for i in range(n):
        j = (i + 1) % n
        faces.append((ob + i, ob + j, ot + j, ot + i))          # outer wall
        faces.append((ib + i, it + i, it + j, ib + j))          # inner wall
        faces.append((ot + i, ot + j, it + j, it + i))          # top annulus
        faces.append((ob + i, ib + i, ib + j, ob + j))          # bottom annulus
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    _recalc(me)
    return _finish(me, name, center, _axis_rot(axis), mat, bevel=bevel, bevel_segs=bevel_segs, smooth=False)


def _rivet(name, pos, normal_rot, r, height, mat, nseg=18, nring=10):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=nseg, v_segments=nring, radius=float(r))
    bmesh.ops.scale(bm, vec=Vector((1.0, 1.0, max(0.35, float(height) / float(r)))), verts=bm.verts[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return _finish(me, name, pos, normal_rot, mat, smooth=True)


def flange_ring(name, center=(0, 0, 0), normal="-Y", r_in=0.22, r_out=0.35, thickness=0.06,
                rivets=8, rivet_r=0.05, rivet_h=0.045, rivet_at=None, phase_deg=0.0,
                mat=None, axis=None, segments=64, bevel=0.008, rivet_radial_offset=None, **extra):
    """Annulus + evenly spaced dome rivets lying ON its visible face (toward `normal`).

    axis: the ring's thickness direction; defaults to the `normal` mapping.
    `normal` is used for the rivet protrusion direction; the ring itself is centered on `center`.
    `rivet_radial_offset`: radius to place rivets (default midpoint of r_in..r_out).
    Returns [ring, rivet0, rivet1, ...].
    """
    if axis is None:
        axis = str(normal).upper()
    created = []
    ring = annulus(name, center=center, r_out=r_out, r_in=r_in, thickness=thickness,
                   mat=mat, axis=axis, segments=segments, bevel=bevel)
    created.append(ring)
    if not rivets or int(rivets) <= 0:
        return created
    nrm_rot = _axis_rot(normal)
    # rotation from local +Z to `normal` as a quaternion for placing rivet centres
    from mathutils import Quaternion
    q = Vector((0, 0, 1)).rotation_difference(_axis_vec(normal))
    rim = rivet_radial_offset if rivet_radial_offset is not None else (r_in + r_out) / 2.0
    # build an orthonormal basis (u, v) perpendicular to the normal
    nv = _axis_vec(normal).normalized()
    ref = Vector((0, 0, 1)) if abs(nv.z) < 0.9 else Vector((1, 0, 0))
    u = nv.cross(ref).normalized()
    v = nv.cross(u).normalized()
    half = thickness / 2.0
    c = Vector(center)
    for i in range(int(rivets)):
        a = math.radians(float(phase_deg)) + 2.0 * math.pi * i / int(rivets)
        p = c + u * (rim * math.cos(a)) + v * (rim * math.sin(a)) + nv * (half + float(rivet_h) * 0.25)
        eul = q.to_euler()
        created.append(_rivet("%s_rivet_%02d" % (name, i), p, eul, rivet_r, rivet_h, mat))
    return created


# --------------------------------------------------------------------------- bolts
def bolt_ring(name, center=(0, 0, 0), axis="Z", radius=0.55, count=6, bolt_r=0.06, bolt_h=0.06,
              mat=None, radial=True, start_deg=0.0, embed=0.004, bevel=0.008, vertices=28, **extra):
    """Evenly spaced bolt heads (short cylinders) on a circle.

    radial=True : bolts sit around the Z axis of the object (circle in the plane perpendicular
                  to local Z) and point radially OUTWARD  (waist ring, dials, barrel bands).
    radial=False: bolts sit in a ring on a face and point along +local Z (flange bolts, face plates).
    Positions are angle = start_deg + i*360/count measured from local +X toward +Y.
    """
    out = []
    c = Vector(center)
    rot0 = _axis_rot(axis)
    for i in range(int(count)):
        a = math.radians(float(start_deg)) + 2.0 * math.pi * i / int(count)
        ca, sa = math.cos(a), math.sin(a)
        if radial:
            local_pos = Vector((radius * ca, radius * sa, 0.0))
            # bolt cylinder axis: radially outward
            dirv = Vector((ca, sa, 0.0))
            eul = dirv.to_track_quat("Z", "Y").to_euler()
            # NOTE: placed in the ring's local frame then rotated by rot0; for simplicity
            # radial bolts are built directly in world axes (axis must be Z for radial=True).
            if str(axis).upper() not in ("Z", "-Z"):
                raise ValueError("radial=True supports axis='Z' (or '-Z') only; rotate the parent collection instead")
            pos = c + Vector((local_pos.x, local_pos.y, local_pos.z if str(axis).upper() == "Z" else -local_pos.z))
            pos = pos + dirv * (float(bolt_h) / 2.0 - float(embed))
        else:
            local_pos = Vector((radius * ca, radius * sa, float(bolt_h) / 2.0 - float(embed)))
            pos = c + Vector(_euler_rotate(rot0, local_pos))
            eul = rot0
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=int(vertices),
                              radius1=float(bolt_r), radius2=float(bolt_r), depth=float(bolt_h))
        me = bpy.data.meshes.new("%s_bolt_%02d" % (name, i))
        bm.to_mesh(me)
        bm.free()
        out.append(_finish(me, "%s_bolt_%02d" % (name, i), pos, eul, mat, bevel=bevel, bevel_segs=2, smooth=False))
    return out


def _euler_rotate(eul, vec):
    """Rotate vector by an XYZ Euler tuple."""
    x, y, z = eul
    cx, sx = math.cos(x), math.sin(x)
    cy, sy = math.cos(y), math.sin(y)
    cz, sz = math.cos(z), math.sin(z)
    # Rz * Ry * Rx
    vx, vy, vz = vec
    vy, vz = vy * cx - vz * sx, vy * sx + vz * cx
    vx, vz = vx * cy + vz * sy, -vx * sy + vz * cy
    vx, vy = vx * cz - vy * sz, vx * sz + vy * cz
    return (vx, vy, vz)


# --------------------------------------------------------------------------- collars / caps
def collar_stack(name, center=(0, 0, 0), axis="Z", radius=0.083, count=4, pitch=0.123,
                 ring_h=0.028, ring_extra=0.012, mat=None, bevel=0.006, vertices=48, **extra):
    """`count` raised collars stacked along `axis` (telescoping leg tubes, handles, masts)."""
    out = []
    rot = _axis_rot(axis)
    dv = _axis_vec(axis).normalized()
    c = Vector(center)
    for i in range(int(count)):
        pos = c + dv * (i * float(pitch))
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=int(vertices),
                              radius1=float(radius) + float(ring_extra), radius2=float(radius) + float(ring_extra),
                              depth=float(ring_h))
        me = bpy.data.meshes.new("%s_ring_%02d" % (name, i))
        bm.to_mesh(me)
        bm.free()
        out.append(_finish(me, "%s_ring_%02d" % (name, i), pos, rot, mat, bevel=bevel, bevel_segs=2, smooth=True))
    return out


def hex_cap(name, center=(0, 0, 0), axis="Z", radius=0.23, depth=0.11, mat=None, bevel=0.012,
            vertices=6, **extra):
    """Hexagonal cap / nut / crown block (flat sides, chamfered edges)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=int(vertices),
                          radius1=float(radius), radius2=float(radius), depth=float(depth))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return [_finish(me, name, center, _axis_rot(axis), mat, bevel=bevel, bevel_segs=2, smooth=False)]


__all__ = ["annulus", "flange_ring", "bolt_ring", "collar_stack", "hex_cap"]
