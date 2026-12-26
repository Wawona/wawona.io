#!/usr/bin/env python3
"""Parser tests for scripts/fetch_donation_totals.py. No network."""
from __future__ import annotations

import sys
import json
import tempfile
import subprocess
from unittest.mock import patch
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_donation_totals as donation

from fetch_donation_totals import (
    build_record,
    cents_to_dollars,
    kofi_raised_cents,
    parse_kofi_goal,
    sum_sponsor_cents,
)

FIXTURE = """
<div class="progress-bar" style="width: 0%"></div>
<span class="kfds-font-bold">2% </span><span class="goal-label" id="profileGoalTotal">of $10000 goal</span>
"""


class DonationTotalsTest(unittest.TestCase):
    def test_parse_public_goal(self) -> None:
        percent, goal = parse_kofi_goal(FIXTURE)
        self.assertEqual(percent, Decimal("2"))
        self.assertEqual(goal, Decimal("10000"))

    def test_kofi_percent_times_goal(self) -> None:
        self.assertEqual(kofi_raised_cents(Decimal("2"), Decimal("10000")), 20000)

    def test_comma_in_goal(self) -> None:
        html = (
            '<span class="kfds-font-bold">10%</span>'
            '<span class="goal-label" id="profileGoalTotal">of $10,000 goal</span>'
        )
        percent, goal = parse_kofi_goal(html)
        self.assertEqual(percent, Decimal("10"))
        self.assertEqual(goal, Decimal("10000"))
        self.assertEqual(kofi_raised_cents(percent, goal), 100000)

    def test_missing_goal_fails(self) -> None:
        with self.assertRaises(ValueError):
            parse_kofi_goal("<html>Just a moment...</html>")

    def test_ambiguous_or_wrong_widget_refused(self) -> None:
        for html in (FIXTURE + FIXTURE, FIXTURE.replace("profileGoalTotal", "wrong")):
            with self.assertRaises(ValueError):
                parse_kofi_goal(html)

    def test_sum_lifetime_cents(self) -> None:
        pages = [[{"amountInCents": 500}, {"amountInCents": 250}], [{"amountInCents": 0}]]
        self.assertEqual(sum_sponsor_cents(pages), 750)
        self.assertEqual(cents_to_dollars(750), 8)

    def test_combined_record(self) -> None:
        record = build_record(FIXTURE, 150)
        self.assertEqual(record["kofi_usd"], 200)
        self.assertEqual(record["github_sponsors_usd"], 2)
        self.assertEqual(record["raised_usd"], 202)
        self.assertEqual(record["github_sponsors_user"], "aspauldingcode")

    def test_invalid_sponsor_amounts(self) -> None:
        for amount in (None, -1, True, 1.5, "10", donation.MAX_CENTS + 1):
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                sum_sponsor_cents([[{"amountInCents": amount}]])

    def test_paginated_cursor_fail_closed(self) -> None:
        def page(cursor):
            return {"data": {"user": {"lifetimeReceivedSponsorshipValues": {
                "nodes": [{"amountInCents": 10}], "pageInfo": {"hasNextPage": True, "endCursor": cursor}
            }}}}
        with patch.object(donation, "github_graphql", side_effect=[page("same"), page("same")]):
            with self.assertRaises(ValueError):
                donation.github_lifetime_cents()
        with patch.object(donation, "github_graphql", return_value=page(None)):
            with self.assertRaises(ValueError):
                donation.github_lifetime_cents()

    def test_strict_snapshot(self) -> None:
        good = build_record(FIXTURE, 150)
        good["fetched_at"] = "2026-01-01T00:00:00Z"
        self.assertEqual(donation.validate_record(good)["raised_cents"], 20150)
        for bad in (
            {"kofi_url": "https://other.invalid"}, {"raised_cents": 1},
            {"github_sponsors_cents": -1}, {"kofi_percent": float("nan")},
            {"raised_usd": True}, {"fetched_at": "9999-01-01T00:00:00Z"},
            {"fetched_at": "2026-1-1T00:00:00Z"}, {"unexpected": "malicious"},
            {"refresh_status": "unavailable"},
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                donation.validate_record({**good, **bad})
        with self.assertRaises(ValueError):
            donation.parse_record(b'{"raised_usd":1,"raised_usd":2}')
        with self.assertRaises(ValueError):
            donation.parse_record(b" " * (donation.MAX_RECORD_BYTES + 1))

    def run_refresh(self, primary, sponsor, previous, committed):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder) / "data.json"
            public = Path(folder) / "public.json"
            if committed is not None:
                data.write_text(json.dumps(committed))
            with patch.object(donation, "OUT", data), patch.object(donation, "PUBLIC_OUT", public), \
                 patch.object(donation, "fetch_kofi_html", side_effect=primary), \
                 patch.object(donation, "github_lifetime_cents", side_effect=sponsor), \
                 patch.object(donation, "fetch_previous", side_effect=previous):
                self.assertEqual(donation.main(), 0)
                self.assertEqual(data.read_bytes(), public.read_bytes())
                return json.loads(data.read_text())

    def test_fresh_both_providers(self):
        result = self.run_refresh(lambda: FIXTURE, lambda: 150, lambda: self.fail("no fallback on success"), None)
        self.assertEqual(result["refresh_status"], "fresh")
        self.assertEqual(result["raised_cents"], 20150)

    def test_kofi_timeout_retains_newest_snapshot(self):
        old = build_record(FIXTURE, 100)
        old["fetched_at"] = "2026-01-01T00:00:00Z"
        newer = build_record(FIXTURE, 150)
        newer["fetched_at"] = "2026-01-02T00:00:00Z"
        result = self.run_refresh(subprocess.TimeoutExpired("fixture", 18), lambda: self.fail("no partial sum"), lambda: newer, old)
        self.assertEqual(result, {**newer, "refresh_status": "stale"})

    def test_sponsor_failure_invalid_remote_retains_committed(self):
        old = build_record(FIXTURE, 100)
        old["fetched_at"] = "2026-01-01T00:00:00Z"
        result = self.run_refresh(lambda: FIXTURE, RuntimeError("fixture private error"), lambda: {**old, "raised_cents": 7}, old)
        self.assertEqual(result, {**old, "refresh_status": "stale"})

    def test_invalid_both_no_fabricated_zero(self):
        result = self.run_refresh(lambda: "<html>challenge</html>", lambda: 0, ValueError("bad previous"), {"raised_usd": 0})
        self.assertEqual(result, {"refresh_status": "unavailable"})

    def test_repeated_stale_preserves_date(self):
        old = build_record(FIXTURE, 100)
        old["fetched_at"] = "2026-01-01T00:00:00Z"
        old["refresh_status"] = "stale"
        result = self.run_refresh(RuntimeError("unavailable"), lambda: 0, RuntimeError("offline"), old)
        self.assertEqual(result, old)


if __name__ == "__main__":
    unittest.main()
