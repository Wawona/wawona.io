#!/usr/bin/env python3
"""Validate the reviewed support snapshot; optionally resync from immutable public inputs."""
import argparse
import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "data/platform-support.json"
STATUS_IDS = {"verified", "partial", "blocked", "not-run", "not-applicable", "unknown"}
SHA = re.compile(r"[0-9a-f]{40}")
HASH = re.compile(r"[0-9a-f]{64}")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(content):
    return hashlib.sha256(content).hexdigest()


def fetch(source, path=None):
    url = f"https://raw.githubusercontent.com/{source['repo']}/{source['sha']}/{path or source['path']}"
    with urllib.request.urlopen(url, timeout=40) as f:
        return f.read()


def read_platforms(content):
    manifest = json.loads(content)
    keys = ("id", "label", "exact_host", "product", "exact_ui")
    result = [{k: t[k] for k in keys} for t in manifest["targets"]]
    require(set(manifest["aliases"]["ALL_TARGETS"]) == {t["id"] for t in result},
            "Platform manifest disagrees with ALL_TARGETS")
    return result


def read_protocols(content):
    records = []
    group = None
    for line in content.decode().splitlines():
        if line.startswith("## "):
            group = line[3:]
        if line.startswith("| `"):
            name, version, origin, implementation, catalog, *_ = [
                cell.strip() for cell in line.split("|")[1:-1]
            ]
            path = implementation.strip("`").split(" (")[0]
            records.append(dict(id=name.strip("`"), version=version, group=group,
                                catalog=catalog, path=path if path.startswith("src/") else ""))
    require(records, "No protocol records parsed")
    return records


def ids(records):
    values = [record["id"] for record in records]
    require(len(values) == len(set(values)), "Duplicate IDs in snapshot")
    return set(values)


def validate(data, check_images=True):
    target_ids = ids(data["targets"])
    gate_ids = ids(data["gates"])
    protocol_ids = ids(data["protocols"])
    require(ids(data["statuses"]) == STATUS_IDS, "Unknown/missing status labels")
    grouped = [target for group in data["groups"] for target in group["targets"]]
    require(len(grouped) == len(target_ids) and set(grouped) == target_ids,
            "Platform tiles must exactly match manifest targets")
    require(data["scope_sha"] == data["sources"]["scope"]["sha"] == data["sources"]["registry"]["sha"],
            "Scope and protocol registry must share a commit pin")
    for key, source in data["sources"].items():
        require(SHA.fullmatch(source["sha"]), f"{key}: unpinned source")
        require(source["repo"] in {"Wawona/Wawona", "Wawona/exact"}, f"{key}: unexpected repo")
        require(source["pr"] > 0 and source["path"] and source["note"], f"{key}: missing source fields")
    for name, allowed in (("claims", gate_ids), ("protocol_claims", protocol_ids)):
        for target, claims in data[name].items():
            require(target in target_ids, f"{name}: unknown target {target}")
            for gate, claim in claims.items():
                require(gate in allowed, f"{name}: unknown gate {gate}")
                require(claim["status"] in STATUS_IDS - {"unknown"}, f"{target}/{gate}: invalid explicit status")
                require(claim["source"] in data["sources"] and claim["note"], f"{target}/{gate}: no evidence")
    for target, claim in data["protocol_defaults"].items():
        require(target in target_ids, f"Protocol default: unknown target {target}")
        require(claim["status"] == "not-applicable" and claim["source"] in data["sources"] and claim["note"], "Invalid protocol default")
    for shot in data["screenshots"]:
        require(shot["target"] in target_ids, "Screenshot target missing from scope")
        require(shot["source"] in data["sources"], "Screenshot source missing")
        require(HASH.fullmatch(shot["sha256"]) and HASH.fullmatch(shot["local_sha256"]), "Missing screenshot digest")
        gallery = ROOT / "content/gallery" / (shot["gallery_id"] + ".md")
        text = gallery.read_text()
        match = re.search(r'^local_image = "(/images/wawona-screenshots/[^"]+\.jpg)"$', text, re.M)
        require(match, f"{gallery.name}: no catalog JPEG")
        local = ROOT / "static" / match.group(1).lstrip("/")
        require(not check_images or digest(local.read_bytes()) == shot["local_sha256"], f"{local.name}: digest mismatch")
        require(data["sources"][shot["source"]]["sha"] in text and shot["path"] in text,
                f"{gallery.name}: immutable original link missing")
    print(f"Support snapshot OK: {len(target_ids)} targets, {len(gate_ids)} capability gates, "
          f"{len(protocol_ids)} protocol interfaces, {len(data['screenshots'])} screenshot records")


def upstream(data, sync):
    target_records = read_platforms(fetch(data["sources"]["scope"]))
    protocol_records = read_protocols(fetch(data["sources"]["registry"]))
    if sync:
        data["targets"] = target_records
        data["protocols"] = protocol_records
    else:
        require(data["targets"] == target_records, "Pinned manifest differs from snapshot")
        require(data["protocols"] == protocol_records, "Pinned registry differs from snapshot")
    validate(data, check_images=not sync)
    for shot in data["screenshots"]:
        original = fetch(data["sources"][shot["source"]], shot["path"])
        require(digest(original) == shot["sha256"], f"{shot['gallery_id']}: upstream image changed")
        if sync:
            # The image source is already hashed and pinned. Never silently change
            # evidence or the as-of timestamp merely because a remote PR moved.
            from io import BytesIO
            from PIL import Image
            image = Image.open(BytesIO(original))
            require(image.size == (shot["original_width"], shot["original_height"]), "Original dimensions differ")
            image.thumbnail((960, 960), Image.Resampling.LANCZOS)
            gallery = ROOT / "content/gallery" / (shot["gallery_id"] + ".md")
            local = ROOT / "static/images/wawona-screenshots" / (shot["gallery_id"] + ".jpg")
            image.convert("RGB").save(local, quality=88, optimize=True, progressive=True)
            shot["local_sha256"] = digest(local.read_bytes())
            text = re.sub(r"^width = \d+$", f"width = {image.width}", gallery.read_text(), flags=re.M)
            text = re.sub(r"^height = \d+$", f"height = {image.height}", text, flags=re.M)
            gallery.write_text(text)
    if sync:
        SNAPSHOT.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    print("Immutable upstream scope, registry and screenshot digests confirmed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--verify-upstream", action="store_true", help="Fetch pinned manifest, registry and image bytes; no writes")
    action.add_argument("--sync", action="store_true", help="Resync pinned scope/registry and JPEGs (requires Pillow); does not advance evidence")
    args = parser.parse_args()
    data = json.loads(SNAPSHOT.read_text())
    validate(data, check_images=not args.sync)
    if args.verify_upstream or args.sync:
        upstream(data, args.sync)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError) as error:
        sys.exit(f"Support snapshot error: {error}")
