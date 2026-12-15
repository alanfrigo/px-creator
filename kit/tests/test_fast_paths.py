"""Fast-path equivalence checks. Run: python -I tests/test_fast_paths.py"""
import random
import tempfile
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PIL import Image

from pxkit.draw import stamp
from pxkit.preview import save_gif
from pxkit.validate import _looks_upscaled, check_capture, check_image


def slow_stamp(dst, part, ox, oy):
    for y in range(part.height):
        for x in range(part.width):
            c = part.getpixel((x, y))
            if c[3] and 0 <= ox + x < dst.width and 0 <= oy + y < dst.height:
                dst.putpixel((ox + x, oy + y), c)


def slow_capture(img, scale, name):
    for y in range(0, img.height - scale + 1, scale):
        for x in range(0, img.width - scale + 1, scale):
            first = img.getpixel((x, y))
            if any(img.getpixel((x + dx, y + dy)) != first
                   for dy in range(scale) for dx in range(scale)):
                return [f"{name}: block at ({x},{y}) is not uniform"]
    return []


def main():
    rng = random.Random(93)
    for ox, oy in [(-4, -3), (0, 0), (5, 4), (30, 30), (-30, -30)]:
        dst = Image.new("RGBA", (9, 8), (1, 2, 3, 255))
        part = Image.new("RGBA", (7, 6))
        for y in range(part.height):
            for x in range(part.width):
                part.putpixel((x, y), (rng.randrange(256), rng.randrange(256), rng.randrange(256), rng.choice((0, 255))))
        expected = dst.copy()
        slow_stamp(expected, part, ox, oy)
        stamp(dst, part, ox, oy)
        assert dst.tobytes() == expected.tobytes()

    for w, h in [(8, 6), (9, 7), (1, 1), (10, 8)]:
        src = Image.new("RGBA", (w, h))
        for y in range(h):
            for x in range(w):
                src.putpixel((x, y), (rng.randrange(4), rng.randrange(4), 0, 255))
        up = src.resize((w * 2, h * 2), Image.Resampling.NEAREST)
        assert _looks_upscaled(up)
        odd = Image.new("RGBA", (w * 2 + 1, h * 2 + 1))
        odd.paste(up)
        assert _looks_upscaled(odd)
        px = up.load()
        px[0, 0] = (255, 0, 255, 255)
        px[1, 0] = (0, 255, 0, 255)
        assert not _looks_upscaled(up)

    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "capture.png"
        native = Image.new("RGB", (4, 3))
        for y in range(3):
            for x in range(4):
                native.putpixel((x, y), (x * 30, y * 40, 15))
        scaled = native.resize((12, 9), Image.Resampling.NEAREST)
        scaled.save(p)
        assert check_capture(p, 3) == slow_capture(scaled, 3, p.name)
        scaled.putpixel((1, 1), (255, 0, 0))
        scaled.save(p)
        assert check_capture(p, 3) == slow_capture(scaled, 3, p.name)

        palette = {(0, 0, 0), (10, 20, 30)}
        for bad in [(11, 12, 13, 255), (0, 0, 0, 128)]:
            im = Image.new("RGBA", (5, 4), (0, 0, 0, 0))
            im.putpixel((3, 1), bad)
            rep = {"errors": [], "warnings": []}
            check_image("x.png", im, (5, 4), palette, "vfx", rep)
            assert len(rep["errors"]) == 1 and "(3,1)" in rep["errors"][0]

        too_many = Image.new("RGB", (17, 16))
        for y in range(16):
            for x in range(17):
                too_many.putpixel((x, y), (x * 16, y * 16, (x + y * 17) % 256))
        try:
            save_gif([too_many], Path(td) / "too-many.gif")
        except ValueError:
            pass
        else:
            raise AssertionError(">256 colours must fail")
        area = Image.new("RGB", (16, 16))
        for y in range(16):
            for x in range(16):
                i = y * 16 + x
                area.putpixel((x, y), (i, i, i))
        save_gif([area], Path(td) / "all-colours.gif", scale=2)
    print("FAST PATHS OK")


if __name__ == "__main__":
    main()
