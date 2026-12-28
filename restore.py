"""Restore Harvest from local GitHub Release assets, with no network or extra packages.

Requires Python 3.10 or later. Run "python restore.py --help" for options.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from contextlib import ExitStack, nullcontext
from pathlib import Path, PureWindowsPath

BASE = Path(__file__).resolve().parent
PROJECT = "动画片/巨物目击/第二架_收网/"
V02 = PROJECT + "丰收_样片_v02/"
MODEL = PROJECT + "巨蛛造型_v12/足节校正_v12.1/05_捕网蛛_v12.1.blend"
PLAYER = {V02 + n for n in (
    "逐帧看片.html", "output/第二架Ⅱ_丰收_样片_v02.mp4",
    "review/final/contact.jpg", "review/巨蛛换足_双屏对照.mp4",
)}
EDIT = PLAYER | {V02 + n for n in (
    "work/online.mkv", "work/audio/soundtrack_source.wav",
    "filtergraphs/finish.ffgraph", "render-plan.json",
)}
CHOICES = {"full": None, "model": {MODEL}, "player": PLAYER, "edit": EDIT}
BLOCK = 2 * 1024 * 1024


def checked_path(name: str) -> str:
    parts = name.split("/")
    if (not name or "\\" in name or ":" in name or "\x00" in name
            or any(p in ("", ".", "..") or p.endswith((" ", "."))
                   or PureWindowsPath(p).is_reserved() for p in parts)):
        raise ValueError(f"Unsafe archive path {name!r}")
    return name


def sources(row):
    if "zip" in row:
        return [row["zip"]]
    if "raw" in row:
        return [row["raw"]]
    return row["parts"]


def integrity(row, chunks, name, dest=None):
    count = 0
    h = hashlib.sha256()
    for chunk in chunks:
        count += len(chunk)
        if count > row["bytes"]:
            raise ValueError(f"Unexpected extra bytes in {name}")
        h.update(chunk)
        if dest is not None:
            dest.write(chunk)
    if count != row["bytes"] or h.hexdigest() != row["sha256"]:
        raise ValueError(f"Size or SHA-256 mismatch for {name}")


def data_chunks(paths):
    for path in paths:
        with path.open("rb") as file:
            yield from iter(lambda: file.read(BLOCK), b"")


def member_chunks(row, src, stack, opened):
    if "zip" not in row:
        yield from data_chunks(src / n for n in sources(row))
        return
    name = row["zip"]
    if name not in opened:
        opened[name] = stack.enter_context(zipfile.ZipFile(src / name))
    with opened[name].open(row["path"], "r") as stream:
        yield from iter(lambda: stream.read(BLOCK), b"")


def run(args):
    manifest = json.loads((BASE / "archive.json").read_text("utf-8"))
    rows = manifest["files"]
    if (manifest["schema"] != 1 or manifest["version"] != "v2.0.0"
            or manifest["file_count"] != len(rows)
            or manifest["bytes"] != sum(r["bytes"] for r in rows)
            or len({checked_path(r["path"]).casefold() for r in rows}) != len(rows)):
        raise ValueError("Invalid or duplicate entries in archive.json")
    pick = CHOICES[args.preset]
    if pick is not None:
        rows = [r for r in rows if r["path"] in pick]
        if {r["path"] for r in rows} != pick:
            raise ValueError("Missing entry for this preset")
    names = sorted({n for r in rows for n in sources(r)})
    if any(not re.fullmatch(r"Harvest-[A-Za-z0-9_.-]+", n)
           or n not in manifest["assets"] for n in names):
        raise ValueError("Invalid asset name")
    if args.list:
        print("\n".join(names))
        return
    src = args.archives.resolve()
    out = None if args.check_only else args.out.absolute()
    if out is not None and (out.exists() or out.is_symlink()):
        raise FileExistsError(f"Select a new output directory. Already exists: {out}")
    missing = [n for n in names if not (src / n).is_file()]
    if missing:
        raise FileNotFoundError("Missing release assets:\n" + "\n".join(missing))
    for i, name in enumerate(names, 1):
        print(f"[{i}/{len(names)}] {name}", flush=True)
        integrity(manifest["assets"][name], data_chunks([src / name]), name)
    if out is not None:
        out.mkdir(parents=True, exist_ok=False)
        out = out.resolve(strict=True)
        if pick is None:
            for folder in manifest["directories"]:
                (out / checked_path(folder)).mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        opened = {}
        for row in rows:
            path = row["path"]
            target = None if out is None else out / path
            if target is not None:
                target.parent.mkdir(parents=True, exist_ok=True)
                if not target.resolve().is_relative_to(out):
                    raise ValueError(f"Output outside destination for {path}")
            writer = nullcontext() if target is None else target.open("xb")
            with writer as dest:
                integrity(row, member_chunks(row, src, stack, opened), path, dest)
    print(f"Verified {len(rows):,} files, {sum(r['bytes'] for r in rows):,} bytes.")
    if out is not None:
        print(f"Restored to {out}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, default=BASE,
                        help="Local release files (default: next to this script)")
    parser.add_argument("--preset", choices=CHOICES, default="full")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--list", action="store_true", help="Print required asset names")
    mode.add_argument("--check-only", action="store_true", help="Verify without extracting")
    mode.add_argument("--out", type=Path, help="New directory. Existing paths are refused.")
    try:
        run(parser.parse_args())
    except (ValueError, OSError, KeyError, zipfile.BadZipFile) as error:
        sys.exit(f"Archive error: {error}")


if __name__ == "__main__":
    main()
