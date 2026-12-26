#!/usr/bin/env python3
"""Reproducibly derive the mobile hero and donation-banner faces from vendored Inter.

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
BASE = ROOT / "themes/apollo/templates/base.html"
BANNER_OUTPUT = ROOT / "data/banner-critical-font.json"
BANNER_FEATURES = ["kern", "liga", "clig", "calt", "ccmp", "locl", "mark", "mkmk", "rlig", "tnum"]
AXES = {"title": (620, [14, 32])}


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


def banner_copy():
    source = BASE.read_text()
    pieces = []
    for cls in ("donate-banner-lead", "donate-banner-goal-raised", "donate-banner-goal-left",
                "donate-banner-go", "donate-banner-dismiss"):
        matches = list(re.finditer(rf'<([a-z]+)\b[^>]*class="[^"]*\b{cls}\b[^"]*"[^>]*>(.*?)</\1>', source, re.S))
        if not matches:
            raise ValueError(f"Cannot find banner copy: {cls}")
        for match in matches:
            text = re.sub(r"\{\{.*?\}\}", "0123456789,.", match[2], flags=re.S)
            pieces.append(" ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split()))
    # Dynamic currency values can change without regenerating the glyphs.
    return " ".join(pieces) + " $0123456789,.-\u00a0\u202f"


def generate_banner():
    from fontTools.subset import Options, Subsetter
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont

    result = {
        "source": SOURCE.relative_to(ROOT).as_posix(),
        "sourceSha256": digest(SOURCE.read_bytes()),
        "license": LICENSE.relative_to(ROOT).as_posix(),
        "features": BANNER_FEATURES,
        "faces": {},
    }
    banner = banner_copy()
    for name, text in (("banner", banner), ("home", banner + " " + copy_text()["subtitle"])):
        font = TTFont(SOURCE, recalcTimestamp=False)
        options = Options()
        options.layout_features = BANNER_FEATURES  # includes tabular figures (tnum)
        options.name_IDs = ["*"]
        subset = Subsetter(options=options)
        subset.populate(text=text)
        subset.subset(font)
        font = instantiateVariableFont(font, {"wght": (400, 700), "opsz": 14}, inplace=True)
        family = "Wawona Banner " + ("Home " if name == "home" else "") + "Critical"
        postscript = family.replace(" ", "")
        names = {1: family, 3: postscript + ";DerivedInter4.001", 4: family,
                 6: postscript, 16: family}
        for entry in font["name"].names:
            if entry.nameID in names:
                entry.string = names[entry.nameID].encode(entry.getEncoding())
        font.flavor = "woff2"
        font.recalcTimestamp = False
        buffer = io.BytesIO()
        font.save(buffer)
        data = buffer.getvalue()
        result["faces"][name] = {
            "text": text, "weight": [400, 700], "opsz": 14,
            "bytes": len(data), "sha256": digest(data),
            "base64": base64.b64encode(data).decode("ascii"),
        }
    BANNER_OUTPUT.write_text(json.dumps(result, indent=2) + "\n")


def check_banner():
    result = json.loads(BANNER_OUTPUT.read_text())
    assert result["source"] == SOURCE.relative_to(ROOT).as_posix()
    assert result["sourceSha256"] == digest(SOURCE.read_bytes())
    assert result["license"] == LICENSE.relative_to(ROOT).as_posix() and LICENSE.is_file()
    assert result["features"] == BANNER_FEATURES
    assert set(result["faces"]) == {"banner", "home"}
    banner = banner_copy()
    for name, text in (("banner", banner), ("home", banner + " " + copy_text()["subtitle"])):
        record = result["faces"][name]
        assert record["text"] == text, "Regenerate critical font after changing its copy"
        assert (record["weight"], record["opsz"]) == ([400, 700], 14)
        data = base64.b64decode(record["base64"], validate=True)
        assert data[:4] == b"wOF2" and len(data) == record["bytes"]
        assert digest(data) == record["sha256"]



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
    for name, (weight, opsz) in AXES.items():
        text = copy_text()[name]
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
    generate_banner()


def check():
    result = json.loads(OUTPUT.read_text())
    assert result["source"] == SOURCE.relative_to(ROOT).as_posix()
    assert result["sourceSha256"] == digest(SOURCE.read_bytes())
    assert result["license"] == LICENSE.relative_to(ROOT).as_posix() and LICENSE.is_file()
    assert set(result["faces"]) == set(AXES)
    for name in AXES:
        text = copy_text()[name]
        record = result["faces"][name]
        assert record["text"] == text, f"Regenerate fallback font after changing {name} copy"
        assert (record["weight"], record["opsz"]) == AXES[name]
        data = base64.b64decode(record["base64"], validate=True)
        assert data[:4] == b"wOF2" and len(data) == record["bytes"]
        assert digest(data) == record["sha256"]
    check_banner()
    print("Critical mobile font inputs and payload hashes: PASS")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    if not parser.parse_args().check:
        generate()
    check()
