#!/usr/bin/env python3
"""Draws toys from several angles with the site's own renderer, so shapes can be checked by eye.

    python3 scripts/contact_sheet.py                     # every toy -> _preview/contact_sheet.png
    python3 scripts/contact_sheet.py nom skid -o x.png   # just these toys
    options: -s SCALE (default 3), -c COLUMNS of toys (default 1), -a yaw,yaw,...  (radians)

Needs numpy, Pillow and node.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SPRITES = ROOT / "assets" / "sprites"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("toys", nargs="*")
    ap.add_argument("-o", "--out", default=str(ROOT / "_preview" / "contact_sheet.png"))
    ap.add_argument("-s", "--scale", type=int, default=3)
    ap.add_argument("-c", "--columns", type=int, default=1)
    ap.add_argument("-a", "--angles", default="0.6,-0.6,1.57,3.6")
    args = ap.parse_args()
    manifest = json.loads((SPRITES / "toys.json").read_text())
    names = args.toys or list(manifest)
    yaws = [float(a) for a in args.angles.split(",")]

    with tempfile.TemporaryDirectory() as tmp:
        def part(meta):
            img = Image.open(SPRITES / f"{meta['name']}.png").convert("RGBA")
            raw = Path(tmp) / f"{meta['name']}.rgba"
            raw.write_bytes(img.tobytes())
            return {"raw": str(raw), "width": img.width, "height": img.height, "meta": meta}

        job = {
            "poses": [{"yaw": y, "pitch": 0, "roll": 0} for y in yaws],
            "toys": [{k: part(m) for k, m in manifest[n].items()} for n in names],
        }
        (Path(tmp) / "job.json").write_text(json.dumps(job))
        out = Path(tmp) / "out.rgba"
        run = subprocess.run(
            ["node", str(ROOT / "scripts" / "render_toys.mjs"), str(Path(tmp) / "job.json"), str(out)],
            check=True, capture_output=True, text=True,
        )
        stage = int(run.stdout)
        frames = np.frombuffer(out.read_bytes(), np.uint8).reshape(len(names), len(yaws), stage, stage, 4)

    pad = 9  # the stage has a wide empty margin; crop it
    cell = (stage - 2 * pad) * args.scale
    rows = -(-len(names) // args.columns)
    sheet = Image.new("RGBA", (cell * len(yaws) * args.columns, (cell + 18) * rows), (74, 130, 216, 255))
    draw = ImageDraw.Draw(sheet)
    for i, name in enumerate(names):
        x0, y0 = (i % args.columns) * cell * len(yaws), (i // args.columns) * (cell + 18)
        for j in range(len(yaws)):
            tile = Image.fromarray(frames[i, j]).crop((pad, pad, stage - pad, stage - pad))
            tile = tile.resize((cell, cell), Image.NEAREST)
            sheet.alpha_composite(tile, (x0 + j * cell, y0 + 18))
        draw.rectangle((x0, y0, x0 + cell * len(yaws) - 1, y0 + 17), fill=(16, 20, 46, 255))
        draw.text((x0 + 6, y0 + 3), name, fill=(255, 255, 225, 255))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(args.out)
    print(args.out, sheet.size)


if __name__ == "__main__":
    main()
