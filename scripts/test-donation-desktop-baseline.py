#!/usr/bin/env python3
"""Compare desktop forced-font-stall geometry and CLS to exact PR base."""
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
summary = {}
for state in ("baseline", "fresh", "stale", "unavailable"):
    path = root / f"donation-{state}-desktop.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.startswith("{")]
    assert len(rows) == 2 and all(r["width"] == 1440 and r["route"] == "/" for r in rows)
    cls = [r["cls"] for r in rows if r["cls"] is not None]
    summary[state] = {"layout_max_delta": max(r["layout_max_delta"] for r in rows),
                      "cls_max": max(cls) if cls else None,
                      "geometry_shift_frames": [r["shifts"] for r in rows]}
base = summary["baseline"]
for state in ("fresh", "stale", "unavailable"):
    current = summary[state]
    assert current["layout_max_delta"] <= base["layout_max_delta"] + 1, (state, base, current)
    if base["cls_max"] is not None:
        assert current["cls_max"] is not None and current["cls_max"] <= base["cls_max"] + 0.005, (state, base, current)
(root / "donation-desktop-comparison.json").write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary, indent=2))
