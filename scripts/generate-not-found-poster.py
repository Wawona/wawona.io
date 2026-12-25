#!/usr/bin/env python3
"""Encode the first actual reduced-motion WebGL2 scene from the browser proof.

Example, after running test-not-found-first-frame.py with Chromium:
    python scripts/generate-not-found-poster.py PROOF/chromium-dark-1440-reduce-prefix.png --commit COMMIT
The source is the canvas body capture from a genuine draw(0), not a mockup.
Pillow 13.0.0 and WebP are used only at verification/generation time.
"""
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path

from PIL import Image

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("frame", type=Path)
p.add_argument("--commit", required=True)
args = p.parse_args()
source = args.frame.read_bytes()
im = Image.open(io.BytesIO(source)).convert("RGB")
assert abs(im.width / im.height - 16/9) < .02, "Pass the actual scene body capture"
im = im.resize((640,360), Image.Resampling.LANCZOS)
out = io.BytesIO()
im.save(out, format="WebP", quality=85, method=6)
bitmap = out.getvalue()
record = {"schema":1,"width":640,"height":360,"phase":0,
          "source":f"native WebGL2 draw(0), rendered from 404 scene at {args.commit}, reduced motion",
          "source_sha256":hashlib.sha256(source).hexdigest(),
          "webp_sha256":hashlib.sha256(bitmap).hexdigest(),
          "base64":base64.b64encode(bitmap).decode()}
(Path(__file__).parent.parent / "data/not-found-poster.json").write_text(json.dumps(record,indent=2)+"\n")
