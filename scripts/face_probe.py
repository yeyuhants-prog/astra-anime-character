"""Build the five-variant probe from the default synthetic head_lab.py study.

Run through selftest.py --turns. Never adapt the study masks by index to
another mesh. These coordinates refer exclusively to this generator's profile.
"""
import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np


def ramp(start, stop, value):
    t = np.clip((value - start) / (stop - start), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path)
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    dest = a.out.expanduser().resolve()
    if dest.suffix.lower() != ".blend" or dest.exists():
        p.error("Choose a new .blend filename.")
    scene = bpy.context.scene
    obj = scene.objects.get("Head")
    if (not bpy.app.background or not bpy.data.filepath or scene.name != "Head Lab"
            or obj is None or obj.type != "MESH" or obj.data.shape_keys
            or "study_parameters" not in obj or "Head study" not in scene.objects):
        p.error("Use only the fresh sample from selftest.py --turns.")
    spec = json.loads(obj["study_parameters"])
    if (spec.get("version"), spec.get("height_mm"), spec.get("eye_down")) != (1, 221.0, 0.0):
        p.error("This probe targets the unmodified study head. Run selftest.py --turns.")
    unit = spec["height_mm"] / 134000.0
    co = np.empty((len(obj.data.vertices), 3), dtype=np.float32)
    obj.data.vertices.foreach_get("co", co.ravel())
    x, y, z = (co / unit).T
    v = 1000.0 - z
    ax = np.abs(x)
    # Fade below the eye and above the chin. A zero central strip protects
    # the lips and nose. The back of the skull and the neck remain at rest.
    band = ramp(124, 141, v) * ramp(164, 148, v)
    width = band * ramp(12, 31, ax) * ramp(22, 2, y)
    depth = band * ramp(10, 23, ax) * ramp(46, 33, ax) * ramp(-7, -37, y)
    if min(width.max(), depth.max()) < 0.70:
        raise ValueError("Unexpected profile. No output saved.")
    # B-D exaggerate the error. E keeps D's width, but trades the deep
    # flat-topped patch for a broad, light, continuously tapered profile.
    t = np.clip((v - 124) / 40.0, 0.0, 1.0)
    soft = (np.sin(np.pi*t)**2 * ramp(10, 26, ax)
            * ramp(52, 26, ax) * ramp(4, -38, y))
    # Width changes X only. Depth changes Y only. The original is never saved over.
    obj.shape_key_add(name="Basis")
    keys = []
    for name, axis, delta in (
            ("Width | 收下颊", 0, -np.sign(x) * width * 0.0048),
            ("Depth | 过深对照", 1, depth * 0.0038),
            ("Soft | 重排侧颊", 1, soft * 0.0011)):
        key = obj.shape_key_add(name=name, from_mix=False)
        pos = co.copy()
        pos[:, axis] += delta
        key.data.foreach_set("co", pos.ravel())
        keys.append(key)

    # Change one factor at a time. Prove by reading the projection.
    poses = (("A | Base", 0., 0., 0.), ("B | Width", 1., 0., 0.),
             ("C | Depth", 1., 1., 0.), ("D | Width back", .43, 1., 0.),
             ("E | Depth taper", .43, 0., 1.))
    for frame, (name, w, d, soft_amount) in enumerate(poses, 1):
        scene.timeline_markers.new(name, frame=frame)
        for key, value in zip(keys, (w, d, soft_amount)):
            key.value = value
            key.keyframe_insert(data_path="value", frame=frame)
    scene.frame_start, scene.frame_end = 1, len(poses)
    scene.frame_set(1)
    scene.render.use_stamp = False
    for other in bpy.context.selected_objects:
        other.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    obj.active_shape_key_index = 1
    scene["Study"] = "Frames 1-5: base, width, depth, partial width, softer depth. See references/decisions.md."
    # Check both keyed channels, including the result of switching back.
    for frame in (1, 2, 3, 4, 5, 1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        if any(abs(key.value - v) > 1e-5 for key, v in zip(keys, poses[frame-1][1:])):
            raise RuntimeError("Shape keys did not evaluate as requested.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), check_existing=False, compress=True)


if __name__ == "__main__":
    main()
