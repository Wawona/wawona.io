#!/usr/bin/env python3
"""Import immutable North Star policy and proof ledger; refuse invalid receipts."""
import argparse
import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/north-star.json"
MATRIX = ROOT / "data/platform-support.json"
PATHS = {
    "policy": "docs/compliance/north-star-policy.json",
    "ledger": "docs/compliance/north-star-evidence.json",
    "scope": "platforms.json",
    "registry": "docs/protocol-status.md",
    "north_star": "NORTH_STAR.md",
}
PIN_FIELDS = ("wawona_sha", "exact_sha", "device", "os", "arch", "sdk")
STATUSES = {"verified", "unavailable", "partial", "blocked", "not_run", "unknown"}
MAPPINGS = {"native", "adapted", "unavailable", "unknown"}
SHA = re.compile("[0-9a-f]{40}")
DIGEST = re.compile("[0-9a-f]{64}")
IMMUTABLE = re.compile(r"https://github\.com/[^/]+/[^/]+/(?:(?:commit|blob)/[0-9a-f]{40}(?:/.*)?|actions/runs/[0-9]+(?:/.*)?)$")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(value).hexdigest()


def canon(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def fetch(sha, path):
    require(SHA.fullmatch(sha), "North Star must use a full Wawona commit SHA")
    with urllib.request.urlopen(f"https://raw.githubusercontent.com/Wawona/Wawona/{sha}/{path}", timeout=45) as response:
        return response.read()


def nonempty(value, key):
    require(isinstance(value.get(key), str) and value[key].strip(), f"missing {key}")
    return value[key]


def pins(value):
    for field in PIN_FIELDS:
        nonempty(value, field)
        if field.endswith("_sha"):
            require(SHA.fullmatch(value[field]), f"malformed {field}")


def artifact_path(path):
    parsed = PurePosixPath(path)
    require(not parsed.is_absolute() and parsed.parts[:2] == ("docs", "evidence")
            and all(p not in {".", ".."} for p in path.split("/")) and len(parsed.parts) > 2,
            "artifact path must remain under docs/evidence")


def as_index(rows):
    index = {}
    for row in rows:
        slot = index.setdefault(row["target"], {}).setdefault(row["subject"], [])
        require(not any(r["profile"] == row["profile"] for r in slot), "duplicate target/profile/subject")
        slot.append(row)
    return index


def validate(snapshot, matrix):
    require(snapshot["schema"] == 1 and SHA.fullmatch(snapshot["commit"]), "bad snapshot schema/pin")
    require(set(snapshot["source_sha256"]) == set(PATHS)
            and all(DIGEST.fullmatch(h) for h in snapshot["source_sha256"].values()), "unhashed source")
    require(snapshot["payload_sha256"] == digest(canon({k: snapshot[k] for k in ("policy", "claims", "release_targets", "registry_receipts")})),
            "snapshot policy/claim payload changed without sync")
    policy = snapshot["policy"]
    require(policy["schema"] == 1 and policy["alias"] == "ALL_TARGETS", "invalid policy schema/alias")
    targets = {t["id"] for t in matrix["targets"]}
    require(set(policy["profiles"]) == targets, "North Star scope disagrees with atlas")
    require(set(matrix["work"]) == targets, "engineering work coverage disagrees with scope")
    for target, work in matrix["work"].items():
        require(work["priority"] in {"P0", "P1", "P2"} and work["source"] in matrix["sources"]
                and work["use_case"] and work["next"], f"{target}: invalid work item")
    gates = set(policy["gates"])
    require(len(gates) == len(policy["gates"]) and gates, "duplicate/missing policy gates")
    protocols = {f"protocol:{p['id']}": p["version"] for p in matrix["protocols"]}
    for target, profile in policy["profiles"].items():
        for key in ("native_ui", "input", "windows", "constraints", "release_kind"):
            nonempty(profile, key)
        require(set(profile["release_gates"]) == gates, "omitted required release gate")
        allowed = {"graphics_gpu"} if profile["release_kind"] == "rootless" else {
            "graphics_gpu", "real_client_pixels", "graphics_cpu", "protocol_behavior"}
        require(profile["release_kind"] == ("restricted_templates" if target in {"carplay", "android_auto"} else "rootless")
                and set(profile["conditional_gates"]) <= allowed, "bad policy gate exemption")
    claim_index = {}
    accepted = 0
    for target, subjects in snapshot["claims"].items():
        require(target in targets, "unknown target")
        for subject, claims in subjects.items():
            require(subject in gates or subject in protocols, "unknown subject")
            require(isinstance(claims, list) and claims, "empty claim index")
            for claim in claims:
                require(claim["target"] == target and claim["subject"] == subject, "claim/index mismatch")
                profile = nonempty(claim, "profile")
                nonempty(claim, "note")
                require(claim["status"] in STATUSES, "unknown proof status")
                key = (target, profile, subject)
                require(key not in claim_index, "duplicate claim")
                claim_index[key] = claim
                if subject in protocols:
                    require(claim["version"] == protocols[subject] and claim["mapping"] in MAPPINGS, "protocol version/mapping mismatch")
                if claim["status"] in {"verified", "unavailable"}:
                    accepted += 1
                    pins(claim)
                    for k in ("command", "expected", "observed", "source_url"):
                        nonempty(claim, k)
                    require(IMMUTABLE.fullmatch(claim["source_url"]), "mutable/invalid source link")
                    require(type(claim["exit_code"]) is int and claim["exit_code"] == 0, "proof requires exit code 0")
                    require(isinstance(claim["artifacts"], list) and claim["artifacts"], "missing artifacts")
                    for artifact in claim["artifacts"]:
                        artifact_path(artifact["path"])
                        require(DIGEST.fullmatch(artifact["sha256"]), "bad artifact hash")
                        require(snapshot["artifact_sha256"].get(artifact["path"]) == artifact["sha256"], "unverified artifact bytes")
                    if subject in protocols or subject == "protocol_advertisement":
                        receipt = claim["registry_receipt"]
                        artifact_path(receipt["path"])
                        require(DIGEST.fullmatch(receipt["sha256"]) and snapshot["artifact_sha256"].get(receipt["path"]) == receipt["sha256"], "registry receipt hash missing")
                        capture = snapshot["registry_receipts"][receipt["path"]]
                        require(all(capture[k] == claim[k] for k in (*PIN_FIELDS, "target", "profile")), "registry receipt pin/profile mismatch")
                        advertised = capture["advertised"]
                        require(isinstance(advertised, dict), "registry receipt missing advertised map")
                        for name, version in advertised.items():
                            key = "protocol:" + name
                            require(key in protocols and protocols[key].isdigit() and type(version) is int and 0 < version <= int(protocols[key]), "invalid advertised protocol/version")
                        if subject in protocols:
                            name = subject.removeprefix("protocol:")
                            if claim["status"] == "verified":
                                require(name in advertised and type(claim["tested_version"]) is int and claim["tested_version"] == advertised[name], "behavior version differs from live registry")
                            else:
                                require(name not in advertised, "unavailable protocol advertised")
                    if subject in protocols:
                        require(claim.get("advertisement_verified") is True, "registry test missing")
                        if claim["status"] == "verified":
                            require(claim["mapping"] in {"native", "adapted"} and claim.get("behavior_verified") is True,
                                    "no verified native/adapted behavior")
                        else:
                            require(claim["mapping"] == "unavailable", "unavailable mapping required")
                    if claim["status"] == "unavailable":
                        require(nonempty(claim, "limitation_source").startswith("https://") and claim.get("negative_test_verified") is True,
                                "unavailability requires limitation and negative test")
                elif "source_url" in claim:
                    require(IMMUTABLE.fullmatch(claim["source_url"]), "mutable/invalid optional source")
    release_keys = set()
    for release in snapshot["release_targets"]:
        target, profile = release["target"], nonempty(release, "profile")
        require(target in targets and (target, profile) not in release_keys, "invalid release profile")
        pins(release)
        release_keys.add((target, profile))
        require(policy["profiles"][target]["release_kind"] != "restricted_templates" or
                not release.get("arbitrary_client_surfaces"), "unsafe vehicle release claim")
        for subject in gates | set(protocols):
            claim = claim_index.get((target, profile, subject))
            require(claim is not None, "incomplete release profile")
            allowed_unavailable = subject in protocols or subject in policy["profiles"][target]["conditional_gates"]
            require(claim["status"] == "verified" or (allowed_unavailable and claim["status"] == "unavailable"),
                    "unverified mandatory release gate")
            require(all(claim[k] == release[k] for k in PIN_FIELDS), "release claim pin/profile mismatch")
        gate_receipt = claim_index[(target, profile, "protocol_advertisement")]["registry_receipt"]["sha256"]
        for subject in protocols:
            require(claim_index[(target, profile, subject)]["registry_receipt"]["sha256"] == gate_receipt, "release protocol registry receipts disagree")
    return len(claim_index), accepted, len(release_keys)


def import_snapshot(sha, matrix):
    raw = {key: fetch(sha, path) for key, path in PATHS.items()}
    policy = json.loads(raw["policy"])
    ledger = json.loads(raw["ledger"])
    require(ledger["schema"] == 1, "bad canonical evidence schema")
    scope = json.loads(raw["scope"])
    ids = set(scope["aliases"]["ALL_TARGETS"])
    require(ids == {t["id"] for t in scope["targets"]} == {t["id"] for t in matrix["targets"]}, "scope drift")
    protocol_rows = {row.split("|")[1].strip(" `"): row.split("|")[2].strip()
                     for row in raw["registry"].decode().splitlines() if row.startswith("| `")}
    require(protocol_rows == {p["id"]: p["version"] for p in matrix["protocols"]}, "catalog version drift")
    claims = as_index(ledger["claims"])
    payload = {"policy": policy, "claims": claims, "release_targets": ledger["release_targets"], "registry_receipts": {}}
    artifact_sha256 = {}
    for claim in ledger["claims"]:
        if claim["status"] not in {"verified", "unavailable"}:
            continue
        artifacts = list(claim["artifacts"])
        is_registry = claim["subject"].startswith("protocol:") or claim["subject"] == "protocol_advertisement"
        if is_registry:
            artifacts.append(claim["registry_receipt"])
        for artifact in artifacts:
            artifact_path(artifact["path"])
            if artifact["path"] not in artifact_sha256:
                content = fetch(sha, artifact["path"])
                require(content, "empty artifact")
                artifact_sha256[artifact["path"]] = digest(content)
                if is_registry and artifact["path"] == claim["registry_receipt"]["path"]:
                    payload["registry_receipts"][artifact["path"]] = json.loads(content)
            if is_registry and artifact["path"] == claim["registry_receipt"]["path"] and artifact["path"] not in payload["registry_receipts"]:
                payload["registry_receipts"][artifact["path"]] = json.loads(fetch(sha, artifact["path"]))
            require(artifact_sha256[artifact["path"]] == artifact["sha256"], "artifact SHA-256 mismatch")
    snapshot = {"schema": 1, "commit": sha, "source_sha256": {key: digest(b) for key, b in raw.items()},
                "artifact_sha256": artifact_sha256, **payload, "payload_sha256": digest(canon(payload))}
    validate(snapshot, matrix)
    return snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--pin", help="import reviewed immutable Wawona commit")
    action.add_argument("--follow-development", action="store_true", help="validate newly observed development/master ledger or retain last reviewed pin")
    action.add_argument("--verify-upstream", action="store_true", help="re-fetch immutable sources/artifacts and compare")
    args = parser.parse_args()
    matrix = json.loads(MATRIX.read_text())
    if args.pin:
        snapshot = import_snapshot(args.pin, matrix)
        OUT.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n")
    else:
        snapshot = json.loads(OUT.read_text())
    if args.follow_development:
        branches_path = ROOT / "data/branch-observation.json"
        branches = json.loads(branches_path.read_text())
        observed = branches["repositories"]["Wawona/Wawona"]
        follow = {"status": "retained", "pin": snapshot["commit"], "note": "No valid newer canonical ledger imported."}
        if observed["status"] == "current":
            import_errors = []
            refs = ("development",) if observed["branches"].get("development", {}).get("change") not in (None, "removed") else ("master",)
            for ref in refs:
                row = observed["branches"].get(ref)
                if not row or row["change"] == "removed":
                    continue
                if row["head"] == snapshot["commit"]:
                    follow = {"status": "current", "pin": snapshot["commit"], "ref": ref}
                    break
                try:
                    candidate = import_snapshot(row["head"], matrix)
                except (OSError, ValueError, KeyError, TypeError) as error:
                    import_errors.append(f"{ref}: {str(error)[:140]}")
                    continue
                # Canonical proof is only published after exact-ledger validation;
                # development is preferred over older master. Never mutate claims
                # from historical development evidence.
                snapshot = candidate
                OUT.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n")
                follow = {"status": "validated", "pin": snapshot["commit"], "ref": ref}
                break
            if follow["status"] == "retained" and import_errors:
                follow["note"] = "; ".join(import_errors)
        else:
            follow["note"] = "Public branch observation stale; retained pinned validated ledger."
        branches["north_star_follow"] = follow
        if follow.get("ref"):
            branches["evidence_refs"]["north-star"] = {"repo": "Wawona/Wawona", "ref": follow["ref"],
                "pin": follow["pin"], "head": follow["pin"], "status": "matches"}
        rendered = json.dumps(branches, indent=2, ensure_ascii=False) + "\n"
        branches_path.write_text(rendered)
        (ROOT / "static/data/branches-v1.json").write_text(rendered)
    claims, accepted, releases = validate(snapshot, matrix)
    if args.verify_upstream:
        require(import_snapshot(snapshot["commit"], matrix) == snapshot, "snapshot differs from immutable sources")
    print(f"North Star: {len(matrix['targets'])} targets; {claims} device claims; {accepted} accepted proof receipts; {releases} release profiles")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError) as error:
        sys.exit(f"North Star validation failed: {error}")
