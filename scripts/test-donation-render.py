#!/usr/bin/env python3
"""Check server-rendered donation states in actual Zola outputs; no network."""
import re
import sys
from pathlib import Path

for state, directory in zip(("fresh", "stale", "unavailable"), sys.argv[1:], strict=True):
    root = Path(directory)
    for path in ("index.html", "docs/index.html", "compatibility/index.html"):
        html = (root / path).read_text()
        banner = re.search(r'<aside[^>]*id=(?:"donationBanner"|donationBanner)[^>]*>.*?</aside>', html, re.S).group()
        assert "/donate/" in banner and "Not now" in banner
        if state == "fresh":
            assert "$200 of $50,000 raised" in banner and 'aria-valuenow=200' in banner
        elif state == "stale":
            assert "$200 last known" in banner and "as of 2026-10-18" in banner
            assert "Last known donation progress" in banner
            assert "raised</span>" not in banner
        else:
            assert "Donation total unavailable" in banner
            assert "aria-valuenow" not in banner and "donate-banner-progress" not in banner
            assert "$0" not in banner and "last known" not in banner
    donate = (root / "donate/index.html").read_text()
    if state == "stale":
        assert "Last confirmed donation total: $200 as of 2026-10-18" in donate
    elif state == "unavailable":
        assert "Donation total currently unavailable" in donate
    print(state, "actual static pages: PASS")
