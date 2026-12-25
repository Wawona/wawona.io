#!/usr/bin/env python3
"""Deterministic static machine-readable export consumed by agents and the UI."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--check", action="store_true")
args = parser.parse_args()
data = {
    "schema": 1,
    "historical": json.loads((ROOT / "data/platform-support.json").read_text()),
    "north_star": json.loads((ROOT / "data/north-star.json").read_text()),
    "branch_observation": "/data/branches-v1.json",
    "anchor_schema": {"platform": "/compatibility/#target-{target}", "capability": "/compatibility/#c-{target}-{gate}",
                      "north_star_gate": "/compatibility/#n-{target}-{gate}", "protocol": "/compatibility/protocols/#p-{target}-{interface}"},
}
out = ROOT / "static/data/platform-support-v1.json"
out.parent.mkdir(parents=True, exist_ok=True)
rendered = json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"
if args.check:
    assert out.read_text() == rendered, "stale public support export"
else:
    out.write_text(rendered)
print(f"Agent JSON v1: {len(rendered.encode())} bytes")
