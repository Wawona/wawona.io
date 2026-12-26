#!/usr/bin/env python3
"""Verify production asset selection, local font integrity and real controls."""
import argparse
import hashlib
import json
import mimetypes
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--built-dir", type=Path, default=Path("public"))
parser.add_argument("--engine", choices=["chromium", "firefox", "webkit"], default="chromium")
parser.add_argument("--browser")
args = parser.parse_args()
root = args.built_dir.resolve()
font_dir = root / "fonts/vendor"
manifest = json.loads((font_dir / "sources.json").read_text())
for entry in manifest["records"]:
    data = (font_dir / entry["file"]).read_bytes()
    assert data[:4] == b"wOF2" and len(data) == entry["bytes"]
    assert hashlib.sha256(data).hexdigest() == entry["sha256"]
for name in ("inter", "jetbrainsmono"):
    assert "SIL OPEN FONT LICENSE" in (font_dir / f"{name}-OFL.txt").read_text()

with sync_playwright() as p:
    browser = getattr(p, args.engine).launch(
        executable_path=args.browser,
        args=["--no-sandbox", "--disable-dev-shm-usage"] if args.engine == "chromium" else [],
    )
    for width, dpr in ((390, 1), (390, 3), (1440, 1)):
        for theme in ("light", "dark"):
            ctx = browser.new_context(viewport={"width": width, "height": 900},
                                      device_scale_factor=dpr, color_scheme=theme,
                                      reduced_motion="reduce")
            page = ctx.new_page()
            requests, errors = [], []
            page.on("request", lambda r: requests.append(r.url))
            page.on("pageerror", lambda e: errors.append(str(e)))

            def route(request):
                url = urlparse(request.request.url)
                if url.hostname != "wawona.io":
                    return request.abort()
                file = root / url.path.lstrip("/")
                if file.is_dir():
                    file /= "index.html"
                if file.is_file():
                    return request.fulfill(path=str(file), content_type=mimetypes.guess_type(file)[0]
                                           or "application/octet-stream")
                return request.fulfill(status=404, body="not found")

            page.route("**/*", route)
            for path in ("/", "/gallery/", "/docs/"):
                requests.clear()
                page.goto("https://wawona.io" + path, wait_until="domcontentloaded")
                # Force style resolution before awaiting font readiness. Firefox
                # can resolve the initial ready promise before its first layout.
                page.locator("#spa-main").wait_for(state="visible")
                font = page.evaluate("""async () => {
                    const family = getComputedStyle(document.documentElement).fontFamily;
                    const faces = await document.fonts.load('16px Inter', 'Wawona');
                    await document.fonts.ready;
                    return { family, loaded: faces.map(f => [f.family, f.status]),
                             checked: document.fonts.check('16px Inter', 'Wawona') };
                }""")
                assert font["checked"] and "Inter" in font["family"], font
                assert any(name.strip('"\\\'') == "Inter" and status == "loaded"
                           for name, status in font["loaded"]), font
                assert any("/fonts/vendor/" in u for u in requests), requests
                assert not any("fonts.googleapis.com" in u or "fonts.gstatic.com" in u for u in requests)
                assert not any(u.endswith("SymbolsNerdFont-Slider.woff2") for u in requests)
                assert not any(u.endswith(("JetBrainsMono-Regular.ttf", "JetBrainsMono-Bold.ttf"))
                               for u in requests)
                if path in ("/", "/gallery/"):
                    pictures = page.locator("picture:has(source[type='image/webp'])")
                    assert pictures.count() >= 4
                    for picture in pictures.all():
                        source = picture.locator("source").first
                        entries = source.get_attribute("srcset").split(",")
                        archive = picture.locator("xpath=ancestor::a[contains(concat(' ',normalize-space(@class),' '),' archive-item ')]").count()
                        if archive:
                            width = int(picture.locator("img").get_attribute("width"))
                            widths = [int(item.strip().split()[-1].removesuffix("w")) for item in entries]
                            assert widths == sorted(set(widths)) and 1 <= len(widths) <= 3 and max(widths) <= width, widths
                        else:
                            assert len(entries) == 3, entries
                        for entry in entries:
                            local = root / urlparse(entry.strip().split()[0]).path.lstrip("/")
                            assert local.is_file() and local.suffix == ".webp", local
                    first = pictures.first.locator("img")
                    first.scroll_into_view_if_needed()
                    page.wait_for_function("""img => img.complete && img.naturalWidth > 0
                                            && img.currentSrc.endsWith('.webp')""",
                                           arg=first.element_handle())
                    if path == "/":
                        page.locator(".lp-showcase-dot").nth(1).click()
                        second = pictures.nth(1).locator("img")
                        page.wait_for_function("""img => img.complete && img.naturalWidth > 0
                                                && img.currentSrc.endsWith('.webp')""",
                                               arg=second.element_handle())
                        assert page.locator(".lp-showcase-slide").nth(1).evaluate(
                            "e=>e.classList.contains('active')")
                assert not errors, errors
            # Donation/download slider preload remains available on the pages that use it.
            for path in ("/download/", "/donate/"):
                page.goto("https://wawona.io" + path, wait_until="domcontentloaded")
                assert page.locator("link[rel='preload'][href*='SymbolsNerdFont-Slider']").count() == 1
            print(args.engine, theme, width, dpr, "local fonts, responsive images, carousel: PASS", flush=True)
            ctx.close()
    browser.close()
