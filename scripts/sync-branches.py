#!/usr/bin/env python3
"""Observe all public Wawona and Exact branches. Never change proof status."""
import argparse
import datetime as dt
import json
import os
import re
import sys
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/branch-observation.json"
PUBLIC = ROOT / "static/data/branches-v1.json"
REPOS = ("Wawona/Wawona", "Wawona/exact")
SHA = re.compile("[0-9a-f]{40}")
REFS = {
    "scope": ("Wawona/Wawona", "ben/north-star"),
    "registry": ("Wawona/Wawona", "ben/north-star"),
    "integration": ("Wawona/Wawona", "feat/exact3-bridge-matrix-guide"),
    "mac": ("Wawona/Wawona", "feat/exact3-bridge-matrix-guide"),
    "web_product": ("Wawona/Wawona", "ben/web-exact3-authenticated-presentation"),
    "web_transport": ("Wawona/Wawona", "ben/web-exact3-authenticated-presentation"),
    "android_core": ("Wawona/Wawona", "ben/android-exact3-native-package"),
    "android_apk": ("Wawona/Wawona", "ben/android-exact3-native-package"),
    "exact": ("Wawona/exact", "feat/exact3-wawona-platforms-hermes"),
    "asteroid": ("Wawona/exact", "ben/asteroidos-exact3-native"),
    "asteroid_cpu": ("Wawona/exact", "ben/asteroidos-exact3-native"),
    "linux": ("Wawona/Wawona", "ben/linux-exact3-product"),
    "linux_exact": ("Wawona/exact", "ben/linux-exact3-native"),
    "windows": ("Wawona/Wawona", "cursor/windows-native-wayland-present"),
    "windows_ci": ("Wawona/Wawona", "cursor/windows-native-wayland-present"),
    "clipboard": ("Wawona/Wawona", "cursor/windows-native-wayland-present"),
    "ime": ("Wawona/Wawona", "cursor/windows-native-wayland-present"),
    "dnd": ("Wawona/Wawona", "cursor/windows-native-wayland-present"),
    "ports": ("Wawona/Wawona", "cursor/windows-native-wayland-present"),
    "north-star": ("Wawona/Wawona", "ben/north-star"),
}


def http(url, timeout=20):
    request = urllib.request.Request(url, headers={"User-Agent": "Wawona-support-atlas",
                                                  "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response), response.headers.get("Link", "")


def fetch_branches(repository):
    result = {}
    for page in range(1, 101):
        rows, link = http(f"https://api.github.com/repos/{repository}/branches?per_page=100&page={page}")
        if not isinstance(rows, list):
            raise ValueError(f"{repository}: invalid branch response")
        for row in rows:
            name, sha = row["name"], row["commit"]["sha"]
            if name in result or not SHA.fullmatch(sha):
                raise ValueError(f"{repository}: invalid or duplicate branch")
            result[name] = sha
        if len(rows) < 100 or 'rel="next"' not in link:
            return result
    raise ValueError(f"{repository}: pagination limit exceeded, no partial observation published")


def git_branches(repo):
    # Public git fallback gives a full inventory when REST is temporarily unavailable.
    result = subprocess.run(["git", "ls-remote", "--heads", f"https://github.com/{repo}.git"],
                            capture_output=True, text=True, timeout=30, check=True)
    branches = {}
    for line in result.stdout.splitlines():
        sha, ref = line.split("\t", 1)
        if not SHA.fullmatch(sha) or not ref.startswith("refs/heads/"):
            raise ValueError("invalid Git branch response")
        branches[ref.removeprefix("refs/heads/")] = sha
    if not branches:
        raise ValueError("empty Git branch response")
    return branches


def compare(previous, new):
    old = previous or {}
    return {name: {"head": sha, "change": "new" if name not in old else "changed" if old[name]["head"] != sha else "unchanged"}
            for name, sha in sorted(new.items())} | {
            name: {"head": row["head"], "change": "removed"}
            for name, row in sorted(old.items()) if name not in new
        }


def pin_status(branches, name, pin):
    row = branches.get(name)
    if row is None or row["change"] == "removed":
        return "removed" if row else "unobserved"
    return "matches" if row["head"] == pin else "stale"


def observe(previous, matrix, north):
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    result = {"schema": 1, "observed_at": now, "status": "current", "repositories": {}, "evidence_refs": {}}
    for repo in REPOS:
        old = previous.get("repositories", {}).get(repo, {}).get("branches", {})
        try:
            method = "public REST API"
            try:
                new = fetch_branches(repo)
            except (OSError, ValueError, KeyError):
                new = git_branches(repo)
                method = "public git refs fallback"
            result["repositories"][repo] = {"status": "current", "observed_at": now, "method": method,
                                            "branches": compare(old, new)}
        except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
            result["status"] = "stale"
            result["repositories"][repo] = {"status": "stale", "error": str(error)[:220],
                                            "observed_at": previous.get("repositories", {}).get(repo, {}).get("observed_at"),
                                            "branches": old}
    comparisons = {}
    for key, (repo, ref) in REFS.items():
        pin = north["commit"] if key == "north-star" else matrix["sources"][key]["sha"]
        observation = result["repositories"][repo]
        status = pin_status(observation["branches"], ref, pin) if observation["status"] == "current" else "stale observation"
        head = observation["branches"].get(ref, {}).get("head")
        if status == "stale" and head:
            token = (repo, pin, head)
            if token not in comparisons:
                try:
                    comparison, _ = http(f"https://api.github.com/repos/{repo}/compare/{pin}...{head}", timeout=8)
                    comparisons[token] = comparison.get("status")
                except (OSError, ValueError, KeyError):
                    comparisons[token] = None
            if comparisons[token] == "ahead":
                status = "ahead (proof stale)"
            elif comparisons[token] == "behind":
                status = "behind pinned evidence"
            elif comparisons[token] == "diverged":
                status = "diverged (proof stale)"
        result["evidence_refs"][key] = {"repo": repo, "ref": ref, "pin": pin, "head": head, "status": status}
    return result



def signature(value):
    """Only actual inventory/status transitions count as changed."""
    return {repo: (row.get("status"), {name: item["head"] for name, item in row.get("branches", {}).items()
                                      if item["change"] != "removed"})
            for repo, row in value.get("repositories", {}).items()}


def publication_reason(previous, result):
    """Best-effort publish decision; never mark a failed observation fresh."""
    if signature(previous) != signature(result):
        return "changed"
    if result.get("status") != "current" or any(
        result.get("repositories", {}).get(repo, {}).get("status") != "current" for repo in REPOS
    ):
        return "unchanged"
    try:
        old = dt.datetime.fromisoformat(previous["observed_at"].replace("Z", "+00:00"))
        new = dt.datetime.fromisoformat(result["observed_at"].replace("Z", "+00:00"))
        age = (new - old).total_seconds()
    except (KeyError, ValueError, TypeError, AttributeError):
        # An absent/invalid previously published timestamp needs one real refresh.
        return "heartbeat"
    return "heartbeat" if age < 0 or age >= 3600 else "unchanged"


def test():
    a, b = "a" * 40, "b" * 40
    result = compare({"development": {"head": a}, "deleted": {"head": a}}, {"development": b, "new": a})
    assert result["deleted"]["change"] == "removed" and result["new"]["change"] == "new"
    assert result["development"]["change"] == "changed"
    assert pin_status(result, "development", a) == "stale"
    assert pin_status(result, "new", a) == "matches"
    assert pin_status(result, "deleted", a) == "removed"
    assert pin_status(result, "missing", a) == "unobserved"
    from copy import deepcopy
    from unittest.mock import patch
    before = {"schema": 1, "observed_at": "2026-12-25T01:00:00Z", "status": "current",
              "repositories": {repo: {"status": "current", "observed_at": "2026-12-25T01:00:00Z",
                                       "branches": {"development": {"head": a, "change": "unchanged"}}} for repo in REPOS}}
    recent = deepcopy(before)
    recent["observed_at"] = "2026-12-25T01:59:59Z"
    assert publication_reason(before, recent) == "unchanged"
    recent["observed_at"] = "2026-12-25T02:00:00Z"
    assert publication_reason(before, recent) == "heartbeat"
    recent["observed_at"] = "2026-12-25T00:59:59Z"
    assert publication_reason(before, recent) == "heartbeat"
    unknown_time = deepcopy(before)
    unknown_time["observed_at"] = None
    assert publication_reason(unknown_time, recent) == "heartbeat"
    changed = deepcopy(before)
    changed["repositories"][REPOS[0]]["branches"]["development"]["head"] = b
    assert publication_reason(before, changed) == "changed"
    removed = deepcopy(before)
    removed["repositories"][REPOS[0]]["branches"]["development"]["change"] = "removed"
    assert publication_reason(before, removed) == "changed"
    added = deepcopy(before)
    added["repositories"][REPOS[0]]["branches"]["new"] = {"head": b, "change": "new"}
    assert publication_reason(before, added) == "changed"
    # Genuine failure of both public methods retains exact last-known heads and
    # timestamps. A stale transition publishes; repeated stale results do not.
    matrix = {"sources": {key: {"sha": a} for key in REFS if key != "north-star"}}
    north = {"commit": a}
    unchanged_proof = deepcopy((matrix, north))
    with patch(__name__ + ".fetch_branches", side_effect=OSError("REST unavailable")), \
         patch(__name__ + ".git_branches", side_effect=OSError("Git unavailable")):
        failure = observe(before, matrix, north)
    assert failure["status"] == "stale"
    for repo in REPOS:
        assert failure["repositories"][repo]["branches"] == before["repositories"][repo]["branches"]
        assert failure["repositories"][repo]["observed_at"] == before["repositories"][repo]["observed_at"]
    assert all(ref["status"] == "stale observation" for ref in failure["evidence_refs"].values())
    assert publication_reason(before, failure) == "changed"
    later_failure = deepcopy(failure)
    later_failure["observed_at"] = "2026-12-26T01:00:00Z"
    assert publication_reason(failure, later_failure) == "unchanged"
    assert publication_reason(failure, before) == "changed"  # recovery
    partial = deepcopy(before)
    partial["repositories"][REPOS[0]]["status"] = "stale"
    partial["status"] = "stale"
    partial["observed_at"] = "2026-12-26T01:00:00Z"
    assert publication_reason(partial, partial) == "unchanged"
    assert (matrix, north) == unchanged_proof
    print("Branch fixtures passed: add/delete/change/match/unknown, recent and 60-minute heartbeat, stale retention, repeat failure, recovery and unchanged proof inputs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--previous-url", help="public earlier observation for detecting branch removals")
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--github-output", action="store_true")
    args = parser.parse_args()
    if args.test:
        test()
        return
    if args.refresh:
        previous = json.loads(OUT.read_text()) if OUT.exists() else {}
        if args.previous_url:
            try:
                remote, _ = http(args.previous_url)
                if remote.get("schema") == 1:
                    previous = remote
            except (OSError, ValueError, KeyError):
                pass
        matrix = json.loads((ROOT / "data/platform-support.json").read_text())
        north = json.loads((ROOT / "data/north-star.json").read_text())
        result = observe(previous, matrix, north)
        reason = publication_reason(previous, result)
        if args.github_output:
            with open(os.environ["GITHUB_OUTPUT"], "a") as handle:
                handle.write(f"changed={str(reason == 'changed').lower()}\n")
                handle.write(f"publish={str(reason != 'unchanged').lower()}\n")
                handle.write(f"reason={reason}\n")
        print(f"Publication decision: {reason}")
        rendered = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
        OUT.write_text(rendered)
        PUBLIC.parent.mkdir(exist_ok=True, parents=True)
        PUBLIC.write_text(rendered)
        print(f"Branch observation: {result['status']}; {sum(len(r['branches']) for r in result['repositories'].values())} refs")
    else:
        result = json.loads(OUT.read_text())
        assert result == json.loads(PUBLIC.read_text()) and result["schema"] == 1
        assert set(result["repositories"]) == set(REPOS)
        for row in result["evidence_refs"].values():
            assert SHA.fullmatch(row["pin"]) and (row["head"] is None or SHA.fullmatch(row["head"]))
        print("Branch snapshot and public JSON match")


if __name__ == "__main__":
    main()
