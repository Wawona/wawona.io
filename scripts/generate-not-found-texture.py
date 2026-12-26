#!/usr/bin/env python3
"""Prepare the existing 404 face as a compact, synchronously decoded texture.

No rasterized cube frames: the GPU still projects, lights and rotates the real
geometry. The original bitmap and licensed Inter source stay in the repository.
Generation needs Pillow 13.0.0 with WOFF2/FreeType; --check is stdlib only.
"""
from pathlib import Path
import argparse
import base64
import hashlib
import itertools
import json

ROOT = Path(__file__).resolve().parents[1]
FACE = ROOT / "static/images/404/face.webp"
FONT = ROOT / "static/fonts/vendor/UcCo3FwrK3iLTcviYwY.woff2"
OUTPUT = ROOT / "data/not-found-texture.json"
SIZE = 512


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inputs():
    return {
        "faceSha256": digest(FACE.read_bytes()),
        "fontSha256": digest(FONT.read_bytes()),
        "size": SIZE,
    }


def generate():
    from PIL import Image, ImageDraw, ImageFont, __version__
    assert __version__ == "13.0.0"
    im = Image.new("RGBA", (SIZE, SIZE))
    with Image.open(FACE) as face:
        scale = min(SIZE * .86 / face.width, SIZE * .58 / face.height)
        w, h = round(face.width * scale), round(face.height * scale)
        resized = face.convert("RGBA").resize((w, h), Image.Resampling.BILINEAR)
        im.alpha_composite(resized, (round((SIZE - w) / 2), round(SIZE * .06)))
    draw = ImageDraw.Draw(im)
    for text, size, weight, y in (
        ("404", int(SIZE * .11), 700, SIZE * .78),
        ("Page not found", int(SIZE * .065), 600, SIZE * .9),
    ):
        font = ImageFont.truetype(str(FONT), size)
        font.set_variation_by_axes([32, weight])
        draw.text((SIZE / 2 + 2, y + 2), text, font=font, fill="#121212", anchor="mm")
        draw.text((SIZE / 2, y), text, font=font, fill="#ffffff", anchor="mm")
    indexed = im.quantize(colors=128, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    # The pixels may have transparent colours; preserve RGBA, not just RGB.
    palette = bytearray(128 * 4)
    indexes = indexed.tobytes()
    rgba = indexed.convert("RGBA").tobytes()
    for i, index in enumerate(indexes):
        palette[index * 4:index * 4 + 4] = rgba[i * 4:i * 4 + 4]
    encoded = bytearray()
    for index, run in itertools.groupby(indexes):
        n = sum(1 for _ in run)
        while n > 255:
            encoded.extend((255, index))
            n -= 255
        encoded.extend((n, index))
    payload = bytes(palette + encoded)
    result = dict(inputs(), paletteSize=128, bytes=len(payload), sha256=digest(payload),
                  base64=base64.b64encode(payload).decode("ascii"))
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n")


def check():
    result = json.loads(OUTPUT.read_text())
    for name, value in inputs().items():
        assert result[name] == value, f"{name}: regenerate 404 texture"
    payload = base64.b64decode(result["base64"], validate=True)
    assert len(payload) == result["bytes"] and digest(payload) == result["sha256"]
    assert result["paletteSize"] == 128
    pixels = payload[128 * 4:]
    assert len(pixels) % 2 == 0 and all(pixels[i] for i in range(0, len(pixels), 2))
    assert sum(pixels[::2]) == SIZE * SIZE and all(i < 128 for i in pixels[1::2])
    print("404 face inputs, texture digest and bounded decode: PASS")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    if not parser.parse_args().check:
        generate()
    check()
