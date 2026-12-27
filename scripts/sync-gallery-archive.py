#!/usr/bin/env python3
"""Prepare reviewed gallery pages and JPEG derivatives from one immutable source.

No Discord access. The checked-in public export owns only archive-<sha256>
generated files. Legacy gallery pages are never modified or removed.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import subprocess
import sys
import warnings
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
LOCK = "data/gallery-archive-lock.json"
EXPORT = "static/data/gallery-archive-v1.json"
STATE = "data/gallery-archive-state.json"
MANIFEST = "docs/gallery/manifest-v1.json"
SHA = re.compile(r"[0-9a-f]{64}")
COMMIT = re.compile(r"[0-9a-f]{40}")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z")
MAX_BYTES = 32 * 1024 * 1024
MAX_PIXELS = 32 * 1024 * 1024
MAX_DIM = 8192


def require(condition, message):
    if not condition:
        raise ValueError(message)


def keys(obj, expected, label):
    require(type(obj) is dict and set(obj) == set(expected.split()), f"{label}: invalid fields")


def decode_json(blob):
    def unique(pairs):
        data = {}
        for key, value in pairs:
            require(key not in data, "duplicate JSON key")
            data[key] = value
        return data
    return json.loads(blob, object_pairs_hook=unique, parse_constant=lambda _: (_ for _ in ()).throw(ValueError("invalid JSON number")))


def encode_json(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def sha(value):
    return type(value) is str and SHA.fullmatch(value) is not None


def identifier(value):
    return type(value) is str and value.startswith("sha256:") and sha(value[7:])


def positive(value, ceiling=2**31-1):
    return type(value) is int and 0 < value <= ceiling


def stamp(value, optional=False):
    if optional and value is None:
        return None
    require(type(value) is str and DATE.fullmatch(value), "invalid timestamp")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def clean_text(value, limit):
    require(type(value) is str and 0 < len(value.encode("utf-8")) <= limit and value == value.strip()
            and all(ord(c) >= 32 and ord(c) != 127 for c in value), "invalid public text")
    # Reject bidirectional/control/invisible format characters; approved text is
    # rendered as text, not Markdown or executable template fragments.
    import unicodedata
    require(not any(unicodedata.category(c) == "Cf" for c in value), "invalid public text")
    require(not any(x in value for x in ("<", ">", "\\", "://")), "unsafe public text")
    return value


def labels(value):
    require(type(value) is list and len(value) <= 32, "invalid label list")
    for label in value:
        clean_text(label, 80)
    require(len({v.casefold() for v in value}) == len(value), "duplicate label")


def evidence_url(e):
    keys(e, "repo commit path", "evidence")
    require(e["repo"] in ("Wawona/Wawona", "Wawona/exact"), "invalid evidence repository")
    require(type(e["commit"]) is str and COMMIT.fullmatch(e["commit"]), "unpinned evidence")
    path = e["path"]
    require(type(path) is str and 0 < len(path) <= 500 and all(
        re.fullmatch(r"[A-Za-z0-9._-]+", p) and p not in (".", "..")
        for p in path.split("/")), "unsafe evidence path")
    return f"https://github.com/{e['repo']}/blob/{e['commit']}/{quote(path, safe='/')}"


def validate(raw):
    keys(raw, "schema_version entries tombstones", "manifest")
    require(type(raw["schema_version"]) is int and raw["schema_version"] == 1, "unknown manifest version")
    require(type(raw["entries"]) is list and type(raw["tombstones"]) is list
            and len(raw["entries"]) <= 5000 and len(raw["tombstones"]) <= 5000, "invalid or oversized manifest")
    seen, source_keys = set(), set()
    for e in raw["entries"]:
        keys(e, "id asset title description alt platforms devices features status revision metadata_modified_at reviewed_at privacy sources evidence", "entry")
        a = e["asset"]
        keys(a, "path sha256 bytes width height mime", "asset")
        require(sha(a["sha256"]) and e["id"] == "sha256:" + a["sha256"]
                and a["path"] == "assets/" + a["sha256"] + ".png", "asset identity/path mismatch")
        require(a["mime"] == "image/png" and positive(a["bytes"], MAX_BYTES)
                and positive(a["width"], MAX_DIM) and positive(a["height"], MAX_DIM)
                and a["width"] * a["height"] <= MAX_PIXELS, "unsupported asset or dimensions")
        require(e["id"] not in seen, "duplicate asset")
        seen.add(e["id"])
        for label, limit in (("title", 160), ("description", 1000), ("alt", 300)):
            clean_text(e[label], limit)
        for label in ("platforms", "devices", "features"):
            labels(e[label])
        require(e["status"] in ("historical", "current", "unknown") and e["privacy"] == "approved"
                and positive(e["revision"]), "entry not approved or invalid")
        modified, reviewed = stamp(e["metadata_modified_at"]), stamp(e["reviewed_at"])
        require(reviewed >= modified, "review predates metadata")
        require(type(e["sources"]) is list and 0 < len(e["sources"]) <= 100, "missing source consent")
        for s in e["sources"]:
            keys(s, "source_key posted_at imported_at created_at source_modified_at permission consent_ref", "source")
            require(identifier(s["source_key"]) and identifier(s["consent_ref"])
                    and s["permission"] in ("owner", "contributor-granted"), "missing publication permission")
            require(s["source_key"] not in source_keys, "duplicate source reference")
            source_keys.add(s["source_key"])
            posted, imported = stamp(s["posted_at"]), stamp(s["imported_at"])
            created, edited = stamp(s["created_at"], True), stamp(s["source_modified_at"], True)
            require(posted <= imported <= reviewed and (created is None or created <= posted)
                    and (edited is None or posted <= edited <= reviewed), "source chronology invalid")
        require(type(e["evidence"]) is list and len(e["evidence"]) <= 24, "invalid evidence")
        urls = [evidence_url(ev) for ev in e["evidence"]]
        require(len(urls) == len(set(urls)), "duplicate evidence")
        require(e["status"] != "current" or bool(urls), "current status requires immutable evidence")
    for t in raw["tombstones"]:
        keys(t, "id removed_at revision reason", "tombstone")
        require(identifier(t["id"]) and t["id"] not in seen and positive(t["revision"])
                and t["reason"] in ("consent-withdrawn", "source-removed", "privacy", "superseded"), "invalid tombstone")
        stamp(t["removed_at"])
        seen.add(t["id"])
    return raw


def lock_at(site):
    lock = decode_json((site / LOCK).read_bytes())
    keys(lock, "schema_version source", "lock")
    require(type(lock["schema_version"]) is int and lock["schema_version"] == 1, "unknown lock version")
    source = lock["source"]
    if source is not None:
        keys(source, "repo commit manifest_sha256", "source pin")
        require(source["repo"] == "Wawona/Wawona" and type(source["commit"]) is str
                and COMMIT.fullmatch(source["commit"]) and sha(source["manifest_sha256"]), "unapproved or unpinned source")
    return source


def git_blob(checkout, source, path):
    # Read the exact pinned tree, not mutable worktree bytes. Only known or
    # validated repository-relative paths may arrive here.
    spec = source["commit"] + ":" + path
    cmd = ["git", "-C", str(checkout), "cat-file"]
    size = int(subprocess.check_output(cmd + ["-s", spec], text=True).strip())
    require(0 < size <= MAX_BYTES, "source object size outside limit")
    return subprocess.check_output(cmd + ["blob", spec])


def jpeg_derivative(blob, asset):
    from PIL import Image, __version__
    require(__version__ == "13.0.0", "Pillow 13.0.0 is required")
    require(digest(blob) == asset["sha256"] and len(blob) == asset["bytes"], "asset digest/length mismatch")
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(blob)) as probe:
            require(probe.format == "PNG" and probe.size == (asset["width"], asset["height"])
                    and getattr(probe, "n_frames", 1) == 1, "decoded asset differs from manifest")
            probe.verify()
        with Image.open(io.BytesIO(blob)) as im:
            require(im.size == (asset["width"], asset["height"]), "image geometry changed")
            im.load()
            # White is explicit for transparent native screenshots. Never carry
            # metadata into the web derivative, even from sanitized originals.
            rgba = im.convert("RGBA")
            rgb = Image.new("RGB", rgba.size, "white")
            rgb.paste(rgba, mask=rgba.getchannel("A"))
            out = io.BytesIO()
            rgb.save(out, format="JPEG", quality=88, optimize=True, progressive=True)
            return out.getvalue(), rgb.size


def paths(id_):
    require(identifier(id_), "invalid owned identifier")
    slug = "archive-" + id_[7:]
    return f"content/gallery/{slug}.md", f"static/images/wawona-screenshots/{slug}.jpg"


def prior_export(site):
    data = decode_json((site / EXPORT).read_bytes())
    keys(data, "schema_version source_revision entries facets", "public export")
    state = decode_json((site / STATE).read_bytes())
    keys(state, "schema_version tombstones", "archive state")
    require(state["schema_version"] == 1, "unknown state version")
    data["tombstones"] = state["tombstones"]
    require(type(data["schema_version"]) is int and data["schema_version"] == 1, "unknown export version")
    require(type(data["entries"]) is list and type(data["tombstones"]) is list, "invalid public export")
    seen = set()
    for e in data["entries"] + data["tombstones"]:
        require(type(e) is dict and identifier(e.get("id")) and e["id"] not in seen
                and positive(e.get("revision")), "invalid ownership record")
        seen.add(e["id"])
    return data


def plan(site, source, raw, read_asset):
    validate(raw)
    old = prior_export(site)
    entries = {e["id"]: e for e in raw["entries"]}
    tombstones = {t["id"]: t for t in raw["tombstones"]}
    for e in old["entries"]:
        id_ = e["id"]
        require(id_ in entries or id_ in tombstones, "previous entry missing without tombstone")
        if id_ in entries:
            require(entries[id_]["revision"] >= e["revision"], "revision rollback")
        else:
            require(tombstones[id_]["revision"] > e["revision"], "tombstone revision must advance")
    for t in old["tombstones"]:
        require(t["id"] in tombstones and tombstones[t["id"]] == t, "tombstone removed or modified")
    generated, public = {}, []
    old_by_id = {e["id"]: e for e in old["entries"]}
    for e in sorted(raw["entries"], key=lambda x: (min(stamp(s["posted_at"]) for s in x["sources"]), x["id"]), reverse=True):
        asset = e["asset"]
        image, (width, height) = jpeg_derivative(read_asset(asset["path"]), asset)
        md, jpg = paths(e["id"])
        slug = Path(md).stem
        first = min(e["sources"], key=lambda s: stamp(s["posted_at"]))
        imported = min(e["sources"], key=lambda s: stamp(s["imported_at"]))["imported_at"]
        edited = max((s["source_modified_at"] for s in e["sources"] if s["source_modified_at"] is not None), key=stamp, default=None)
        # Job metadata is not the photograph's creation date.
        created_values = {s["created_at"] for s in e["sources"]}
        created = next(iter(created_values)) if len(created_values) == 1 else None
        row = {
            "id": e["id"], "slug": slug, "title": e["title"], "description": e["description"], "alt": e["alt"],
            "platforms": e["platforms"], "devices": e["devices"], "features": e["features"],
            "status": e["status"], "revision": e["revision"], "metadata_modified_at": e["metadata_modified_at"],
            "reviewed_at": e["reviewed_at"], "posted_at": first["posted_at"], "created_at": created, "imported_at": imported, "source_modified_at": edited,
            "source_revision": source["commit"],
            "canonical_url": f"https://github.com/Wawona/Wawona/blob/{source['commit']}/{MANIFEST}",
            "asset": {"path": "/" + jpg.removeprefix("static/"), "sha256": digest(image),
                      "bytes": len(image), "width": width, "height": height, "mime": "image/jpeg"},
            "evidence": [evidence_url(ev) for ev in e["evidence"]],
        }
        old_row = old_by_id.get(e["id"])
        if old_row:
            require(stamp(row["reviewed_at"]) >= stamp(old_row["reviewed_at"]), "review date rollback")
        if old_row and row["revision"] == old_row["revision"]:
            stable = lambda x: {k: v for k, v in x.items() if k not in ("source_revision", "canonical_url")}
            require(stable(row) == stable(old_row), "metadata changed without revision")
        public.append(row)
        generated[jpg] = image
        # TOML basic strings use JSON escaping for characters allowed above.
        # The Markdown body contains no untrusted text or instructions.
        q = lambda x: json.dumps(x, ensure_ascii=False)
        generated[md] = ("+++\n"
            f"title = {q(e['title'])}\n"
            f"description = {q(e['description'])}\n"
            f"date = {first['posted_at']}\n"
            'template = "gallery-archive-item.html"\n'
            + ("in_search_index = false\n" if e["status"] == "historical" else "")
            + "\n[extra]\n"
            f"local_image = {q(row['asset']['path'])}\n"
            f"alt = {q(e['alt'])}\n"
            f"width = {width}\nheight = {height}\n"
            f"archive_id = {q(e['id'])}\n"
            + "".join(f"\n[[extra.meta]]\nproperty = {q(key)}\ncontent = {q(value)}\n" for key, value in (
                ("og:image", "https://wawona.io" + row["asset"]["path"]),
                ("og:image:alt", e["alt"]),
                ("og:image:width", str(width)),
                ("og:image:height", str(height)),
                ("article:published_time", first["posted_at"]),
                ("article:modified_time", e["metadata_modified_at"]),
            )) + "+++\n").encode()
    facets = []
    for kind in ("platforms", "devices", "features"):
        groups = {}
        for e in public:
            for label in e[kind]:
                groups.setdefault(label, []).append(e["slug"])
        facets.extend({"kind": kind, "label": label, "slugs": groups[label]}
                      for label in sorted(groups, key=str.casefold))
    export = {"schema_version": 1, "source_revision": source, "entries": public, "facets": facets}
    generated[STATE] = encode_json({"schema_version": 1, "tombstones": sorted(raw["tombstones"], key=lambda t: t["id"])})
    generated[EXPORT] = encode_json(export)
    prior_ids = {x["id"] for x in old["entries"]}
    stale = {p for id_ in prior_ids - set(entries) for p in paths(id_)}
    # A pre-existing legacy or unowned file may never be overwritten.
    owned = {x for id_ in prior_ids for x in paths(id_)}
    for p in generated:
        if p not in (EXPORT, STATE) and (site / p).exists():
            require(p in owned, "unowned gallery path collision")
    return generated, stale


def safe_target(site, path):
    target = site / path
    require(not target.is_symlink() and not any(p.is_symlink() for p in target.parents if p != site.parent),
            "symlink in output")
    return target


def ownership_check(site, export, allow_missing_jpg=False, allow_tombstoned_jpg=False):
    expected = {p for e in export["entries"] for p in paths(e["id"])}
    actual = {str(p.relative_to(site)) for pat in ("content/gallery/archive-*.md", "static/images/wawona-screenshots/archive-*.jpg")
              for p in site.glob(pat)}
    stale = {paths(t["id"])[1] for t in export["tombstones"]} & actual if allow_tombstoned_jpg else set()
    require(actual - stale <= expected and all(p.endswith(".jpg") and allow_missing_jpg for p in expected - actual),
            "unowned or missing generated gallery files")
    for p in expected | stale:
        safe_target(site, p)
    for e in export["entries"]:
        md, jpg = paths(e["id"])
        a = e["asset"]
        require(a["path"] == "/" + jpg.removeprefix("static/"), "unsafe generated file")
        target = site / jpg
        if allow_missing_jpg and not target.exists():
            continue
        blob = target.read_bytes()
        require(digest(blob) == a["sha256"] and len(blob) == a["bytes"], "public derivative mismatch")
    return stale


def archive_resize_cache(site, export):
    # Zola's source-tree thumbnail cache is not authoritative. Remove only
    # well-formed cache outputs of reviewed active/tombstoned IDs before build.
    ids = {e["id"][7:] for e in export["entries"] + export["tombstones"]}
    files = []
    for target in site.glob("static/processed_images/archive-*"):
        match = re.fullmatch(r"archive-([0-9a-f]{64})\.[0-9a-f]+\.(jpg|webp)", target.name)
        require(match is not None and match[1] in ids, "unowned archive resize cache")
        safe_target(site, str(target.relative_to(site)))
        require(target.is_file(), "unsafe archive resize cache")
        files.append(target)
    return files


def prefetch_approved(checkout, source, raw):
    # The manifest is already hash-pinned and schema/consent validated here.
    # Batch only its exact reachable asset blobs, avoiding 45 lazy fetches.
    validate(raw)
    cmd = ["git", "-C", str(checkout)]
    objects = []
    for entry in raw["entries"]:
        spec = source["commit"] + ":docs/gallery/" + entry["asset"]["path"]
        obj = subprocess.check_output(cmd + ["rev-parse", spec], text=True).strip()
        require(COMMIT.fullmatch(obj), "invalid Git object identity")
        objects.append(obj)
    if objects:
        subprocess.run(cmd + ["fetch", "--no-write-fetch-head", "--filter=blob:none", "origin", *objects], check=True)


def write_generated(site, path, body):
    target = safe_target(site, path)
    target.parent.mkdir(parents=True, exist_ok=True)
    import tempfile
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as f:
        f.write(body)
        temp = Path(f.name)
    temp.replace(target)


def verify_transition(old, current):
    active = {e["id"]: e for e in current["entries"]}
    removed = {e["id"]: e for e in current["tombstones"]}
    for e in old["entries"]:
        id_ = e["id"]
        require(id_ in active or id_ in removed, "base entry missing without tombstone")
        if id_ in active:
            new = active[id_]
            require(new["revision"] >= e["revision"] and stamp(new["reviewed_at"]) >= stamp(e["reviewed_at"]), "base entry rollback")
            if new["revision"] == e["revision"]:
                stable = lambda x: {k: v for k, v in x.items() if k not in ("source_revision", "canonical_url")}
                require(stable(new) == stable(e), "base metadata changed without revision")
        else:
            require(removed[id_]["revision"] > e["revision"], "base removal requires advanced revision")
    for t in old["tombstones"]:
        require(removed.get(t["id"]) == t, "base tombstone missing or changed")


def run(site, checkout=None, apply=False, previous=None, materialize=False, fetch_assets=False):
    source = lock_at(site)
    old = prior_export(site)
    cached_stale = ownership_check(site, old, allow_missing_jpg=apply or materialize,
                                  allow_tombstoned_jpg=materialize)
    if previous is not None:
        verify_transition(prior_export(previous), old)
    if source is None:
        require(old == {"schema_version": 1, "source_revision": None, "entries": [], "facets": [], "tombstones": []},
                "disabled import must be empty")
        subprocess.run([sys.executable, str(site / "scripts/check-gallery-refs.py"), "--check"], check=True)
        print("Gallery archive disabled: no published Discord records")
        return
    require(checkout is not None, "provide canonical Git checkout for pinned source verification")
    origin = subprocess.check_output(["git", "-C", str(checkout), "remote", "get-url", "origin"], text=True).strip()
    require(origin in ("https://github.com/Wawona/Wawona.git", "https://github.com/Wawona/Wawona"), "canonical origin mismatch")
    actual = subprocess.check_output(["git", "-C", str(checkout), "rev-parse", source["commit"] + "^{commit}"], text=True).strip()
    require(actual == source["commit"], "canonical commit mismatch")
    blob = git_blob(checkout, source, MANIFEST)
    require(digest(blob) == source["manifest_sha256"], "manifest digest mismatch")
    raw = decode_json(blob)
    if fetch_assets:
        prefetch_approved(checkout, source, raw)
    generated, stale = plan(site, source, raw, lambda p: git_blob(checkout, source, "docs/gallery/" + p))
    if apply:
        # Validate every file first; then write only owned outputs. A failed write
        # is detectable by --check and cannot silently publish a partial import.
        for path in generated:
            safe_target(site, path)
        for path, body in generated.items():
            write_generated(site, path, body)
        for path in stale:
            safe_target(site, path).unlink(missing_ok=True)
    elif materialize:
        require(not stale, "reviewed ownership differs from locked source")
        resize_cache = archive_resize_cache(site, old)
        for path, body in generated.items():
            target = safe_target(site, path)
            if not path.endswith(".jpg") or target.exists():
                require(target.is_file() and target.read_bytes() == body,
                        "reviewed text or cached JPEG differs from pinned source")
        # Check every output first; write only absent, owned JPEGs.
        for path, body in generated.items():
            if path.endswith(".jpg") and not (site / path).exists():
                write_generated(site, path, body)
        for path in cached_stale:
            safe_target(site, path).unlink()
        for target in resize_cache:
            target.unlink()
    else:
        require(not stale and all((site / path).is_file() and (site / path).read_bytes() == body
                                  for path, body in generated.items()), "generated gallery differs from pinned source")
    ownership_check(site, prior_export(site))
    subprocess.run([sys.executable, str(site / "scripts/check-gallery-refs.py")] + ([] if apply else ["--check"]), check=True)
    print(f"Verified {len(raw['entries'])} approved entries and {len(raw['tombstones'])} tombstones")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--site-root", type=Path, default=ROOT)
    p.add_argument("--source-dir", type=Path)
    p.add_argument("--previous-site", type=Path, help="PR base public export and ownership state")
    p.add_argument("--print-pin", action="store_true", help="Print validated immutable source pin or empty line")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="Generate reviewed site inputs; default verifies existing inputs")
    mode.add_argument("--materialize", action="store_true", help="Generate only missing JPEGs after validating reviewed text receipts")
    p.add_argument("--fetch-assets", action="store_true", help="Batch fetch exact approved asset blobs from the canonical origin")
    args = p.parse_args()
    try:
        if args.print_pin:
            source = lock_at(args.site_root.resolve())
            print(source["commit"] if source else "")
        else:
            require(not (args.apply and args.previous_site), "--previous-site is a verification-only option")
            run(args.site_root.resolve(), args.source_dir, args.apply, args.previous_site, args.materialize, args.fetch_assets)
    except (ValueError, OSError, subprocess.CalledProcessError, KeyError, TypeError) as exc:
        print(f"Gallery archive validation failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
