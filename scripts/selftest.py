"""Test this copy of the skill with Blender's own executable and synthetic studies.

blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
    -P scripts/selftest.py -- --out NEW_DIRECTORY [--no-render | --turns]
"""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

import bpy


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="New directory. Do not create it first.")
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--no-render", action="store_true", help="Skip the Cycles PNG only.")
    choice.add_argument("--turns", action="store_true", help="Probe independent cheek width/depth and render the registered matrix.")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if not bpy.app.background or bpy.data.filepath or bpy.data.is_dirty:
        parser.error("Use a clean -b --factory-startup session without an input .blend file.")

    scripts = Path(__file__).resolve().parent
    out = args.out.expanduser().absolute()
    try:
        out.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        parser.error(f"Output already exists. Choose a NEW directory for --out: {out}")
    out = out.resolve()
    report = dict(blender=bpy.app.version_string, python=sys.version.split()[0],
                  platform=sys.platform, status="failed", steps={})
    env = dict(os.environ, OMP_NUM_THREADS="2", OPENBLAS_NUM_THREADS="1",
               MKL_NUM_THREADS="1", VECLIB_MAXIMUM_THREADS="1")

    def run(tool, *options, blend=None, tag=""):
        name = tool + ".py"
        script = scripts / name
        cmd = [bpy.app.binary_path, "-b", "--factory-startup", "--disable-autoexec",
               "--offline-mode", "-t", "2", "--python-exit-code", "1"]
        if blend:
            cmd.append(str(out / blend))
        cmd.extend(["-P", str(script), "--", *options])
        print(f"Checking {name} ...", flush=True)
        log = out / (tool + tag + ".log")
        with log.open("xb") as stream:
            result = subprocess.run(cmd, cwd=out, env=env, stdin=subprocess.DEVNULL,
                                    stdout=stream, stderr=subprocess.STDOUT,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if result.returncode:
            hint = " Try --no-render in a new directory to isolate rendering." if tool == "proof" else ""
            raise RuntimeError(f"{name} exited with {result.returncode}. See {log.name}.{hint}")

    def read(name):
        return json.loads((out / name).read_text(encoding="utf-8"))

    step = "runtime"
    try:
        if not bpy.app.binary_path or not bpy.app.build_options.cycles:
            raise RuntimeError("Use a complete Blender desktop build with Cycles, even for --no-render.")
        # The head and section scripts use the NumPy included in Blender.
        import numpy
        report["numpy"] = numpy.__version__
        files = {entry.name for entry in scripts.iterdir() if entry.is_file()}
        for name in ("start", "audit", "head_lab", "sections", "proof", "assemble", "pick", "compare", "face_probe"):
            if name + ".py" not in files:
                raise FileNotFoundError(f"Missing scripts/{name}.py. Check spelling, case and package contents.")
        report["steps"][step] = "passed"

        step = "study"
        run("start", "--out", "study.blend", "--style", "academy", "--hair", "bob")
        run("audit", "--mesh", "Head", "--mesh", "Palm.L", "--self", "--rig", "Landmarks",
            "--wrist", "Forearm.L", "--bones", "Hand.L", "--expect-scene", "Astra • shape study",
            "Front", "--expect-collection", "04 Outfit", "on", "--strict", "--out", "audit.json",
            blend="study.blend")
        audit = read("audit.json")
        if audit["flags"] or audit["assets"]["external_candidates"]:
            raise RuntimeError("Review audit.json for study geometry or external file warnings.")
        report["study_head_vertices"] = audit["frames"][0]["meshes"]["Head"]["v"]
        report["steps"][step] = "passed"

        step = "head"
        run("head_lab", "--out", "head.blend", "--draft", "--stone")
        run("sections", "--front=-Y", "--up=Z", "--out", "sections", blend="head.blend")
        sections = read("sections.json")
        if (read("head.json")["version"] != 1 or sections["axes"][0][0] != 1
                or not (out / "sections.svg").stat().st_size
                or not all(sections["rows"][str(z)]["width"] > 0 for z in (0, 20, 40, 60, 80))):
            raise RuntimeError("Check head.json and sections.json for missing measurements.")
        report["eye_chin_mm"] = round(sections["eye_chin"] * 1000, 3)
        report["steps"][step] = "passed"

        step = "render"
        if args.no_render:
            report["steps"][step] = "skipped"
        else:
            run("proof", "--collection", "Character", "--views", "front", "--mode", "beauty",
                "--samples", "4", "--size", "384", "--images-only", "--out", "preview", blend="study.blend")
            png = (out / "preview/01_front.png").read_bytes()
            if (png[:8] != b"\x89PNG\r\n\x1a\n" or png[16:24] != struct.pack(">2I", 384, 384)
                    or png[-8:-4] != b"IEND" or read("preview/camera.json")["engine"] != "CYCLES"):
                raise RuntimeError("Invalid preview. Check proof.log and preview/01_front.png.")
            report["steps"][step] = "passed"
        if args.turns:
            step = "turns"
            run("face_probe", "--out", "probe.blend", blend="head.blend")
            takes = []
            labels = ("A Base", "B Width", "C Depth", "D Width back", "E Taper")
            for frame, label in enumerate(labels, 1):
                folder = "views_" + label[0]
                camera = (["--views", "front,turn35,turn45,side", "--size", "352",
                           "--focus", "Head", "--mode", "beauty", "--samples", "6", "--margin", "1.10"]
                          if frame == 1 else ["--match", "views_A/camera.json"])
                run("proof", *camera, "--frame", str(frame), "--images-only", "--out", folder,
                    blend="probe.blend", tag="_" + label[0])
                takes.extend(["--take", label, folder])
            run("compare", *takes, "--allow-frame", "--out", "turns.png")
            if not (out / "turns.png").is_file():
                raise RuntimeError("Missing PNG sheet. See compare.log.")
            report["steps"][step] = "passed"
        report["status"] = "passed"
    except Exception as exc:
        report["steps"][step] = "failed"
        report["error"] = str(exc)
        raise
    finally:
        with (out / "report.json").open("x", encoding="utf-8") as stream:
            json.dump(report, stream, indent=2, ensure_ascii=False)
        print("SELFTEST", report["status"], report["steps"], out / "report.json", flush=True)


if __name__ == "__main__":
    main()
