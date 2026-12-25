"""b3d_detail — fine-detail helpers for StyleWork blender-3d-builder.

Wraps MIT scripts from EL4CTEO/blender-skills (bundled under scripts/fine/).
Every helper runs inside the *live* Blender process (call it from execute_code) and
prints one JSON line prefixed `DETAIL ` so BUILD_SUMMARY-style parsing still works.

    import b3d_detail as D
    D.smart_material(objects=["KIT_Body"], wear=0.45, grime=0.35, dust=0.25)
    D.apply_stack(objects=["KIT_Body"], preset="render", width=0.008, segments=4, apply=True)
    D.turntable(objects=["KIT_Body"], rig="studio", frames=1, lens=85.0, backdrop=False)
    D.camera_frame(objects=["KIT_Body"], create="B3D_Cam", activate=True, lens=50.0)
    D.gn_builder(spec={...}, apply_to="KIT_Body")
    D.qa_check(objects=["KIT_Body"])

Generic entry point:
    D.run_tool("smart_material", objects=["Cube"], wear=0.5)
"""
import importlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FINE_DIR = os.path.join(HERE, "fine")
if FINE_DIR not in sys.path:
    sys.path.insert(0, FINE_DIR)

TOOLS = {
    # PBR / detail
    "smart_material": "smart_material",
    "bake_maps": "bake_maps",
    # hard-surface / procedural / lookdev
    "apply_stack": "apply_stack",
    "gn_builder": "gn_builder",
    "turntable": "turntable",
    "camera_frame": "camera_frame",
    "reference_compare": "reference_compare",
    # QA / cleanup
    "qa_check": "qa_check",
    "auto_retopo": "auto_retopo",
    "uv_pack": "uv_pack",
    "texel_density": "texel_density",
}


def run_tool(tool, **kwargs):
    """Import <fine>/<tool>.py, call its run(**kwargs), print a DETAIL line, return the dict."""
    if tool not in TOOLS:
        raise KeyError("unknown detail tool %r (available: %s)" % (tool, ", ".join(sorted(TOOLS))))
    module = importlib.import_module(TOOLS[tool])
    module = importlib.reload(module)   # Blender caches modules across calls
    runner = getattr(module, "run", None)
    if runner is None:
        raise RuntimeError("%s has no run() function" % TOOLS[tool])
    result = runner(**kwargs)
    try:
        line = json.dumps({"tool": tool, "result": result}, ensure_ascii=False, default=str)
    except Exception:
        line = json.dumps({"tool": tool, "result": str(result)}, ensure_ascii=False)
    print("DETAIL " + line)
    return result


def smart_material(objects=None, **kwargs):
    """Edge wear / cavity grime / top dust / rust / roughness breakup on existing materials."""
    return run_tool("smart_material", objects=objects, **kwargs)


def bake_maps(objects=None, **kwargs):
    """Bake maps (bake_maps.run(low=None, high=None, maps=None, res=2048, ...))."""
    return run_tool("bake_maps", objects=objects, **kwargs)


def apply_stack(objects=None, **kwargs):
    """Hard-surface modifier stack: booleans -> Bevel -> WeightedNormal (preset midpoly/subd/render)."""
    return run_tool("apply_stack", objects=objects, **kwargs)


def gn_builder(**kwargs):
    """Build a geometry/shader/compositor node tree from a compact JSON spec.

    kwargs: spec=<dict>, apply_to=<object name>, set=["Density=20"], describe_types=["GeometryNode..."].
    """
    return run_tool("gn_builder", **kwargs)


def turntable(objects=None, **kwargs):
    """Look-dev rig: LD_Lookdev collection, studio/hdri/both lights, LD_Cam, optional backdrop/turntable."""
    return run_tool("turntable", objects=objects, **kwargs)


def camera_frame(objects=None, **kwargs):
    """Check/fit a camera to the subject bounds (camera_frame.run(objects, camera=None, create=None, ...))."""
    return run_tool("camera_frame", objects=objects, **kwargs)


def qa_check(objects=None, **kwargs):
    """Mesh QA. objects=None -> ALL mesh objects in the active scene (except LD_* lookdev helpers)."""
    if objects is None:
        try:
            import bpy as _bpy
            objects = [o.name for o in _bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith("LD_")]
        except Exception:
            objects = None
    return run_tool("qa_check", objects=objects, **kwargs)


def auto_retopo(objects=None, **kwargs):
    return run_tool("auto_retopo", objects=objects, **kwargs)


def uv_pack(objects=None, **kwargs):
    return run_tool("uv_pack", objects=objects, **kwargs)


def texel_density(objects=None, **kwargs):
    return run_tool("texel_density", objects=objects, **kwargs)


def compare_reference(ref=None, objects=None, **kwargs):
    """Silhouette IoU + aspect check against a reference image/mask (own MIT module fine/reference_compare.py).

    kwargs: camera=None, mask=None, iou_min=0.75, aspect_tol=0.08, out_dir=None, size=320, bg_tol=0.06, tag="compare".
    Writes <out_dir>/<tag>_compare.png (reference | ref mask | model mask | overlay) and returns metrics dict.
    """
    return run_tool("reference_compare", ref=ref, objects=objects, **kwargs)
