#!/usr/bin/env python3
"""Verify actual atlas disclosure sizing, overflow, hover, and native keyboard behavior.

Run against a Zola build with Playwright's Chromium, Firefox or WebKit.
No network or production mutation is required.
"""
import argparse
import mimetypes
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--built-dir", type=Path, default=Path("public"))
parser.add_argument("--engine", choices=["chromium", "firefox", "webkit"], default="chromium")
parser.add_argument("--browser", help="Optional path to a local browser executable")
parser.add_argument("--screenshots", type=Path)
parser.add_argument("--expect-retained", action="store_true", help="Assert a retained ledger fixture and exact diagnostic")
args = parser.parse_args()
root = args.built_dir.resolve()

GEOMETRY = """() => {
    const a = document.querySelector('.support-atlas');
    const bounds = a.getBoundingClientRect();
    const outer = [a, ...a.querySelectorAll(
      '.support-map,.support-family,.support-tile,.support-queue,.support-task,.support-shots,.support-shots figure,.support-details,.support-target,.support-sources,.support-sources article,.support-scroll'
    )];
    return outer.filter(e => {
        const r = e.getBoundingClientRect();
        return e.scrollWidth > e.clientWidth + 2 && !e.classList.contains('support-scroll') ||
            r.left < bounds.left - 2 || r.right > bounds.right + 2;
    }).map(e => [e.id || e.className,e.clientWidth,e.scrollWidth]);
}"""

def the_status(ledger):
    status = ledger.locator(".support-badge")
    assert "is-partial" in status.get_attribute("class")
    return status.inner_text()


with sync_playwright() as p:
    engine = getattr(p, args.engine)
    browser = engine.launch(executable_path=args.browser, args=["--no-sandbox","--disable-dev-shm-usage","--disable-gpu"] if args.engine == "chromium" else [])
    for theme in ("light", "dark"):
        for width in (320, 390, 768, 1440, 1780):
            ctx = browser.new_context(viewport={"width":width,"height":900}, color_scheme=theme)
            page = ctx.new_page()

            def route(request):
                url = urlparse(request.request.url)
                if url.hostname != "wawona.io":
                    return request.abort()
                file = root / url.path.lstrip("/")
                if file.is_dir():
                    file /= "index.html"
                if file.is_file():
                    return request.fulfill(path=str(file), content_type=mimetypes.guess_type(file)[0] or "application/octet-stream")
                return request.fulfill(status=404, body="not found")

            page.route("**/*", route)
            # Actual user entry from docs exercises the SPA path as well as direct links.
            page.goto("https://wawona.io/docs/", wait_until="domcontentloaded")
            page.locator('.docs-intro a[href="/compatibility/"]').click()
            page.wait_for_url("https://wawona.io/compatibility/")
            page.wait_for_selector(".support-details")
            assert not page.evaluate(GEOMETRY), (args.engine, theme, width, page.evaluate(GEOMETRY))
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+2")
            grid = page.locator(".support-details")
            cards = grid.locator(":scope > details")
            left, right = cards.nth(0).bounding_box(), cards.nth(1).bounding_box()
            if width > 560:
                assert abs(left["width"]-right["width"]) <= 2
                assert right["x"] > left["x"] and right["x"]+right["width"] <= width+2
            else:
                assert abs(left["x"]-right["x"]) <= 2 and right["y"] > left["y"]
            summary = page.locator("#target-ios summary")
            summary.hover()
            # Apollo's generic summary:hover painted bright red. It must now be neutral.
            hover = summary.evaluate("""e => {const s=getComputedStyle(e);
              const probe=document.createElement('span');probe.style.backgroundColor='var(--primary-color)';e.append(probe);
              const accent=getComputedStyle(probe).backgroundColor;probe.remove();
              return [s.backgroundColor,accent,s.display,s.minHeight];}""")
            assert hover[0] != hover[1] and hover[2] == "flex" and float(hover[3].removesuffix("px")) >= 44, (theme, width, hover)
            page.keyboard.press("Tab")
            summary.focus()
            assert summary.evaluate("e=>getComputedStyle(e).outlineStyle !== 'none'")
            page.keyboard.press("Enter")
            assert page.locator("#target-ios").get_attribute("open") is not None
            assert page.locator("#target-ios .support-target-body").is_visible()
            assert not page.evaluate(GEOMETRY), (theme, width, page.evaluate(GEOMETRY))
            page.keyboard.press("Space")
            assert page.locator("#target-ios").get_attribute("open") is None
            # The richest profile and long branch names must wrap without clipping.
            for selector in ("#target-external_display", "#target-macos", '[aria-labelledby="branch-title"] details'):
                target = page.locator(selector).first
                target.locator("summary").click()
                assert target.get_attribute("open") is not None
                assert not page.evaluate(GEOMETRY), (theme, width, selector, page.evaluate(GEOMETRY))
                target.locator("summary").click()
            repos = page.locator(".support-branch-list > details")
            if repos.count() > 1:
                first, second = repos.nth(0).bounding_box(), repos.nth(1).bounding_box()
                assert second["y"] - first["y"] - first["height"] >= 5
            if args.expect_retained:
                ledger = page.locator(".support-ledger-status")
                assert the_status(ledger) == "Last known ledger retained"
                diagnostic = ledger.locator("details")
                assert not diagnostic.locator("code").is_visible()
                diagnostic.locator("summary").click()
                assert "HTTP Error 503: Backend.max_conn reached" in diagnostic.locator("code").inner_text()
                assert not page.evaluate(GEOMETRY), (theme, width, page.evaluate(GEOMETRY))
                diagnostic.locator("summary").click()
                if args.screenshots and width == 1780:
                    ledger.locator("summary").scroll_into_view_if_needed()
                    page.locator('[aria-labelledby="branch-title"]').screenshot(path=args.screenshots/f"{args.engine}-{theme}-retained.png")
            for selector in (".support-status-definitions", ".support-dot-order"):
                disclosure = page.locator(selector).first
                disclosure.locator("summary").click()
                assert disclosure.get_attribute("open") is not None
                assert not page.evaluate(GEOMETRY), (theme, width, page.evaluate(GEOMETRY))
                disclosure.locator("summary").click()
            if args.screenshots and width in (390, 1780):
                args.screenshots.mkdir(parents=True, exist_ok=True)
                summary.scroll_into_view_if_needed()
                summary.hover()
                grid.screenshot(path=args.screenshots/f"{args.engine}-{theme}-{width}.png")
            page.goto("https://wawona.io/compatibility/protocols/", wait_until="domcontentloaded")
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+2")
            assert not page.evaluate(GEOMETRY), (theme, width, page.evaluate(GEOMETRY))
            print(args.engine, theme, width, "layout, disclosure, keyboard and hover pass", flush=True)
            ctx.close()
    browser.close()
