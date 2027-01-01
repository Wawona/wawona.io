#!/usr/bin/env python3
"""Offline archive tests. Synthetic patterns remain in temporary test trees."""
import argparse
import copy
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("gallery_sync", ROOT / "scripts/sync-gallery-archive.py")
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


def image():
    im = Image.new("RGB", (640, 400), "#152d40")
    d = ImageDraw.Draw(im)
    d.rectangle((80, 50, 560, 350), fill="#377e9a")
    d.ellipse((230, 110, 410, 290), fill="#da9a42")
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def entry():
    data = image()
    h = sync.digest(data)
    e = {
        "id": "sha256:" + h,
        "asset": {"path": "assets/" + h + ".png", "sha256": h, "bytes": len(data),
                  "width": 640, "height": 400, "mime": "image/png"},
        "title": 'Fixture "quoted" & text',
        "description": "Fixture plain text, not published content.",
        "alt": "Blue rectangle and orange circle on a dark field.",
        "platforms": ["Fixture Platform"], "devices": ["Fixture Device"], "features": ["Fixture Feature"],
        "status": "historical", "revision": 1,
        "metadata_modified_at": "2026-01-05T12:00:00Z", "reviewed_at": "2026-01-06T12:00:00Z",
        "privacy": "approved",
        "sources": [{"source_key": "sha256:" + "a" * 64, "posted_at": "2025-01-03T12:30:00Z",
                     "imported_at": "2026-01-04T12:00:00Z", "created_at": None, "source_modified_at": None,
                     "permission": "owner", "consent_ref": "sha256:" + "b" * 64}],
        "evidence": [{"repo": "Wawona/Wawona", "commit": "1" * 40, "path": "docs/evidence/example.md"}],
    }
    return e, data


def manifest(e):
    return {"schema_version": 1, "entries": [e], "tombstones": []}


def reject(f):
    try:
        f()
    except (ValueError, OSError, subprocess.CalledProcessError):
        return
    raise AssertionError("malformed input was accepted")


def git(src, *args):
    r = subprocess.run(["git", "-C", str(src), *args], capture_output=True, check=True, text=True)
    return r.stdout.strip()


def commit_manifest(src, raw, message):
    mf = src / sync.MANIFEST
    mf.parent.mkdir(parents=True, exist_ok=True)
    mf.write_bytes(sync.encode_json(raw))
    git(src, "add", ".")
    git(src, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", message)
    return {"repo": "Wawona/Wawona", "commit": git(src, "rev-parse", "HEAD"),
            "manifest_sha256": sync.digest(mf.read_bytes())}


def lock(site, source):
    (site / sync.LOCK).write_bytes(sync.encode_json({"schema_version": 1, "source": source}))


def cases(src, site):
    e, data = entry()
    raw = manifest(e)
    sync.validate(raw)
    tests = 0
    for key, val in [
        ("privacy", "unreviewed"), ("revision", True), ("title", "<script>"), ("status", "invalid"),
        ("status", "current"), ("sources", []), ("platforms", ["same", "SAME"]),
        ("reviewed_at", "2025-01-01T00:00:00Z"), ("title", "x" * 161),
    ]:
        bad = copy.deepcopy(raw)
        bad["entries"][0][key] = val
        if key == "status" and val == "current":
            bad["entries"][0]["evidence"] = []
        reject(lambda: sync.validate(bad)); tests += 1
    for mut in [
        lambda e: e["asset"].update(path="../escape.png"),
        lambda e: e["asset"].update(width=9000),
        lambda e: e["asset"].update(mime="image/svg+xml"),
        lambda e: e["sources"][0].update(permission="unknown"),
        lambda e: e["sources"][0].update(created_at="2025-01-04T12:00:00Z"),
        lambda e: e["sources"][0].update(posted_at="2025-01-03T12:00:00+00:00"),
        lambda e: e["sources"][0].update(raw_caption="private hint"),
        lambda e: e["evidence"][0].update(path="../secrets"),
        lambda e: e["evidence"][0].update(commit="master"),
    ]:
        bad = copy.deepcopy(raw); mut(bad["entries"][0])
        reject(lambda: sync.validate(bad)); tests += 1
    reject(lambda: sync.decode_json(b'{"a":1,"a":2}')); tests += 1
    reject(lambda: sync.validate({"schema_version": 1, "entries": [e, e], "tombstones": []})); tests += 1
    reject(lambda: sync.jpeg_derivative(data + b"x", e["asset"])); tests += 1
    corrupt = b"not an image"
    asset = {**e["asset"], "sha256": sync.digest(corrupt), "bytes": len(corrupt)}
    reject(lambda: sync.jpeg_derivative(corrupt, asset)); tests += 1
    # Real isolated git object and immutable lock. The fixture's origin is
    # locally configured; no network request is made.
    git(src, "init", "-q")
    git(src, "remote", "add", "origin", "https://github.com/Wawona/Wawona.git")
    png = src / "docs/gallery" / e["asset"]["path"]
    png.parent.mkdir(parents=True); png.write_bytes(data)
    pin = commit_manifest(src, raw, "fixture")
    legacy = {str(p.relative_to(site)): p.read_bytes() for p in (site / "content/gallery").glob("*.md")}
    sync.run(site)
    lock(site, {**pin, "manifest_sha256": "0" * 64})
    reject(lambda: sync.run(site, src, apply=True)); tests += 1
    lock(site, pin)
    # Deliberately change the working tree: import must use the pinned blob.
    png.write_bytes(b"not the pinned PNG")
    sync.run(site, src, apply=True)
    generated_md, generated_jpg = sync.paths(e["id"])
    files = [site / p for p in (generated_md, generated_jpg, sync.EXPORT, sync.STATE)]
    first = [p.read_bytes() for p in files]
    sync.run(site, src)
    sync.run(site, src, apply=True)
    assert first == [p.read_bytes() for p in files]
    # Text-only checkout: regenerate exactly the missing approved derivative,
    # never overwrite a present corrupt cache or unowned image.
    derivative = site / generated_jpg
    derivative.unlink()
    reject(lambda: sync.run(site, src)); tests += 1
    sync.run(site, src, materialize=True)
    assert first == [p.read_bytes() for p in files]
    before = derivative.stat().st_mtime_ns
    sync.run(site, src, materialize=True)
    assert derivative.stat().st_mtime_ns == before
    derivative.write_bytes(b"corrupt")
    reject(lambda: sync.run(site, src, materialize=True)); tests += 1
    assert derivative.read_bytes() == b"corrupt"
    derivative.unlink()
    # A changed text receipt cannot silently generate anything.
    (site / generated_md).write_bytes(first[0] + b"changed")
    reject(lambda: sync.run(site, src, materialize=True)); tests += 1
    assert not derivative.exists()
    (site / generated_md).write_bytes(first[0])
    stray = site / sync.paths("sha256:" + "c" * 64)[1]
    stray.write_bytes(b"unowned")
    reject(lambda: sync.run(site, src, materialize=True)); tests += 1
    assert stray.read_bytes() == b"unowned" and not derivative.exists()
    stray.unlink()
    sync.run(site, src, materialize=True)
    assert first == [p.read_bytes() for p in files]
    baseline = sync.prior_export(site)
    reject(lambda: sync.verify_transition(baseline, {**baseline, "entries": []})); tests += 1
    for path, old in legacy.items(): assert (site / path).read_bytes() == old
    assert "source_key" not in (site / sync.EXPORT).read_text()
    assert "consent_ref" not in (site / sync.EXPORT).read_text()
    assert "tombstones" not in (site / sync.EXPORT).read_text()
    assert json.loads((site / sync.EXPORT).read_bytes())["entries"][0]["created_at"] is None
    with Image.open(site / generated_jpg) as jpg:
        assert jpg.size == (640, 400) and not jpg.getexif()
    # A missing entry is not a deletion; a changed same-revision record is refused.
    png.write_bytes(data)
    pin2 = commit_manifest(src, {"schema_version": 1, "entries": [], "tombstones": []}, "partial")
    lock(site, pin2); reject(lambda: sync.run(site, src, apply=True)); tests += 1
    assert first == [p.read_bytes() for p in files]
    changed = copy.deepcopy(raw); changed["entries"][0]["title"] = "Different title"
    pin3 = commit_manifest(src, changed, "same revision")
    lock(site, pin3); reject(lambda: sync.run(site, src, apply=True)); tests += 1
    lock(site, pin); sync.run(site, src)
    print(f"{tests} rejection cases passed; pinned blob, idempotence, permissions, safe text and legacy preservation verified")
    return e, src, pin, generated_md, generated_jpg


def fixture_tree():
    tmp = tempfile.TemporaryDirectory(prefix="wawona-gallery-fixture-")
    root = Path(tmp.name)
    site = root / "site"
    shutil.copytree(ROOT, site, ignore=shutil.ignore_patterns(".git", "public", "__pycache__", ".local-tools"))
    # Remove only generated archive inputs from the temporary fixture, never
    # the production checkout or legacy gallery. The synthetic source starts empty.
    removed_slugs = set()
    for record in sync.prior_export(site)["entries"]:
        removed_slugs.add(Path(sync.paths(record["id"])[0]).stem)
        for path in sync.paths(record["id"]):
            (site / path).unlink(missing_ok=path.endswith(".jpg"))
    # The synthetic archive intentionally contains none of the reviewed originals.
    # Omit only standalone shortcodes referencing those removed IDs in this temporary
    # fixture. Actual source references and the production build are verified separately.
    archive_shortcode = re.compile(r'^\s*\{\{\s*screenshot\(\s*id\s*=\s*"([^"]+)"[^\n]*?\)\s*\}\}\s*$', re.M)
    for post in (site / "content/posts").rglob("*.md"):
        original = post.read_text()
        fixture = archive_shortcode.sub(
            lambda match: "" if match.group(1) in removed_slugs else match.group(0),
            original,
        )
        if fixture != original:
            post.write_text(fixture)
    for target in sync.archive_resize_cache(site, sync.prior_export(site)):
        target.unlink()
    lock(site, None)
    (site / sync.EXPORT).write_bytes(sync.encode_json({"schema_version": 1, "source_revision": None, "entries": [], "facets": []}))
    (site / sync.STATE).write_bytes(sync.encode_json({"schema_version": 1, "tombstones": []}))
    subprocess.run([os.sys.executable, str(site / "scripts/check-gallery-refs.py")], check=True)
    src = root / "source"; src.mkdir()
    return tmp, site, src


def browser_verify(build, engine, exe=None, screenshots=None):
    from urllib.parse import urlparse
    import mimetypes
    from playwright.sync_api import sync_playwright
    b = build.resolve()
    data = json.loads((b / "data/gallery-archive-v1.json").read_bytes())
    entry = data["entries"][0]
    with sync_playwright() as p:
        browser = getattr(p, engine).launch(executable_path=exe,
            args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"] if engine == "chromium" else [])
        for theme, width, js in (("dark", 390, False), ("light", 390, True), ("dark", 1440, True), ("light", 1440, False)):
            context = browser.new_context(viewport={"width": width, "height": 880},
                color_scheme=theme, reduced_motion="reduce", java_script_enabled=js)
            page = context.new_page()
            def route(req):
                u = urlparse(req.request.url)
                if u.hostname != "wawona.io":
                    return req.abort()
                path = b / u.path.lstrip("/")
                if path.is_dir(): path /= "index.html"
                if path.is_file(): return req.fulfill(path=str(path), content_type=mimetypes.guess_type(path)[0] or "application/octet-stream")
                return req.fulfill(status=404, body="not found")
            page.route("**/*", route)
            page.goto("https://wawona.io/gallery/", wait_until="load")
            assert page.locator("a.archive-item").count() == 1
            assert page.locator("a.archive-item img").get_attribute("alt") == entry["alt"]
            assert page.locator(".archive-discovery").count() == 1
            card = page.locator("a.archive-item")
            card.scroll_into_view_if_needed()
            page.wait_for_function("document.querySelector('a.archive-item img').naturalWidth > 0")
            card.focus()
            card.press("Enter")
            if js:
                page.locator("#galleryLightbox").wait_for(state="visible")
                page.wait_for_function("lightboxImg.complete && lightboxImg.naturalWidth > 0")
                assert page.locator("#lightboxImg").get_attribute("alt") == entry["alt"]
                page.locator("#zoomIn").click()
                assert page.locator("#zoomLevel").inner_text() == "125%"
                page.keyboard.press("Escape")
                assert card.evaluate("e=>document.activeElement===e")
                card.press("Enter")
                page.locator("#lightboxDetails").wait_for(state="visible")
                page.locator("#lightboxDetails").click()
            page.wait_for_url("**/gallery/" + entry["slug"] + "/")
            assert page.locator("main article").inner_text().find('Fixture "quoted" & text') >= 0
            assert "Original creation date" in page.locator("main article").inner_text()
            assert "Unknown" in page.locator("main article").inner_text()
            assert page.locator("main article a[href='https://github.com/Wawona/Wawona/blob/" + entry["source_revision"] + "/docs/gallery/manifest-v1.json']").count() == 1
            assert page.locator("main article img").get_attribute("alt") == entry["alt"]
            page.reload(wait_until="load")  # SEO metadata is on the directly requested page.
            assert page.locator('meta[property="og:image"]').get_attribute("content") == "https://wawona.io" + entry["asset"]["path"]
            assert page.locator('meta[property="article:published_time"]').get_attribute("content") == entry["posted_at"]
            page.wait_for_function("document.querySelector('main article img').naturalWidth > 0")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+2")
            if screenshots:
                screenshots.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=screenshots / f"{engine}-{theme}-{width}-js{int(js)}.png", full_page=True)
            context.close()
        browser.close()
    print(f"{engine}: 4 native gallery/detail cases passed (keyboard, no-JS, mobile/desktop, dark/light)")


def main():
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--zola")
    arg.add_argument("--engine", choices=["chromium", "firefox", "webkit"])
    arg.add_argument("--browser")
    arg.add_argument("--screenshots", type=Path)
    args = arg.parse_args()
    tmp, site, src = fixture_tree()
    try:
        e, src, pin, md, jpg = cases(src, site)
        build = Path(tmp.name) / "public"
        if args.zola:
            subprocess.run([args.zola, "build", "--output-dir", str(build)], cwd=site, check=True)
            assert (build / "gallery" / Path(md).stem / "index.html").is_file()
            assert "source_key" not in (build / "data/gallery-archive-v1.json").read_text()
            active_search = (build / "search_index.en.js").read_bytes()
            assert ("/gallery/" + Path(md).stem + "/") in (build / "sitemap.xml").read_text()
            assert ("/gallery/" + Path(md).stem + "/").encode() not in active_search
            if args.engine:
                browser_verify(build, args.engine, args.browser, args.screenshots)
        # Tombstone removes only owned derivatives; resurrection and revision
        # rollback fail even when no active entries remain.
        tombstone = {"id": e["id"], "removed_at": "2026-01-07T12:00:00Z",
                     "revision": 2, "reason": "consent-withdrawn"}
        removed = {"schema_version": 1, "entries": [], "tombstones": [tombstone]}
        pin4 = commit_manifest(src, removed, "reviewed withdrawal")
        saved_jpeg = (site / jpg).read_bytes()
        lock(site, pin4); sync.run(site, src, apply=True); sync.run(site, src)
        # A checkout switched to a tombstone may retain its old ignored JPEG.
        (site / jpg).write_bytes(saved_jpeg)
        resize_cache = site / "static/processed_images" / (Path(jpg).stem + ".abcdef.jpg")
        resize_cache.parent.mkdir(parents=True, exist_ok=True)
        resize_cache.write_bytes(saved_jpeg)
        sync.run(site, src, materialize=True)
        assert not resize_cache.exists()
        assert not (site / md).exists() and not (site / jpg).exists()
        assert (site / "content/gallery/support-exact3-macos.md").exists()
        assert json.loads((site / sync.EXPORT).read_bytes())["entries"] == []
        lock(site, pin); reject(lambda: sync.run(site, src, apply=True))
        lock(site, pin4)
        if args.zola:
            build = Path(tmp.name) / "public-removed"
            subprocess.run([args.zola, "build", "--output-dir", str(build)], cwd=site, check=True)
            assert not (build / "gallery" / Path(md).stem / "index.html").exists()
            assert not (build / jpg.removeprefix("static/")).exists()
            assert (build / "search_index.en.js").read_bytes() == active_search
        print("Tombstone removal, legacy preservation and resurrection refusal passed")
    finally:
        tmp.cleanup()


if __name__ == "__main__":
    main()
