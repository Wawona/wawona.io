#!/usr/bin/env python3
"""Create an explicitly separate, access-controlled birthday preview output."""
import argparse
import os
import shutil
from pathlib import Path

MARKER = "/* seasonal-preview */ month === 10 && day === 15 && year >= 2025 ? 'birthday' : month === 11 && day === 25 ? 'christmas' : ''"
OVERRIDE = "/* private birthday preview */ 'birthday'"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--private-preview-output", type=Path, required=True)
    args = parser.parse_args()
    source, target = args.build.resolve(), args.private_preview_output.resolve()
    if not source.is_dir() or target.exists() or target.is_relative_to(source):
        parser.error("Use an existing build and new, separate private preview directory")
    def copy(src, dst):
        try:
            os.link(src, dst)
        except OSError:
            shutil.copy2(src, dst)
    shutil.copytree(source, target, copy_function=copy)
    count = 0
    for file in target.rglob("*.html"):
        original = file.read_text()
        if MARKER not in original:
            continue
        if original.count(MARKER) != 1:
            raise ValueError(f"Unexpected gate count in {file}")
        replacement = file.with_suffix(".preview-tmp")
        replacement.write_text(original.replace(MARKER, OVERRIDE))
        replacement.replace(file)
        count += 1
    if not count or OVERRIDE not in (target / "index.html").read_text():
        raise ValueError("No home preview gate found")
    print(f"Private birthday-only preview: {count} pages. Source unchanged.")

if __name__ == "__main__":
    main()
