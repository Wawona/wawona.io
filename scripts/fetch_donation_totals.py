#!/usr/bin/env python3
"""Write data/donation.json from Ko-fi goal progress plus GitHub Sponsors.

Raised dollars are:

    Ko-fi public goal progress
    + GitHub Sponsors lifetime amount received by aspauldingcode

Ko-fi has no read API. The public page prints whole-percent progress of the
active goal ("2% of $10000 goal"). That percent times the goal is the Ko-fi
figure. Cloudflare blocks plain curl, so the fetch uses a curl-impersonate
Chrome wrapper (CURL_IMPERSONATE, or curl_chrome* on PATH).

GitHub lifetime receipts are GraphQL lifetimeReceivedSponsorshipValues
(amountInCents, summed). Pass GH_TOKEN, GITHUB_TOKEN, or SPONSORS_READ_TOKEN.
SPONSORS_READ_TOKEN wins when set, so a maintainer token can be used in CI
without replacing the default Actions token.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "donation.json"
PUBLIC_OUT = ROOT / "static" / "data" / "donation-v1.json"
PREVIOUS_URL = "https://wawona.io/data/donation-v1.json"
MAX_RECORD_BYTES = 16 * 1024
MAX_HTML_BYTES = 2 * 1024 * 1024
MAX_CENTS = 10**12
MAX_SPONSOR_PAGES = 100
FETCH_SECONDS = 30

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

OPENER = urllib.request.build_opener(NoRedirect)


GITHUB_USER = "aspauldingcode"
KOFI_URL = "https://ko-fi.com/aspauldingcode"
GRAPHQL_URL = "https://api.github.com/graphql"

KOFI_GOAL_RE = re.compile(
    r'<span class="kfds-font-bold">\s*([0-9]+(?:\.[0-9]+)?)\s*%\s*</span>\s*'
    r'<span\b(?=[^>]*\bclass="goal-label")(?=[^>]*\bid="profileGoalTotal")[^>]*>\s*of\s*\$([0-9][0-9,]*)\s*goal',
    re.IGNORECASE,
)

CHROME_WRAPPERS = (
    "curl_chrome146",
    "curl_chrome145",
    "curl_chrome142",
    "curl_chrome136",
    "curl_chrome133a",
    "curl_chrome131",
    "curl_safari260",
    "curl_safari184",
)

LIFETIME_QUERY = """
query($cursor: String) {
  user(login: "%s") {
    lifetimeReceivedSponsorshipValues(first: 100, after: $cursor) {
      pageInfo { hasNextPage endCursor }
      nodes { amountInCents }
    }
  }
}
""" % GITHUB_USER


def dollars_to_cents(dollars: Decimal) -> int:
    return int((dollars * Decimal(100)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def cents_to_dollars(cents: int) -> int:
    return int(
        (Decimal(cents) / Decimal(100)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    )


def parse_kofi_goal(html: str) -> tuple[Decimal, Decimal]:
    matches = list(KOFI_GOAL_RE.finditer(html))
    if len(matches) != 1:
        raise ValueError("Ko-fi page has no unique public goal progress")
    percent = Decimal(matches[0].group(1))
    goal = Decimal(matches[0].group(2).replace(",", ""))
    if not percent.is_finite() or not goal.is_finite() or not 0 <= percent <= 100000 or not 0 < goal <= MAX_CENTS // 100:
        raise ValueError("Ko-fi goal progress is invalid")
    return percent, goal


def kofi_raised_cents(percent: Decimal, goal_usd: Decimal) -> int:
    return dollars_to_cents(percent * goal_usd / Decimal(100))


def sum_sponsor_cents(pages: list[list[dict]]) -> int:
    total = 0
    for nodes in pages:
        for node in nodes:
            amount = node.get("amountInCents")
            if type(amount) is not int or not 0 <= amount <= MAX_CENTS:
                raise ValueError("invalid GitHub Sponsors amount")
            total += amount
            if total > MAX_CENTS:
                raise ValueError("GitHub Sponsors total exceeds bound")
    return total


def impersonate_bin() -> str:
    chosen = os.environ.get("CURL_IMPERSONATE", "").strip()
    if chosen:
        path = Path(chosen)
        if path.is_file():
            return str(path)
        found = shutil.which(chosen)
        if found:
            return found
        raise RuntimeError("Ko-fi fetch helper unavailable")
    for name in CHROME_WRAPPERS:
        found = shutil.which(name)
        if found:
            return found
    raise RuntimeError("Ko-fi fetch helper unavailable")


def fetch_kofi_html(url: str = KOFI_URL) -> str:
    binary = impersonate_bin()
    # Write to a file. This curl build returns exit 27 when stdout is a pipe,
    # and it cannot overwrite a NamedTemporaryFile that Python still locked.
    fd, name = tempfile.mkstemp(prefix="wawona-kofi-", suffix=".html")
    os.close(fd)
    destination = Path(name)
    # CURL_IMPERSONATE is the wrapper path for this script. The child library
    # reads that same variable as a browser name and exits 27 if it is a path.
    child_env = os.environ.copy()
    for key in ("CURL_IMPERSONATE", "GH_TOKEN", "GITHUB_TOKEN", "SPONSORS_READ_TOKEN"):
        child_env.pop(key, None)
    try:
        completed = subprocess.run(
            [binary, "-sS", "-L", "--max-redirs", "3", "--proto", "=https",
             "--proto-redir", "=https", "--connect-timeout", "5", "--max-time", "15",
             "--max-filesize", str(MAX_HTML_BYTES), "-o", str(destination), url],
            capture_output=True, check=False, timeout=18, env=child_env,
        )
        if completed.returncode != 0 or destination.stat().st_size > MAX_HTML_BYTES:
            raise RuntimeError("Ko-fi fetch unavailable")
        html = destination.read_text(encoding="utf-8", errors="replace")
        if "profileGoalTotal" not in html:
            raise ValueError("Ko-fi goal widget unavailable")
        return html
    finally:
        destination.unlink(missing_ok=True)


def github_env() -> dict[str, str]:
    env = os.environ.copy()
    # A maintainer token, when present, must win over the Actions token.
    # gh itself reads GH_TOKEN, so park the default and point GH_TOKEN at it.
    sponsor = env.get("SPONSORS_READ_TOKEN", "").strip()
    if sponsor:
        env["GH_TOKEN"] = sponsor
    return env


def github_graphql(variables: dict, timeout: float = 10) -> dict:
    body = json.dumps({"query": LIFETIME_QUERY, "variables": variables}).encode()
    gh = shutil.which("gh")
    if gh:
        completed = subprocess.run(
            [gh, "api", "graphql", "--input", "-"],
            input=body,
            capture_output=True,
            env=github_env(),
            check=False, timeout=timeout,
        )
        if completed.returncode != 0 or len(completed.stdout) > MAX_HTML_BYTES:
            raise RuntimeError("GitHub Sponsors query unavailable")
        return json.loads(completed.stdout.decode("utf-8"))
    env = github_env()
    token = env.get("GH_TOKEN", "").strip() or env.get("GITHUB_TOKEN", "").strip()
    if not token:
        raise RuntimeError("GitHub Sponsors credential unavailable")
    request = urllib.request.Request(
        GRAPHQL_URL,
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "wawona-io-donation-totals",
        },
    )
    try:
        with OPENER.open(request, timeout=timeout) as response:
            raw = response.read(MAX_HTML_BYTES + 1)
            if len(raw) > MAX_HTML_BYTES:
                raise ValueError("GitHub Sponsors response exceeds bound")
            return json.loads(raw.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError("GitHub Sponsors query unavailable") from exc


def github_lifetime_cents() -> int:
    pages: list[list[dict]] = []
    cursor: str | None = None
    seen: set[str] = set()
    deadline = time.monotonic() + FETCH_SECONDS
    for _ in range(MAX_SPONSOR_PAGES):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("GitHub Sponsors deadline reached")
        payload = github_graphql({"cursor": cursor}, timeout=min(10, remaining))
        if payload.get("errors"):
            raise RuntimeError("GitHub Sponsors query unavailable")
        connection = payload.get("data", {}).get("user", {}).get("lifetimeReceivedSponsorshipValues")
        if not isinstance(connection, dict):
            raise ValueError("GitHub Sponsors connection unavailable")
        nodes, page = connection.get("nodes"), connection.get("pageInfo")
        if not isinstance(nodes, list) or len(nodes) > 100 or not isinstance(page, dict) or type(page.get("hasNextPage")) is not bool:
            raise ValueError("GitHub Sponsors pagination invalid")
        pages.append(nodes)
        if not page["hasNextPage"]:
            return sum_sponsor_cents(pages)
        cursor = page.get("endCursor")
        if not isinstance(cursor, str) or not cursor or len(cursor) > 4096 or cursor in seen:
            raise ValueError("GitHub Sponsors cursor invalid")
        seen.add(cursor)
    raise ValueError("GitHub Sponsors page limit reached")


def build_record(kofi_html: str, github_cents: int) -> dict:
    percent, goal = parse_kofi_goal(kofi_html)
    kofi_cents = kofi_raised_cents(percent, goal)
    raised_cents = kofi_cents + github_cents
    return {
        "raised_usd": cents_to_dollars(raised_cents),
        "raised_cents": raised_cents,
        "kofi_usd": cents_to_dollars(kofi_cents),
        "kofi_cents": kofi_cents,
        "kofi_percent": float(percent),
        "kofi_goal_usd": int(goal),
        "github_sponsors_usd": cents_to_dollars(github_cents),
        "github_sponsors_cents": github_cents,
        "github_sponsors_user": GITHUB_USER,
        "kofi_url": KOFI_URL,
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


RECORD_FIELDS = {"raised_usd", "raised_cents", "kofi_usd", "kofi_cents",
                 "kofi_percent", "kofi_goal_usd", "github_sponsors_usd",
                 "github_sponsors_cents", "github_sponsors_user", "kofi_url", "fetched_at"}


def validate_record(record: dict, now: datetime | None = None) -> dict:
    """Only retain a complete, internally consistent, dated source total."""
    if type(record) is not dict or set(record) - RECORD_FIELDS - {"refresh_status"} or not RECORD_FIELDS <= set(record):
        raise ValueError("invalid donation record fields")
    if record.get("refresh_status", "fresh") not in {"fresh", "stale"}:
        raise ValueError("donation record not available")
    if record["github_sponsors_user"] != GITHUB_USER or record["kofi_url"] != KOFI_URL:
        raise ValueError("invalid donation source")
    for field in RECORD_FIELDS - {"kofi_percent", "github_sponsors_user", "kofi_url", "fetched_at"}:
        if type(record[field]) is not int or not 0 <= record[field] <= MAX_CENTS:
            raise ValueError("invalid donation amount")
    if type(record["kofi_percent"]) not in (float, int):
        raise ValueError("invalid Ko-fi percent")
    percent = Decimal(str(record["kofi_percent"]))
    goal = Decimal(record["kofi_goal_usd"])
    if not percent.is_finite() or not 0 <= percent <= 100000 or goal <= 0:
        raise ValueError("invalid Ko-fi progress")
    if record["kofi_cents"] != kofi_raised_cents(percent, goal) or record["raised_cents"] != record["kofi_cents"] + record["github_sponsors_cents"]:
        raise ValueError("inconsistent donation amounts")
    for field in ("raised", "kofi", "github_sponsors"):
        if record[field + "_usd"] != cents_to_dollars(record[field + "_cents"]):
            raise ValueError("inconsistent dollar amount")
    if not isinstance(record["fetched_at"], str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", record["fetched_at"]):
        raise ValueError("invalid donation timestamp")
    fetched = datetime.strptime(record["fetched_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    if fetched > (now or datetime.now(timezone.utc)):
        raise ValueError("future donation timestamp")
    return {k: record[k] for k in sorted(RECORD_FIELDS)}


def parse_record(raw: bytes) -> dict:
    if len(raw) > MAX_RECORD_BYTES:
        raise ValueError("donation snapshot exceeds bound")
    def unique(pairs):
        result = {}
        for k, v in pairs:
            if k in result:
                raise ValueError("duplicate donation field")
            result[k] = v
        return result
    return validate_record(json.loads(raw, object_pairs_hook=unique))


def fetch_previous() -> dict:
    req = urllib.request.Request(PREVIOUS_URL, headers={"Accept": "application/json", "User-Agent": "wawona-io-donation-totals"})
    with OPENER.open(req, timeout=5) as response:
        return parse_record(response.read(MAX_RECORD_BYTES + 1))


def read_record(path: Path) -> dict:
    with path.open("rb") as stream:
        return parse_record(stream.read(MAX_RECORD_BYTES + 1))


def atomic_write(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix="." + path.name, dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(record, stream, indent=2, allow_nan=False)
            stream.write("\n")
            os.fchmod(stream.fileno(), 0o644)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def main() -> int:
    try:
        record = validate_record(build_record(fetch_kofi_html(), github_lifetime_cents()))
        record["refresh_status"] = "fresh"
    except (ValueError, TypeError, AttributeError, RuntimeError, OSError, subprocess.SubprocessError):
        # Both providers must succeed for a new total. Never publish a partial
        # sum, advance the last-known timestamp, or log provider error bodies.
        valid = []
        for read in (fetch_previous, lambda: read_record(OUT)):
            try:
                valid.append(validate_record(read()))
            except (ValueError, TypeError, AttributeError, RuntimeError, OSError, subprocess.SubprocessError):
                pass
        if valid:
            record = max(valid, key=lambda row: row["fetched_at"])
            record["refresh_status"] = "stale"
        else:
            record = {"refresh_status": "unavailable"}
        print("Donation refresh unavailable; " + ("retained last confirmed snapshot" if valid else "no validated snapshot"), file=sys.stderr)
    atomic_write(OUT, record)
    atomic_write(PUBLIC_OUT, record)
    print("Donation snapshot status: " + record["refresh_status"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
