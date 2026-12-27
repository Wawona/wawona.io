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


overview = Document((build / "compatibility/index.html").read_text())
protocols = Document((build / "compatibility/protocols/index.html").read_text())
assert overview.counts["support-tile"] == len(data["targets"])
north = json.loads((ROOT / "data/north-star.json").read_text())
assert len([i for i in overview.ids if i.startswith(("c-", "n-"))]) == (len(data["gates"]) + len(north["policy"]["gates"])) * len(data["targets"])
assert overview.matrix_cells == (len(data["gates"]) + len(north["policy"]["gates"])) * len(data["targets"])
assert protocols.matrix_rows == len(data["protocols"])
assert protocols.matrix_cells == len(data["protocols"]) * (1 + len(data["targets"]))
assert "/compatibility/protocols/" in overview.links
assert "/compatibility/" in protocols.links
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
        if link.startswith("/compatibility/#evidence-"):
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
export = json.loads((build / "data/platform-support-v1.json").read_text())
assert all(path.startswith("/compatibility/") for path in export["anchor_schema"].values())
stages = export["north_star_stages"]["stages"]
assert len(stages) == 6 and overview.counts["support-stage"] == 6
mapped = [g for stage in stages for g in stage["gates"]]
assert len(mapped) == len(set(mapped)) and set(mapped) == set(north["policy"]["gates"])
for stage in stages:
    assert "stage-" + stage["id"] in overview.ids
    records = [r for claims in north["claims"].values() for gate in stage["gates"] for r in claims.get(gate, [])]
    assert stage["records"] == len(records)
    assert stage["verified_records"] == sum(r["status"] == "verified" for r in records)
    assert stage["unavailable_records"] == sum(r["status"] == "unavailable" for r in records)
    for gate in stage["gates"]:
        assert "north-gate-" + gate in overview.ids and "#north-gate-" + gate in overview.links

sitemap = (build / "sitemap.xml").read_text()
search = (build / "search_index.en.js").read_text()
for old, new in (("support", "compatibility"), ("support/protocols", "compatibility/protocols")):
    old_url, new_url = f"https://wawona.io/{old}/", f"https://wawona.io/{new}/"
    redirect = (build / old / "index.html").read_text()
    assert f'href="{new_url}"' in redirect
    assert f'location.replace("/{new}/" + location.search + location.hash)' in redirect
    assert "noindex, follow" in redirect
    assert old_url not in sitemap and old_url not in search
    assert new_url in sitemap and new_url in search
for page in (overview, protocols):
    assert not any(link.startswith("/support/") for link in page.links)
assert "/compatibility/" in Document((build / "index.html").read_text()).links
assert "/compatibility/" in Document((build / "docs/index.html").read_text()).links
print(f"Static HTML verified: {overview.matrix_rows} capability rows, "
      f"{protocols.matrix_rows} protocol rows, complete target/evidence anchors, lazy screenshots")
