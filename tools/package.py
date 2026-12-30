"""Check the standalone skill and build its install ZIP with Python 3.9+.

Run from any directory. No Blender, Git API or network access is needed.
Use --check to compare a checkout with the published payload without writing.
"""
import argparse
import io
from pathlib import Path
import re
from urllib.parse import unquote
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
NAME = "astra-anime-character"
ARCHIVE = ROOT / (NAME + ".zip")


def collect():
    allowed = ["SKILL.md", "agents/openai.yaml", "LICENSE", "NOTICE.md"]
    for glob in ("scripts/*.py", "references/*.md", "references/examples/*.jpg"):
        allowed.extend(sorted(p.relative_to(ROOT).as_posix() for p in ROOT.glob(glob)))
    files = {}
    for rel in allowed:
        path = ROOT / rel
        if path.resolve() != path or path.is_symlink():
            raise ValueError(f"Not a regular payload path: {rel}")
        data = path.read_bytes()
        if not data:
            raise ValueError(f"Empty file: {rel}")
        if rel.endswith(".jpg"):
            if not data.startswith(b"\xff\xd8") or b"Exif\x00\x00" in data:
                raise ValueError(f"Check the image or remove private metadata: {rel}")
        else:
            text = data.decode("utf-8").replace("\r\n", "\n")
            if re.search(r"(?i)(?<![\w:])(?:[A-Z]:[\\/]|/(?:users|home)/[^$<\s]+/|\\\\[^\\\s]+\\Users\\)", text):
                raise ValueError(f"Machine-local path: {rel}")
            if rel.endswith(".py"):
                compile(text, rel, "exec")
            data = text.encode("utf-8")
        files[rel] = data
    if not files["SKILL.md"].startswith(f"---\nname: {NAME}\n".encode()):
        raise ValueError("SKILL.md header does not match the install directory.")
    for rel in [n for n in files if n.endswith(".md")] + ["README.md"]:
        text = (ROOT / rel).read_text(encoding="utf-8")
        for href in re.findall(r"\]\(([^)\n]+)\)", text):
            href = unquote(href.partition("#")[0])
            if not href or href.startswith(("https://", "http://", "mailto:")):
                continue
            target = (ROOT / rel).parent.joinpath(href).resolve().relative_to(ROOT).as_posix()
            if target not in files and not (rel == "README.md" and (ROOT / target).is_file()):
                raise ValueError(f"Link {href!r} in {rel} is missing from the distribution.")
    return files


def build(files):
    buf = io.BytesIO()
    with ZipFile(buf, "w") as z:
        for rel, data in sorted(files.items()):
            info = ZipInfo(f"{NAME}/{rel}", date_time=(2020, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            codec = ZIP_STORED if rel.endswith(".jpg") else ZIP_DEFLATED
            z.writestr(info, data, compress_type=codec, compresslevel=9)
    return buf.getvalue()


def check(data, files):
    with ZipFile(io.BytesIO(data)) as z:
        wanted = {f"{NAME}/{rel}": payload for rel, payload in files.items()}
        if sorted(z.namelist()) != sorted(wanted):
            raise ValueError("ZIP file list differs from the source tree.")
        for path, expected in wanted.items():
            if z.read(path) != expected:
                raise ValueError(f"ZIP differs from source: {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Only validate the existing ZIP.")
    args = parser.parse_args()
    files = collect()
    data = ARCHIVE.read_bytes() if args.check else build(files)
    check(data, files)
    if not args.check:
        if ARCHIVE.is_symlink():
            raise ValueError("Refusing to replace a symlink.")
        ARCHIVE.write_bytes(data)
    print(f"{ARCHIVE.name}: {len(files)} files, {len(data)} bytes. Contents match.")
