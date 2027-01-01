#!/usr/bin/env python3
"""Export published Zola posts as portable Markdown from the sole source files."""
import argparse
import re
import tomllib
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import urlsplit
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("build", type=Path)
parser.add_argument("--check", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
catalog = tomllib.loads((root / "data/gallery.toml").read_text())["entries"]
count = 0

class CoverHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []
        self.meta = {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "img":
            self.images.append(a)
        elif tag == "meta":
            key = a.get("property") or a.get("name")
            if key:
                self.meta[key] = a.get("content")

def verify_cover(build, route, slug, cover, image):
    ns = {"a": "http://www.w3.org/2005/Atom", "media": "http://search.yahoo.com/mrss/"}
    asset = build / image
    if not asset.is_file() or asset.stat().st_size != cover["cover_bytes"]:
        raise ValueError(f"Cover image missing or size mismatch: {image}")
    parser = CoverHTML()
    parser.feed((route / "index.html").read_text())
    url = parser.meta.get("og:image")
    if not url or urlsplit(url).path != "/" + image or parser.meta.get("twitter:image") != url:
        raise ValueError(f"Missing social cover metadata for {slug}")
    if not any(i.get("src") == url and i.get("alt") == cover["cover_alt"] for i in parser.images):
        raise ValueError(f"Missing rendered cover for {slug}")
    for feed in ("rss.xml", "atom.xml", "posts/rss.xml", "posts/atom.xml"):
        tree = ET.parse(build / feed)
        atom = feed.endswith("atom.xml")
        entries = tree.findall("a:entry", ns) if atom else tree.findall(".//item")
        key = "a:id" if atom else "link"
        matches = [e for e in entries if urlsplit(e.findtext(key, "", ns)).path == f"/posts/{slug}/"]
        if len(matches) != 1:
            raise ValueError(f"Missing or repeated {slug} entry in {feed}")
        entry = matches[0]
        for tag in ("media:content", "media:thumbnail"):
            m = entry.find(tag, ns)
            if m is None or m.get("url") != url:
                raise ValueError(f"{feed} lacks {tag} for {slug}")
        content = entry.find("a:content", ns) if atom else entry.find("description")
        if atom and content is None:
            content = entry.find("a:summary", ns)
        body = CoverHTML()
        body.feed(content.text or "" if content is not None else "")
        if not body.images or body.images[0].get("src") != url or body.images[0].get("alt") != cover["cover_alt"]:
            raise ValueError(f"First syndicated image missing or mismatched in {feed}")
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
    cover = post.get("extra", {})
    if cover.get("cover_image"):
        image = cover["cover_image"].lstrip("/")
        if not (root / "static" / image).is_file():
            raise ValueError(f"Missing cover image: {image}")
        alt = cover["cover_alt"].replace("[", "\\[").replace("]", "\\]")
        body = f"![{alt}](/{image})\n\n" + body.lstrip()
    date = post.get("updated") or post.get("date")
    label = "Updated" if post.get("updated") else "Posted"
    author = post.get("extra", {}).get("author")
    meta = " · ".join(filter(None, [f"{label} on {date}" if date else "", author or ""]))
    exported = f'# {post["title"]}\n\n{meta}\n\n{body.strip()}\n'
    dest = route / "index.md"
    if args.check:
        if cover.get("cover_image"):
            verify_cover(args.build, route, slug, cover, image)
        if dest.read_text() != exported:
            raise ValueError(f"Stale post Markdown: {dest}")
    else:
        dest.write_text(exported)
    count += 1
print(f"{count} published Markdown companions verified" if args.check else f"{count} published Markdown companions generated")
