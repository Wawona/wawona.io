#!/usr/bin/env python3
"""Export published Zola posts as portable Markdown from the sole source files."""
import argparse
import re
import tomllib
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("build", type=Path)
parser.add_argument("--check", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
catalog = tomllib.loads((root / "data/gallery.toml").read_text())["entries"]
count = 0
for source in sorted((root / "content/posts").glob("*.md")):
    if source.name == "_index.md":
        continue
    config, body = source.read_text().split("+++", 2)[1:]
    post = tomllib.loads(config)
    if post.get("draft"):
        continue
    slug = post.get("slug", source.stem)
    if not re.fullmatch(r"[a-zA-Z0-9-]+", slug):
        raise ValueError(f"Unsupported post slug: {slug}")
    route = args.build / "posts" / slug
    if not (route / "index.html").is_file():
        raise ValueError(f"No rendered page for {source.name}")
    def shot(match):
        entry = catalog[match.group(1)]
        alt = entry["alt"].replace("[", "\\[").replace("]", "\\]")
        return f'![{alt}]({entry["local_image"]})\n\n{entry["description"]}\n'
    body = re.sub(r'\{\{\s*screenshot\(\s*id\s*=\s*"([^"]+)"[^)]*\)\s*\}\}', shot, body)
    if re.search(r'\{\{\s*\w+\(', body):
        raise ValueError(f"Unsupported shortcode in {source.name}")
    date = post.get("updated") or post.get("date")
    label = "Updated" if post.get("updated") else "Posted"
    author = post.get("extra", {}).get("author")
    meta = " · ".join(filter(None, [f"{label} on {date}" if date else "", author or ""]))
    exported = f'# {post["title"]}\n\n{meta}\n\n{body.strip()}\n'
    dest = route / "index.md"
    if args.check:
        if dest.read_text() != exported:
            raise ValueError(f"Stale post Markdown: {dest}")
    else:
        dest.write_text(exported)
    count += 1
print(f"{count} published Markdown companions verified" if args.check else f"{count} published Markdown companions generated")
