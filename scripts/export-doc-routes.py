#!/usr/bin/env python3
"""Extract exact docs and FAQ fragments from the final Zola HTML.

The HTML remains the canonical public entry, including redirects and no-JS
navigation. JSON is merely a short same-origin transport for the client router.
"""
import argparse
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote


class Route(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.source = source
        self.offsets = [0] + [m.end() for m in re.finditer("\n", source)]
        self.depth = 0
        self.start = None
        self.html = None
        self.in_head = False
        self.in_title = False
        self.title = ""
        self.meta = {}
        self.feed(source)
        self.close()

    def source_offset(self):
        line, column = self.getpos()
        return self.offsets[line - 1] + column

    def handle_starttag(self, tag, attrs):
        if tag == "head":
            self.in_head = True
        elif tag == "body":
            self.in_head = False
        if tag == "title" and self.in_head:
            self.in_title = True
        if tag == "meta" and self.in_head:
            attributes = dict(attrs)
            key = attributes.get("property") or attributes.get("name")
            if key in ("description", "og:title", "og:description", "og:url", "og:type",
                       "twitter:title", "twitter:description", "twitter:card"):
                self.meta[key] = attributes.get("content", "")
        if tag != "div":
            return
        if self.depth:
            self.depth += 1
        elif dict(attrs).get("id") == "spa-main":
            if self.start is not None:
                raise ValueError("Duplicate spa-main")
            self.depth = 1
            self.start = self.source_offset() + len(self.get_starttag_text())

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False
        if tag == "title":
            self.in_title = False
        if tag == "div" and self.depth:
            self.depth -= 1
            if not self.depth:
                self.html = self.source[self.start:self.source_offset()]

    def handle_data(self, text):
        if self.in_title:
            self.title += text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    count = source_bytes = route_bytes = 0
    marker = re.compile(r'<meta name="wawona-docs-release" content="[a-f0-9]{64}">')
    docs = {}
    pages = {}
    digest = hashlib.sha256()
    for path in sorted(args.build.rglob("*.html")):
        original = path.read_text(encoding="utf-8")
        source = marker.sub("", original)
        route = Route(source)
        if route.start is None:
            if path.is_relative_to(args.build / "docs") and path.name == "index.html":
                # Zola aliases are redirect documents with no SPA content.
                if "http-equiv=refresh" not in source and 'http-equiv="refresh"' not in source:
                    raise ValueError(f"No SPA content or redirect in {path}")
            continue
        if route.html is None or not route.title or route.depth:
            raise ValueError(f"Incomplete route in {path}")
        pages[path] = (original, source)
        digest.update(str(path.relative_to(args.build)).encode())
        digest.update(source.encode("utf-8"))
        if path.name == "index.html" and (path.is_relative_to(args.build / "docs") or
                                            path == args.build / "faq" / "index.html"):
            docs[path] = route
    for path in sorted([*args.build.rglob("*.css"), *args.build.rglob("*.js")]):
        digest.update(str(path.relative_to(args.build)).encode())
        digest.update(path.read_bytes())
    release = digest.hexdigest()
    tag = f'<meta name="wawona-docs-release" content="{release}">'
    if not docs:
        raise ValueError("No canonical docs pages")
    for path, (original, source) in pages.items():
        # Insert release into the existing head without changing other markup.
        head = re.search(r'<head(?:\s[^>]*)?>', source, re.IGNORECASE)
        if not head:
            raise ValueError(f"No document head: {path}")
        stamped = source[:head.end()] + tag + source[head.end():]
        if args.check:
            if original != stamped:
                raise ValueError(f"Incorrect build marker: {path}")
        else:
            path.write_text(stamped, encoding="utf-8")
    for path, route in docs.items():
        # Docs use the in-main sidebar; Apollo side slots are intentionally empty.
        canonical = "/" + quote(path.parent.relative_to(args.build).as_posix(), safe="/") + "/"
        payload = json.dumps({"version": 1, "release": release, "path": canonical,
                              "title": route.title, "html": route.html, "meta": route.meta}, ensure_ascii=False,
                             separators=(",", ":")) + "\n"
        destination = path.with_name("route-v1.json")
        if args.check:
            if destination.read_text(encoding="utf-8") != payload:
                raise ValueError(f"Stale or different fragment: {destination}")
        else:
            destination.write_text(payload, encoding="utf-8")
        count += 1
        source_bytes += len(pages[path][1].encode("utf-8"))
        route_bytes += len(payload.encode("utf-8"))
    print(f"Docs and FAQ route fragments: {count}, HTML {source_bytes} bytes, fragments {route_bytes} bytes; release {release}")


if __name__ == "__main__":
    main()
