#!/usr/bin/env python3
"""Check the generated overview and full matrix, without network or a browser."""
import json
import sys
from html.parser import HTMLParser
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
data = json.loads((ROOT / "data/platform-support.json").read_text())
build = Path(sys.argv[1] if len(sys.argv) > 1 else "public")


class Document(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.counts = Counter()
        self.ids = set()
        self.links = set()
        self.images = []
        self.matrix_tbody = False
        self.matrix_rows = 0
        self.matrix_cells = 0
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.counts.update(attrs.get("class", "").split())
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "a" and "href" in attrs:
            self.links.add(attrs["href"])
        if tag == "img":
            self.images.append(attrs)
        if tag == "tbody":
            self.matrix_tbody = True
        elif self.matrix_tbody and tag == "tr":
            self.matrix_rows += 1
        elif self.matrix_tbody and tag == "td":
            self.matrix_cells += 1

    def handle_endtag(self, tag):
        if tag == "tbody":
            self.matrix_tbody = False


overview = Document((build / "support/index.html").read_text())
protocols = Document((build / "support/protocols/index.html").read_text())
assert overview.counts["support-tile"] == len(data["targets"])
north = json.loads((ROOT / "data/north-star.json").read_text())
assert len([i for i in overview.ids if i.startswith(("c-", "n-"))]) == (len(data["gates"]) + len(north["policy"]["gates"])) * len(data["targets"])
assert overview.matrix_cells == (len(data["gates"]) + len(north["policy"]["gates"])) * len(data["targets"])
assert protocols.matrix_rows == len(data["protocols"])
assert protocols.matrix_cells == len(data["protocols"]) * (1 + len(data["targets"]))
assert "/support/protocols/" in overview.links
assert "/support/" in protocols.links
for target in data["targets"]:
    assert "target-" + target["id"] in overview.ids
    assert "work-" + target["id"] in overview.ids
    for gate in data["gates"]:
        assert "c-" + target["id"] + "-" + gate["id"] in overview.ids
    for gate in north["policy"]["gates"]:
        assert "n-" + target["id"] + "-" + gate in overview.ids
    for interface in data["protocols"]:
        assert "p-" + target["id"] + "-" + interface["id"] in protocols.ids
for key in data["sources"]:
    assert "evidence-" + key in overview.ids
for page in (overview, protocols):
    for link in page.links:
        if link.startswith("#target-") or link.startswith("#evidence-"):
            assert link[1:] in page.ids, link
        if link.startswith("/support/#evidence-"):
            assert link.split("#", 1)[1] in overview.ids, link
    assert page.counts["support-scroll"] == (2 if page is overview else 1)
for shot in data["screenshots"]:
    name = shot["gallery_id"] + ".jpg"
    images = [img for img in overview.images if img.get("src", "").endswith(name)]
    assert len(images) == 1 and images[0]["loading"] == "lazy"
    assert images[0]["width"] and images[0]["height"] and images[0]["alt"]
    assert (build / "images/wawona-screenshots" / name).is_file()
assert "/data/platform-support-v1.json" in overview.links and "/data/platform-support-v1.json" in protocols.links
assert json.loads((build / "data/platform-support-v1.json").read_text())["north_star"] == north
assert (build / "data/branches-v1.json").is_file()
print(f"Static HTML verified: {overview.matrix_rows} capability rows, "
      f"{protocols.matrix_rows} protocol rows, complete target/evidence anchors, lazy screenshots")
