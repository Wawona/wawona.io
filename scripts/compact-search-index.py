#!/usr/bin/env python3
"""Retain only the document store consumed by the FZF search UI after Zola builds."""
import json
import sys
from pathlib import Path

paths = sorted(Path(sys.argv[1]).glob("search_index.*.js"))
if not paths:
    raise FileNotFoundError("No generated JavaScript search indexes found")

for path in paths:
    source = path.read_text(encoding="utf-8")
    prefix = "window.searchIndex = "
    if not source.startswith(prefix):
        raise ValueError(f"Unexpected Zola search index: {path}")
    index = json.loads(source[len(prefix):].rstrip().removesuffix(";"))
    docs = index["documentStore"]["docs"]
    if not isinstance(docs, dict):
        raise ValueError(f"Missing document store: {path}")
    result = prefix + json.dumps(
        {"documentStore": {"docs": docs}},
        ensure_ascii=False,
        separators=(",", ":"),
    ) + ";\n"
    if json.loads(result[len(prefix):].rstrip().removesuffix(";"))["documentStore"]["docs"] != docs:
        raise ValueError(f"Search documents changed: {path}")
    path.write_text(result, encoding="utf-8")
    print(f"{path}: {len(source.encode())} -> {len(result.encode())} bytes")
