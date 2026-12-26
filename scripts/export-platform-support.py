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
stage_data = json.loads((ROOT / "data/north-star-stages.json").read_text())
assert stage_data["schema"] == 1 and len(stage_data["stages"]) == 6
stages = stage_data["stages"]
assert len({s["id"] for s in stages}) == len(stages)
mapped = [g for s in stages for g in s["gates"]]
assert len(set(mapped)) == len(mapped) and set(mapped) == set(data["north_star"]["policy"]["gates"]), "stage mapping must partition canonical gates"
for stage in stages:
    records = [r for claims in data["north_star"]["claims"].values()
               for gate in stage["gates"] for r in claims.get(gate, [])]
    stage["records"] = len(records)
    stage["verified_records"] = sum(r["status"] == "verified" for r in records)
    stage["unavailable_records"] = sum(r["status"] == "unavailable" for r in records)
    stage["anchor"] = "/compatibility/#stage-" + stage["id"]
data["north_star_stages"] = {"schema": 1, "stages": stages}
data["anchor_schema"]["stage"] = "/compatibility/#stage-{stage}"
out = ROOT / "static/data/platform-support-v1.json"
out.parent.mkdir(parents=True, exist_ok=True)
rendered = json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"
if args.check:
    assert out.read_text() == rendered, "stale public support export"
else:
    out.write_text(rendered)
print(f"Agent JSON v1: {len(rendered.encode())} bytes")
