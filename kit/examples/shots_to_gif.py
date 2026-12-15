"""Turn the native-resolution frames a Godot recording saved (f00000.png ...) into a GIF and a contact sheet.

    python examples/shots_to_gif.py <shots_dir> <out.gif> [--scale 3] [--from 0] [--to 99999] [--every 1]
Frames are 50 fps when the game ran with --fixed-fps 50. Lights blend colours, so a recording with lights can hold
more than 256 colours: then the GIF palette is built from the most used colours (reported), never dithered.
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))

from PIL import Image

from pxkit.preview import save_gif, upscale


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shots")
    ap.add_argument("out")
    ap.add_argument("--scale", type=int, default=3)
    ap.add_argument("--from", dest="start", type=int, default=0)
    ap.add_argument("--to", type=int, default=99999)
    ap.add_argument("--every", type=int, default=1)
    a = ap.parse_args()
    files = sorted(Path(a.shots).glob("f*.png"))[a.start:a.to:a.every]
    frames = [Image.open(f).convert("RGB") for f in files]
    if not frames:
        sys.exit("no frames in " + a.shots)
    ms = 20 * a.every
    try:
        save_gif(frames, Path(a.out), ms=ms, scale=a.scale)
        print(f"{a.out}: {len(frames)} frames, exact palette")
    except ValueError:
        count = Counter()
        for f in frames:
            count.update(dict((c, n) for n, c in f.getcolors(maxcolors=1 << 20)))
        top = [c for c, _ in count.most_common(256)]
        pal = Image.new("P", (1, 1))
        pal.putpalette([v for c in top for v in c] + [0] * (768 - 3 * len(top)))
        big = [upscale(f, a.scale).quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
        big[0].save(a.out, save_all=True, append_images=big[1:], duration=ms, loop=0, disposal=1, optimize=False)
        print(f"{a.out}: {len(frames)} frames, {len(count)} colours (lights) mapped to the 256 most used")


if __name__ == "__main__":
    main()
