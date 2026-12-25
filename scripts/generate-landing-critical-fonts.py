#!/usr/bin/env python3
"""Reproducibly derive two small mobile fallback faces from vendored Inter.

Run with fonttools 4.57.0 and brotli 1.1.0 to regenerate. --check uses only
the Python standard library and guards against stale copy/font inputs.
The original Inter download and OFL are retained in static/fonts/vendor.
"""
import argparse
import base64
import hashlib
import html
import io
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = ROOT / "static/fonts/vendor/UcCo3FwrK3iLTcviYwY.woff2"
LICENSE = ROOT / "static/fonts/vendor/inter-OFL.txt"
OUTPUT = ROOT / "data/landing-critical-fonts.json"
HOME = ROOT / "templates/homepage.html"
AXES = {"title": (620, [14, 32]), "subtitle": (400, 14)}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def copy_text():
    source = HOME.read_text()
    result = {}
    for name, tag, css in (("title", "h1", "lp-hero-title"), ("subtitle", "p", "lp-hero-sub")):
        match = re.search(rf'<{tag} class="[^"]*\b{css}\b[^"]*">(.*?)</{tag}>', source, re.S)
        if not match:
            raise ValueError(f"Cannot find {css} copy in {HOME}")
        result[name] = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", match[1])).split())
    return result


def generate():
    from fontTools import __version__
    from fontTools.subset import Options, Subsetter
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont

    assert __version__ == "4.57.0", f"Use fonttools 4.57.0, found {__version__}"
    result = {
        "source": SOURCE.relative_to(ROOT).as_posix(),
        "sourceSha256": digest(SOURCE.read_bytes()),
        "license": LICENSE.relative_to(ROOT).as_posix(),
        "faces": {},
    }
    for name, text in copy_text().items():
        weight, opsz = AXES[name]
        font = TTFont(SOURCE, recalcTimestamp=False)
        options = Options()
        options.layout_features = ["*"]
        options.name_IDs = ["*"]  # retain upstream copyright and license information
        subset = Subsetter(options=options)
        subset.populate(text=text)
        subset.subset(font)
        coords = {"wght": weight}
        if isinstance(opsz, (int, float)):
            coords["opsz"] = opsz
        font = instantiateVariableFont(font, coords, inplace=True)
        suffix = name.capitalize()
        family = "Wawona Hero " + suffix
        names = {
            1: family, 3: f"WawonaHero{suffix};DerivedInter4.001",
            4: family, 6: "WawonaHero" + suffix, 16: family,
        }
        for entry in font["name"].names:
            if entry.nameID in names:
                entry.string = names[entry.nameID].encode(entry.getEncoding())
        font.flavor = "woff2"
        font.recalcTimestamp = False
        buffer = io.BytesIO()
        font.save(buffer)
        data = buffer.getvalue()
        result["faces"][name] = {
            "text": text, "weight": weight, "opsz": opsz,
            "bytes": len(data), "sha256": digest(data),
            "base64": base64.b64encode(data).decode("ascii"),
        }
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n")


def check():
    result = json.loads(OUTPUT.read_text())
    assert result["source"] == SOURCE.relative_to(ROOT).as_posix()
    assert result["sourceSha256"] == digest(SOURCE.read_bytes())
    assert result["license"] == LICENSE.relative_to(ROOT).as_posix() and LICENSE.is_file()
    assert set(result["faces"]) == set(AXES)
    for name, text in copy_text().items():
        record = result["faces"][name]
        assert record["text"] == text, f"Regenerate fallback font after changing {name} copy"
        assert (record["weight"], record["opsz"]) == AXES[name]
        data = base64.b64decode(record["base64"], validate=True)
        assert data[:4] == b"wOF2" and len(data) == record["bytes"]
        assert digest(data) == record["sha256"]
    print("Critical mobile font inputs and payload hashes: PASS")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    if not parser.parse_args().check:
        generate()
    check()
